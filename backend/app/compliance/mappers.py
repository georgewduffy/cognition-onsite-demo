from __future__ import annotations

import re
from typing import Any

from app.compliance.catalog import (
    COMPLIANCE_LABEL,
    CONTROL_LABELS,
    COVERAGE_STANDARD_LABELS,
    DEMO_GAPS,
)
from app.compliance.models import ComplianceGap

_DEMO_BY_KEY = {gap.key: gap for gap in DEMO_GAPS}
_MARKER_RE = re.compile(r"<!--\s*bofa-demo-gap:([a-z0-9-]+)\s*-->")


def to_compliance_gap(raw: dict[str, Any]) -> ComplianceGap:
    labels = [label["name"] for label in raw.get("labels", [])]
    body = raw.get("body") or ""
    demo_key = _parse_demo_key(body)
    seeded = _DEMO_BY_KEY.get(demo_key or "")
    control_label = _control_label(labels, seeded)
    standard_label = _coverage_standard_label(labels, seeded)

    return ComplianceGap(
        id=raw["id"],
        number=raw["number"],
        title=raw["title"],
        state=raw["state"],
        html_url=raw["html_url"],
        labels=labels,
        coverage_standard_label=standard_label,
        coverage_standard=COVERAGE_STANDARD_LABELS[standard_label][2],
        control_label=control_label,
        control_area=_field(body, "Control") or seeded_value(seeded, "control_area"),
        repo_path=_field(body, "Repo path") or seeded_value(seeded, "repo_path"),
        risk=_field(body, "Risk") or seeded_value(seeded, "risk"),
        audience_concern=(
            _field(body, "Audience concern")
            or seeded_value(seeded, "audience_concern")
        ),
        demo_key=demo_key,
        body=body or None,
    )


def enrich_with_linked_pr(
    gap: ComplianceGap, linked_pr: dict[str, Any] | None
) -> ComplianceGap:
    if linked_pr is None:
        return gap
    gap.linked_pr_number = linked_pr.get("number")
    gap.linked_pr_url = linked_pr.get("html_url")
    gap.linked_pr_state = linked_pr.get("state")
    if linked_pr.get("state") == "open":
        gap.open_pr_number = linked_pr.get("number")
        gap.open_pr_url = linked_pr.get("html_url")
    return gap


def _parse_demo_key(body: str) -> str | None:
    match = _MARKER_RE.search(body)
    return match.group(1) if match else None


def _control_label(labels: list[str], seeded) -> str:
    for label in labels:
        if label in CONTROL_LABELS:
            return label
    if seeded is not None:
        return seeded.control_label
    return COMPLIANCE_LABEL


def _coverage_standard_label(labels: list[str], seeded) -> str:
    for label in labels:
        if label in COVERAGE_STANDARD_LABELS:
            return label
    if seeded is not None:
        return seeded.coverage_standard_label
    return "transaction-processing"


def _field(body: str, name: str) -> str | None:
    prefix = f"{name}:"
    for line in body.splitlines():
        if line.startswith(prefix):
            return line[len(prefix) :].strip() or None
    return None


def seeded_value(seeded, attr: str) -> str:
    return getattr(seeded, attr) if seeded is not None else "Unspecified"
