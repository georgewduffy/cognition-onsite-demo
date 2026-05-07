from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.devin.models import FixIssueRequest, FixIssueStatus


class ComplianceGap(BaseModel):
    id: int
    number: int
    title: str
    state: str
    html_url: str
    labels: list[str] = Field(default_factory=list)
    coverage_standard_label: str
    coverage_standard: str
    control_label: str
    control_area: str
    repo_path: str
    risk: str
    audience_concern: str
    demo_key: str | None = None
    body: str | None = None
    linked_pr_number: int | None = None
    linked_pr_url: str | None = None
    linked_pr_state: str | None = None
    open_pr_number: int | None = None
    open_pr_url: str | None = None


class ComplianceSeedResult(BaseModel):
    created: list[ComplianceGap] = Field(default_factory=list)
    existing: list[ComplianceGap] = Field(default_factory=list)


class ComplianceFixRequest(FixIssueRequest):
    pass


class MetricSource(BaseModel):
    available: bool
    error: str | None = None
    data: dict[str, Any] | None = None


class LocalCoverageMetrics(BaseModel):
    total_gaps: int
    open_gaps: int
    resolved_gaps: int
    sessions_started: int
    sessions_running: int
    prs_ready: int
    acus_consumed: float
    avg_acus_per_session: float | None = None


class ComplianceAnalytics(BaseModel):
    local: LocalCoverageMetrics
    usage: MetricSource
    sessions: MetricSource
    prs: MetricSource
    consumption: MetricSource


class SessionInsightsResponse(BaseModel):
    session_id: str
    status: str | None = None
    raw: dict[str, Any] | None = None
    error: str | None = None


class PlaybookPayload(BaseModel):
    title: str = Field(min_length=1)
    body: str = Field(min_length=1)
    macro: str | None = None


class DevinPlaybook(BaseModel):
    model_config = ConfigDict(extra="allow")

    access_type: str | None = None
    body: str | None = None
    created_at: int | None = None
    created_by: str | None = None
    macro: str | None = None
    org_id: str | None = None
    playbook_id: str
    title: str
    updated_at: int | None = None
    updated_by: str | None = None


class PlaybookListResponse(BaseModel):
    model_config = ConfigDict(extra="allow")

    items: list[DevinPlaybook] = Field(default_factory=list)
    end_cursor: str | None = None
    has_next_page: bool = False
    total: int | None = None
    available: bool = True
    error: str | None = None


ComplianceFixStatusMap = dict[str, FixIssueStatus]
