"""Auto-resolve decisions for GitHub issue webhook payloads."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from app.config import Settings
from app.devin.auto_resolve import get_auto_resolve_enabled
from app.devin.fix_orchestrator import start_fixes
from app.devin.fix_registry import mark_fix_failed, reserve_fix
from app.github.client import GitHubClient
from app.github.constants import VULNERABILITY_LABEL

logger = logging.getLogger(__name__)


async def maybe_auto_resolve_issue(
    *,
    event: str | None,
    action: str | None,
    payload: dict[str, Any],
    settings: Settings,
) -> None:
    if not await get_auto_resolve_enabled():
        return
    issue_id = auto_resolvable_issue_id(event, action, payload)
    if issue_id is None:
        return

    reserved = await reserve_fix(issue_id)
    if reserved is None:
        logger.info(
            "github_webhook_auto_resolve_skip issue_id=%s reason=already_started",
            issue_id,
        )
        return

    logger.info("github_webhook_auto_resolve_start issue_id=%s", issue_id)
    asyncio.create_task(_start_auto_resolve_issue(issue_id, settings))


def auto_resolvable_issue_id(
    event: str | None, action: str | None, payload: dict[str, Any]
) -> int | None:
    if event != "issues" or action not in {"opened", "labeled"}:
        return None

    issue = payload.get("issue")
    if not isinstance(issue, dict):
        return None
    if issue.get("state") != "open":
        return None
    if not has_vulnerability_label(issue):
        return None

    issue_id = issue.get("id")
    return issue_id if isinstance(issue_id, int) else None


def has_vulnerability_label(issue: dict[str, Any]) -> bool:
    labels = issue.get("labels") or []
    for label in labels:
        if isinstance(label, dict) and label.get("name") == VULNERABILITY_LABEL:
            return True
    return False


async def _start_auto_resolve_issue(issue_id: int, settings: Settings) -> None:
    github = GitHubClient(settings)
    try:
        await start_fixes([issue_id], settings=settings, github=github)
    except Exception as exc:  # noqa: BLE001 - keep background failures visible in-row
        logger.warning(
            "github_webhook_auto_resolve_error issue_id=%s exc=%s",
            issue_id,
            exc,
        )
        await mark_fix_failed(issue_id, str(exc))
    finally:
        await github.aclose()
