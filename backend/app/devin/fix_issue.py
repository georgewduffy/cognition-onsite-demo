"""Compatibility facade for Devin issue-fix orchestration.

The implementation is split across registry, startup, and polling modules.
This module keeps the original import path stable for routers and tests.
"""

from __future__ import annotations

from app.devin.fix_orchestrator import build_prompt, start_fix, start_fixes
from app.devin.fix_polling import (
    check_and_promote_fixed,
    first_pr_url,
    parse_acus,
    parse_pr_url,
    poll_session,
    refresh_from_devin,
)
from app.devin.fix_registry import (
    get_status,
    get_statuses,
    mark_fix_failed,
    reserve_fix,
    reset_for_tests,
    set_error,
    set_status,
)

__all__ = [
    "build_prompt",
    "check_and_promote_fixed",
    "first_pr_url",
    "get_status",
    "get_statuses",
    "mark_fix_failed",
    "parse_acus",
    "parse_pr_url",
    "poll_session",
    "refresh_from_devin",
    "reserve_fix",
    "reset_for_tests",
    "set_error",
    "set_status",
    "start_fix",
    "start_fixes",
]
