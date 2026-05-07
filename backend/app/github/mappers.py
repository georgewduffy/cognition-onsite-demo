"""Mapping helpers from raw GitHub REST payloads to API models."""

from __future__ import annotations

from typing import Any

from app.github.constants import VULNERABILITY_LABEL
from app.github.models import IssueSummary, VulnerabilityIssue


def to_summary(raw: dict[str, Any]) -> IssueSummary:
    """Map a raw GitHub issue payload to an IssueSummary."""
    return IssueSummary(
        number=raw["number"],
        title=raw["title"],
        state=raw["state"],
        html_url=raw["html_url"],
        user_login=(raw.get("user") or {}).get("login"),
        labels=[lbl["name"] for lbl in raw.get("labels", [])],
        body=raw.get("body"),
    )


def to_vulnerability(raw: dict[str, Any]) -> VulnerabilityIssue:
    """Map a raw GitHub issue payload to a VulnerabilityIssue."""
    labels = [lbl["name"] for lbl in raw.get("labels", [])]
    vulnerability_type = next(
        (name for name in labels if name != VULNERABILITY_LABEL), None
    )
    return VulnerabilityIssue(
        id=raw["id"],
        number=raw["number"],
        title=raw["title"],
        state=raw["state"],
        html_url=raw["html_url"],
        labels=labels,
        vulnerability_type=vulnerability_type,
    )
