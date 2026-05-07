"""Polling and status-promotion helpers for Devin fix sessions."""

from __future__ import annotations

import asyncio
import logging
import math
import re
from typing import Any

from app.config import Settings
from app.devin.client import DevinClient
from app.devin.fix_registry import (
    clear_task_if_current,
    get_status,
    set_error,
    set_status,
)
from app.devin.models import DevinActionState, FixIssueStatus
from app.github.client import GitHubClient

logger = logging.getLogger(__name__)

POLL_INTERVAL_SECONDS = 5.0
POLL_TIMEOUT_SECONDS = 60 * 60

_TERMINAL_STATUSES = {"exit", "error", "suspended"}


async def poll_session(
    *, issue_id: int, session_id: str, settings: Settings
) -> None:
    """Poll a running Devin session until it produces a PR or fails."""
    current_task = asyncio.current_task()
    client = DevinClient(settings)
    deadline = asyncio.get_event_loop().time() + POLL_TIMEOUT_SECONDS
    try:
        while True:
            try:
                raw = await client.get_session(session_id)
            except Exception as exc:  # noqa: BLE001 - surface network/API failures
                logger.warning(
                    "devin_fix_poll_error session_id=%s exc=%s",
                    session_id,
                    exc,
                )
                await set_error(issue_id, str(exc), session_id)
                return

            status_str: str = raw.get("status") or ""
            acus_consumed = parse_acus(raw.get("acus_consumed"))
            pr_url = first_pr_url(raw.get("pull_requests") or [])

            if pr_url:
                await set_status(
                    FixIssueStatus(
                        issue_id=issue_id,
                        state=DevinActionState.FIXED,
                        session_id=session_id,
                        session_url=raw.get("url"),
                        pr_url=pr_url,
                        acus_consumed=acus_consumed,
                    )
                )
                return

            if status_str in _TERMINAL_STATUSES:
                detail = raw.get("status_detail") or status_str
                await set_error(
                    issue_id,
                    f"Devin session ended ({status_str}, {detail}) without a pull request",
                    session_id,
                    session_url=raw.get("url"),
                )
                return

            await set_status(
                FixIssueStatus(
                    issue_id=issue_id,
                    state=DevinActionState.FIXING,
                    session_id=session_id,
                    session_url=raw.get("url"),
                    acus_consumed=acus_consumed,
                )
            )

            if asyncio.get_event_loop().time() > deadline:
                await set_error(
                    issue_id,
                    "Devin session did not complete within the polling window",
                    session_id,
                    session_url=raw.get("url"),
                )
                return

            await asyncio.sleep(POLL_INTERVAL_SECONDS)
    finally:
        await client.aclose()
        await clear_task_if_current(issue_id, current_task)


async def check_and_promote_fixed(
    issue_ids: list[int], github: GitHubClient, settings: Settings
) -> dict[int, FixIssueStatus]:
    """Return current statuses, promoting FIXED to RESOLVED when a PR is merged."""
    result: dict[int, FixIssueStatus] = {}
    devin: DevinClient | None = None
    try:
        for iid in issue_ids:
            status = get_status(iid)
            if (
                status.session_id
                and status.state in {DevinActionState.FIXING, DevinActionState.FIXED}
            ):
                if devin is None:
                    devin = DevinClient(settings)
                status = await refresh_from_devin(status, devin)

            if status.state is DevinActionState.FIXED and status.pr_url:
                pr_number = parse_pr_url(status.pr_url)
                if pr_number is not None:
                    try:
                        pr_data = await github.get_pull_request(pr_number)
                        if pr_data.get("merged"):
                            status = FixIssueStatus(
                                issue_id=iid,
                                state=DevinActionState.RESOLVED,
                                session_id=status.session_id,
                                session_url=status.session_url,
                                pr_url=status.pr_url,
                                acus_consumed=status.acus_consumed,
                            )
                            await set_status(status)
                    except Exception:
                        logger.debug(
                            "pr_merge_check_failed issue_id=%s pr_url=%s",
                            iid,
                            status.pr_url,
                        )
            result[iid] = status
        return result
    finally:
        if devin is not None:
            await devin.aclose()


async def refresh_from_devin(
    status: FixIssueStatus, client: DevinClient
) -> FixIssueStatus:
    if not status.session_id:
        return status
    try:
        raw = await client.get_session(status.session_id)
    except Exception:
        logger.debug(
            "devin_status_refresh_failed issue_id=%s session_id=%s",
            status.issue_id,
            status.session_id,
        )
        return status

    status_str: str = raw.get("status") or ""
    pr_url = first_pr_url(raw.get("pull_requests") or []) or status.pr_url
    refreshed = FixIssueStatus(
        issue_id=status.issue_id,
        state=DevinActionState.FIXED if pr_url else status.state,
        session_id=status.session_id,
        session_url=raw.get("url") or status.session_url,
        pr_url=pr_url,
        acus_consumed=parse_acus(raw.get("acus_consumed")),
        error=status.error,
    )
    if status_str in _TERMINAL_STATUSES and not pr_url:
        refreshed = FixIssueStatus(
            issue_id=status.issue_id,
            state=DevinActionState.NOT_FIXED,
            session_id=status.session_id,
            session_url=raw.get("url") or status.session_url,
            acus_consumed=refreshed.acus_consumed,
            error=(
                f"Devin session ended ({status_str}, "
                f"{raw.get('status_detail') or status_str}) without a pull request"
            ),
        )

    await set_status(refreshed)
    return refreshed


def first_pr_url(pull_requests: list[dict[str, Any]]) -> str | None:
    for pr in pull_requests:
        url = pr.get("pr_url") or pr.get("url")
        if url:
            return url
    return None


def parse_pr_url(url: str) -> int | None:
    """Extract the PR number from a GitHub pull request URL."""
    m = re.match(r"https://github\.com/[^/]+/[^/]+/pull/(\d+)", url)
    if m:
        return int(m.group(1))
    return None


def parse_acus(value: Any) -> float | None:
    if value is None:
        return None
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return None
    return parsed if math.isfinite(parsed) else None
