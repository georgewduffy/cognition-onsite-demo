"""In-memory status registry for Devin issue remediation attempts."""

from __future__ import annotations

import asyncio

from app.devin.models import DevinActionState, FixIssueStatus

_NON_STARTABLE_STATES = {
    DevinActionState.REQUEST_SENT,
    DevinActionState.FIXING,
    DevinActionState.FIXED,
    DevinActionState.RESOLVED,
}

_REGISTRY: dict[int, FixIssueStatus] = {}
_TASKS: dict[int, asyncio.Task[None]] = {}
_LOCK = asyncio.Lock()


def get_status(issue_id: int) -> FixIssueStatus:
    """Return the current fix status for ``issue_id``."""
    existing = _REGISTRY.get(issue_id)
    if existing is not None:
        return existing
    return FixIssueStatus(issue_id=issue_id, state=DevinActionState.NOT_FIXED)


def get_statuses(issue_ids: list[int]) -> dict[int, FixIssueStatus]:
    """Batch-read current statuses for a list of issue ids."""
    return {iid: get_status(iid) for iid in issue_ids}


async def reserve_fix(issue_id: int) -> FixIssueStatus | None:
    """Reserve an issue for an asynchronous fix attempt.

    Returns ``None`` when a fix is already pending, running, or complete.
    This prevents webhook redeliveries from starting duplicate Devin sessions.
    """
    async with _LOCK:
        existing = _REGISTRY.get(issue_id)
        if existing is not None and existing.state in _NON_STARTABLE_STATES:
            return None

        status = FixIssueStatus(
            issue_id=issue_id,
            state=DevinActionState.REQUEST_SENT,
        )
        _REGISTRY[issue_id] = status
        return status


async def set_status(status: FixIssueStatus) -> None:
    async with _LOCK:
        _REGISTRY[status.issue_id] = status


async def set_error(
    issue_id: int,
    message: str,
    session_id: str | None,
    *,
    session_url: str | None = None,
) -> None:
    async with _LOCK:
        _REGISTRY[issue_id] = FixIssueStatus(
            issue_id=issue_id,
            state=DevinActionState.NOT_FIXED,
            session_id=session_id,
            session_url=session_url,
            error=message,
        )


async def mark_fix_failed(issue_id: int, message: str) -> None:
    await set_error(issue_id, message, session_id=None)


async def set_status_and_pop_task(
    status: FixIssueStatus,
) -> asyncio.Task[None] | None:
    """Save a new status and remove any previously registered poll task."""
    async with _LOCK:
        _REGISTRY[status.issue_id] = status
        return _TASKS.pop(status.issue_id, None)


async def register_task(issue_id: int, task: asyncio.Task[None]) -> None:
    async with _LOCK:
        _TASKS[issue_id] = task


async def clear_task_if_current(
    issue_id: int, task: asyncio.Task[None] | None
) -> None:
    """Drop a completed poll task only if it is still the registered task."""
    async with _LOCK:
        if _TASKS.get(issue_id) is task:
            _TASKS.pop(issue_id, None)


async def reset_for_tests() -> None:
    """Clear registry state for isolated stdlib unit tests."""
    async with _LOCK:
        for task in _TASKS.values():
            if not task.done():
                task.cancel()
        _TASKS.clear()
        _REGISTRY.clear()
