"""Start Devin fix sessions for GitHub vulnerability issues."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from app.config import Settings
from app.devin.client import DevinClient
from app.devin.fix_polling import parse_acus, poll_session
from app.devin.fix_registry import (
    register_task,
    set_status_and_pop_task,
)
from app.devin.models import DevinActionState, FixIssueStatus
from app.devin.prompt import PROMPT
from app.github.client import GitHubClient
from app.github.constants import VULNERABILITY_LABEL
from app.github.mappers import to_vulnerability
from app.github.models import VulnerabilityIssue

logger = logging.getLogger(__name__)


def build_prompt(issue: VulnerabilityIssue, repo: str, body: str | None) -> str:
    return PROMPT.format(
        repo=repo,
        number=issue.number,
        title=issue.title,
        html_url=issue.html_url,
        vulnerability_type=issue.vulnerability_type or "unspecified",
        body=(body or "").strip() or "(no description)",
    )


async def start_fix(
    issue_id: int, *, settings: Settings, github: GitHubClient
) -> FixIssueStatus:
    """Kick off a Devin fix session for one GitHub issue id."""
    result = await start_fixes([issue_id], settings=settings, github=github)
    status = result[issue_id]
    if status.state is DevinActionState.NOT_FIXED and status.error:
        raise LookupError(status.error)
    return status


async def start_fixes(
    issue_ids: list[int],
    *,
    settings: Settings,
    github: GitHubClient,
) -> dict[int, FixIssueStatus]:
    """Kick off Devin fix sessions for each id in ``issue_ids`` in parallel."""
    if not issue_ids:
        return {}

    raw_issues = await github.list_issues_by_label(
        label=VULNERABILITY_LABEL, state="all"
    )
    by_id: dict[int, dict[str, Any]] = {
        raw["id"]: raw for raw in raw_issues if raw.get("id") is not None
    }

    async def run_one(issue_id: int) -> FixIssueStatus:
        try:
            return await _start_one(
                issue_id=issue_id,
                by_id=by_id,
                settings=settings,
                github=github,
            )
        except Exception as exc:  # noqa: BLE001 - isolate per-row failures
            logger.warning(
                "devin_fix_start_error issue_id=%s exc=%s", issue_id, exc
            )
            return FixIssueStatus(
                issue_id=issue_id,
                state=DevinActionState.NOT_FIXED,
                error=str(exc),
            )

    results = await asyncio.gather(*(run_one(iid) for iid in issue_ids))
    return {status.issue_id: status for status in results}


async def _start_one(
    *,
    issue_id: int,
    by_id: dict[int, dict[str, Any]],
    settings: Settings,
    github: GitHubClient,
) -> FixIssueStatus:
    raw = by_id.get(issue_id)
    if raw is None:
        raise LookupError(
            f"No vulnerability issue with id={issue_id} found in "
            f"{github.owner}/{github.repo}"
        )
    issue = to_vulnerability(raw)

    full_issue = await github.get_issue(issue.number)
    prompt = build_prompt(
        issue, repo=f"{github.owner}/{github.repo}", body=full_issue.get("body")
    )

    client = DevinClient(settings)
    try:
        raw_session = await client.create_session(
            prompt,
            idempotent=False,
            title=f"Fix vulnerability #{issue.number}: {issue.title}"[:200],
            tags=["vulnerability", "auto-fix"],
        )
    finally:
        await client.aclose()

    session_id = raw_session.get("session_id") or raw_session.get("id") or ""
    session_url = raw_session.get("url")

    status = FixIssueStatus(
        issue_id=issue_id,
        state=DevinActionState.FIXING,
        session_id=session_id or None,
        session_url=session_url,
        acus_consumed=parse_acus(raw_session.get("acus_consumed")),
    )
    existing = await set_status_and_pop_task(status)
    if existing is not None and not existing.done():
        existing.cancel()

    if session_id:
        task = asyncio.create_task(
            poll_session(issue_id=issue_id, session_id=session_id, settings=settings)
        )
        await register_task(issue_id, task)

    return status
