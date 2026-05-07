from __future__ import annotations

import asyncio
import logging
from typing import Any

import httpx

from app.compliance.catalog import COMPLIANCE_LABEL, DEMO_GAPS, label_definitions
from app.compliance.mappers import enrich_with_linked_pr, to_compliance_gap
from app.compliance.models import (
    ComplianceAnalytics,
    ComplianceGap,
    ComplianceSeedResult,
    DevinPlaybook,
    LocalCoverageMetrics,
    MetricSource,
    PlaybookListResponse,
    PlaybookPayload,
    SessionInsightsResponse,
)
from app.compliance.prompt import build_compliance_prompt
from app.config import Settings
from app.devin.client import DevinClient
from app.devin.fix_polling import check_and_promote_fixed, parse_acus
from app.devin.fix_registry import get_status, get_statuses, set_status_and_pop_task
from app.devin.models import DevinActionState, FixIssueStatus
from app.github.client import GitHubClient

logger = logging.getLogger(__name__)


async def list_gaps(github: GitHubClient) -> list[ComplianceGap]:
    raw = await github.list_issues_by_label(label=COMPLIANCE_LABEL, state="all")
    gaps = [to_compliance_gap(issue) for issue in raw]
    linked_prs = await asyncio.gather(
        *(github.find_linked_pull_request_for_issue(gap.number) for gap in gaps)
    )
    return [
        enrich_with_linked_pr(gap, linked_pr)
        for gap, linked_pr in zip(gaps, linked_prs, strict=True)
    ]


async def seed_demo_gaps(github: GitHubClient) -> ComplianceSeedResult:
    await _ensure_demo_labels(github)
    existing = await list_gaps(github)
    existing_by_key = {gap.demo_key: gap for gap in existing if gap.demo_key}
    created: list[ComplianceGap] = []
    updated_existing: list[ComplianceGap] = []

    for demo_gap in DEMO_GAPS:
        existing_gap = existing_by_key.get(demo_gap.key)
        if existing_gap is not None:
            missing_labels = [
                label for label in demo_gap.labels if label not in existing_gap.labels
            ]
            if missing_labels:
                await github.add_labels_to_issue(existing_gap.number, missing_labels)
                refreshed = await github.get_issue(existing_gap.number)
                updated_existing.append(to_compliance_gap(refreshed))
            else:
                updated_existing.append(existing_gap)
            continue
        raw = await github.create_issue(
            title=demo_gap.title,
            body=demo_gap.body(),
            labels=demo_gap.labels,
        )
        created.append(to_compliance_gap(raw))

    return ComplianceSeedResult(
        created=created,
        existing=updated_existing,
    )


async def start_compliance_fixes(
    issue_ids: list[int],
    *,
    settings: Settings,
    github: GitHubClient,
) -> dict[int, FixIssueStatus]:
    if not issue_ids:
        return {}

    raw_issues = await github.list_issues_by_label(label=COMPLIANCE_LABEL, state="all")
    by_id = {raw["id"]: raw for raw in raw_issues if raw.get("id") is not None}

    async def run_one(issue_id: int) -> FixIssueStatus:
        try:
            return await _start_one_compliance_fix(
                issue_id=issue_id,
                by_id=by_id,
                settings=settings,
                github=github,
            )
        except Exception as exc:  # noqa: BLE001 - isolate per-row failures
            logger.warning(
                "compliance_fix_start_error issue_id=%s exc=%s", issue_id, exc
            )
            return FixIssueStatus(
                issue_id=issue_id,
                state=DevinActionState.NOT_FIXED,
                error=str(exc),
            )

    results = await asyncio.gather(*(run_one(issue_id) for issue_id in issue_ids))
    return {status.issue_id: status for status in results}


async def compliance_statuses(
    issue_ids: list[int], github: GitHubClient, settings: Settings
) -> dict[int, FixIssueStatus]:
    return await check_and_promote_fixed(issue_ids, github, settings)


async def compliance_analytics(
    *, settings: Settings, github: GitHubClient
) -> ComplianceAnalytics:
    gaps = await list_gaps(github)
    local = _local_metrics(gaps)
    devin = DevinClient(settings)
    try:
        usage, sessions, prs, consumption = await asyncio.gather(
            _metric_source(devin.get_usage_metrics()),
            _metric_source(devin.get_session_metrics()),
            _metric_source(devin.get_pr_metrics()),
            _metric_source(devin.get_daily_consumption()),
        )
    finally:
        await devin.aclose()

    return ComplianceAnalytics(
        local=local,
        usage=usage,
        sessions=sessions,
        prs=prs,
        consumption=consumption,
    )


async def generate_insights(
    session_id: str, settings: Settings
) -> SessionInsightsResponse:
    client = DevinClient(settings)
    try:
        raw = await client.generate_session_insights(session_id)
        return SessionInsightsResponse(
            session_id=session_id,
            status=raw.get("status"),
            raw=raw,
        )
    except httpx.HTTPStatusError as exc:
        return SessionInsightsResponse(
            session_id=session_id,
            error=_http_error_message(exc),
        )
    finally:
        await client.aclose()


async def get_insights(session_id: str, settings: Settings) -> SessionInsightsResponse:
    client = DevinClient(settings)
    try:
        raw = await client.get_session_insights(session_id)
        return SessionInsightsResponse(
            session_id=session_id,
            status=raw.get("status"),
            raw=raw,
        )
    except httpx.HTTPStatusError as exc:
        return SessionInsightsResponse(
            session_id=session_id,
            error=_http_error_message(exc),
        )
    finally:
        await client.aclose()


async def list_playbooks(
    settings: Settings, *, first: int = 100, after: str | None = None
) -> PlaybookListResponse:
    client = DevinClient(settings)
    try:
        raw = await client.list_playbooks(first=first, after=after)
        return PlaybookListResponse.model_validate(raw)
    except httpx.HTTPStatusError as exc:
        return PlaybookListResponse(
            available=False,
            error=_http_error_message(exc),
        )
    finally:
        await client.aclose()


async def get_playbook(playbook_id: str, settings: Settings) -> DevinPlaybook:
    client = DevinClient(settings)
    try:
        raw = await client.get_playbook(playbook_id)
        return DevinPlaybook.model_validate(raw)
    finally:
        await client.aclose()


async def create_playbook(
    payload: PlaybookPayload, settings: Settings
) -> DevinPlaybook:
    client = DevinClient(settings)
    try:
        raw = await client.create_playbook(
            title=payload.title,
            body=payload.body,
            macro=payload.macro,
        )
        return DevinPlaybook.model_validate(raw)
    finally:
        await client.aclose()


async def update_playbook(
    playbook_id: str, payload: PlaybookPayload, settings: Settings
) -> DevinPlaybook:
    client = DevinClient(settings)
    try:
        raw = await client.update_playbook(
            playbook_id,
            title=payload.title,
            body=payload.body,
            macro=payload.macro,
        )
        return DevinPlaybook.model_validate(raw)
    finally:
        await client.aclose()


async def _start_one_compliance_fix(
    *,
    issue_id: int,
    by_id: dict[int, dict[str, Any]],
    settings: Settings,
    github: GitHubClient,
) -> FixIssueStatus:
    raw = by_id.get(issue_id)
    if raw is None:
        raise LookupError(
            f"No compliance coverage gap with id={issue_id} found in "
            f"{github.owner}/{github.repo}"
        )

    gap = to_compliance_gap(raw)
    full_issue = await github.get_issue(gap.number)
    prompt = build_compliance_prompt(
        gap,
        repo=f"{github.owner}/{github.repo}",
        body=full_issue.get("body"),
    )

    client = DevinClient(settings)
    try:
        raw_session = await client.create_session(
            prompt,
            idempotent=False,
            title=f"BofA coverage gap #{gap.number}: {gap.title}"[:200],
            tags=[
                "bofa-demo",
                "compliance-coverage",
                gap.coverage_standard_label,
                gap.control_label,
            ],
        )
    finally:
        await client.aclose()

    session_id = raw_session.get("session_id") or raw_session.get("id") or ""
    status = FixIssueStatus(
        issue_id=issue_id,
        state=DevinActionState.FIXING,
        session_id=session_id or None,
        session_url=raw_session.get("url"),
        acus_consumed=parse_acus(raw_session.get("acus_consumed")),
    )
    existing = await set_status_and_pop_task(status)
    if existing is not None and not existing.done():
        existing.cancel()

    if session_id:
        from app.devin.fix_polling import poll_session
        from app.devin.fix_registry import register_task

        task = asyncio.create_task(
            poll_session(issue_id=issue_id, session_id=session_id, settings=settings)
        )
        await register_task(issue_id, task)

    return status


async def _ensure_demo_labels(github: GitHubClient) -> None:
    for name, (color, description) in label_definitions().items():
        await github.ensure_label(name=name, color=color, description=description)


def _local_metrics(gaps: list[ComplianceGap]) -> LocalCoverageMetrics:
    statuses = get_statuses([gap.id for gap in gaps])
    sessions = [status for status in statuses.values() if status.session_id]
    sessions_running = [
        status
        for status in statuses.values()
        if status.state in {DevinActionState.REQUEST_SENT, DevinActionState.FIXING}
    ]
    prs_ready = 0
    for gap in gaps:
        status = statuses.get(gap.id)
        if gap.open_pr_url or status and status.state in {
            DevinActionState.FIXED,
            DevinActionState.RESOLVED,
        }:
            prs_ready += 1
    acus = sum(status.acus_consumed or 0 for status in statuses.values())
    return LocalCoverageMetrics(
        total_gaps=len(gaps),
        open_gaps=sum(1 for gap in gaps if gap.state == "open"),
        resolved_gaps=sum(1 for gap in gaps if gap.state == "closed"),
        sessions_started=len(sessions),
        sessions_running=len(sessions_running),
        prs_ready=prs_ready,
        acus_consumed=round(acus, 2),
        avg_acus_per_session=round(acus / len(sessions), 2) if sessions else None,
    )


async def _metric_source(coro) -> MetricSource:
    try:
        return MetricSource(available=True, data=await coro)
    except httpx.HTTPStatusError as exc:
        return MetricSource(available=False, error=_http_error_message(exc))
    except Exception as exc:  # noqa: BLE001 - analytics are non-critical
        return MetricSource(available=False, error=str(exc))


def _http_error_message(exc: httpx.HTTPStatusError) -> str:
    body = exc.response.text[:500]
    return f"HTTP {exc.response.status_code}: {body or exc.response.reason_phrase}"
