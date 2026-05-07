from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from app.compliance.models import (
    ComplianceAnalytics,
    ComplianceFixRequest,
    ComplianceFixStatusMap,
    ComplianceGap,
    ComplianceSeedResult,
    DevinPlaybook,
    PlaybookListResponse,
    PlaybookPayload,
    SessionInsightsResponse,
)
from app.compliance.service import (
    compliance_analytics,
    compliance_statuses,
    create_playbook,
    generate_insights,
    get_insights,
    get_playbook,
    list_gaps,
    list_playbooks,
    seed_demo_gaps,
    start_compliance_fixes,
    update_playbook,
)
from app.config import Settings, get_settings
from app.github.client import GitHubClient
from app.github.service import get_client as get_github_client

router = APIRouter(prefix="/compliance", tags=["compliance"])


@router.get("/gaps", response_model=list[ComplianceGap])
async def get_compliance_gaps(
    github: GitHubClient = Depends(get_github_client),
) -> list[ComplianceGap]:
    return await list_gaps(github)


@router.post("/gaps/seed", response_model=ComplianceSeedResult)
async def seed_compliance_gaps(
    github: GitHubClient = Depends(get_github_client),
) -> ComplianceSeedResult:
    return await seed_demo_gaps(github)


@router.post("/fix", response_model=ComplianceFixStatusMap)
async def fix_compliance_gaps(
    request: ComplianceFixRequest,
    settings: Settings = Depends(get_settings),
    github: GitHubClient = Depends(get_github_client),
) -> ComplianceFixStatusMap:
    result = await start_compliance_fixes(
        request.issue_ids, settings=settings, github=github
    )
    return {str(issue_id): status for issue_id, status in result.items()}


@router.post("/fix/status", response_model=ComplianceFixStatusMap)
async def get_compliance_fix_statuses(
    request: ComplianceFixRequest,
    settings: Settings = Depends(get_settings),
    github: GitHubClient = Depends(get_github_client),
) -> ComplianceFixStatusMap:
    result = await compliance_statuses(request.issue_ids, github, settings)
    return {str(issue_id): status for issue_id, status in result.items()}


@router.get("/analytics", response_model=ComplianceAnalytics)
async def get_compliance_analytics(
    settings: Settings = Depends(get_settings),
    github: GitHubClient = Depends(get_github_client),
) -> ComplianceAnalytics:
    return await compliance_analytics(settings=settings, github=github)


@router.post(
    "/insights/{session_id}/generate", response_model=SessionInsightsResponse
)
async def generate_compliance_insights(
    session_id: str,
    settings: Settings = Depends(get_settings),
) -> SessionInsightsResponse:
    return await generate_insights(session_id, settings)


@router.get("/insights/{session_id}", response_model=SessionInsightsResponse)
async def get_compliance_insights(
    session_id: str,
    settings: Settings = Depends(get_settings),
) -> SessionInsightsResponse:
    return await get_insights(session_id, settings)


@router.get("/playbooks", response_model=PlaybookListResponse)
async def get_compliance_playbooks(
    first: int = Query(100, ge=1, le=200),
    after: str | None = None,
    settings: Settings = Depends(get_settings),
) -> PlaybookListResponse:
    return await list_playbooks(settings, first=first, after=after)


@router.post("/playbooks", response_model=DevinPlaybook)
async def create_compliance_playbook(
    payload: PlaybookPayload,
    settings: Settings = Depends(get_settings),
) -> DevinPlaybook:
    return await create_playbook(payload, settings)


@router.get("/playbooks/{playbook_id}", response_model=DevinPlaybook)
async def get_compliance_playbook(
    playbook_id: str,
    settings: Settings = Depends(get_settings),
) -> DevinPlaybook:
    return await get_playbook(playbook_id, settings)


@router.put("/playbooks/{playbook_id}", response_model=DevinPlaybook)
async def update_compliance_playbook(
    playbook_id: str,
    payload: PlaybookPayload,
    settings: Settings = Depends(get_settings),
) -> DevinPlaybook:
    return await update_playbook(playbook_id, payload, settings)
