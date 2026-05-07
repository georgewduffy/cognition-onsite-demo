import { fetchJson, postJson, putJson } from "@/api/http";
import type {
  ComplianceAnalytics,
  ComplianceGap,
  ComplianceSeedResult,
  DevinPlaybook,
  FixIssueStatus,
  PlaybookListResponse,
  PlaybookPayload,
  SessionInsightsResponse,
} from "@/api/types";

function decodeStatusMap(
  raw: Record<string, FixIssueStatus>
): Record<number, FixIssueStatus> {
  const out: Record<number, FixIssueStatus> = {};
  for (const [key, value] of Object.entries(raw)) {
    const id = Number(key);
    if (Number.isFinite(id)) {
      out[id] = value;
    }
  }
  return out;
}

export function fetchComplianceGaps(): Promise<ComplianceGap[]> {
  return fetchJson<ComplianceGap[]>("/compliance/gaps");
}

export function seedComplianceGaps(): Promise<ComplianceSeedResult> {
  return postJson<ComplianceSeedResult>("/compliance/gaps/seed", {});
}

export async function startComplianceFixes(
  issue_ids: number[]
): Promise<Record<number, FixIssueStatus>> {
  const raw = await postJson<Record<string, FixIssueStatus>>("/compliance/fix", {
    issue_ids,
  });
  return decodeStatusMap(raw);
}

export async function fetchComplianceFixStatuses(
  issue_ids: number[]
): Promise<Record<number, FixIssueStatus>> {
  if (issue_ids.length === 0) return {};
  const raw = await postJson<Record<string, FixIssueStatus>>(
    "/compliance/fix/status",
    { issue_ids }
  );
  return decodeStatusMap(raw);
}

export function fetchComplianceAnalytics(): Promise<ComplianceAnalytics> {
  return fetchJson<ComplianceAnalytics>("/compliance/analytics");
}

export function generateComplianceInsights(
  sessionId: string
): Promise<SessionInsightsResponse> {
  return postJson<SessionInsightsResponse>(
    `/compliance/insights/${encodeURIComponent(sessionId)}/generate`,
    {}
  );
}

export function fetchComplianceInsights(
  sessionId: string
): Promise<SessionInsightsResponse> {
  return fetchJson<SessionInsightsResponse>(
    `/compliance/insights/${encodeURIComponent(sessionId)}`
  );
}

export function fetchCompliancePlaybooks(): Promise<PlaybookListResponse> {
  return fetchJson<PlaybookListResponse>("/compliance/playbooks");
}

export function fetchCompliancePlaybook(
  playbookId: string
): Promise<DevinPlaybook> {
  return fetchJson<DevinPlaybook>(
    `/compliance/playbooks/${encodeURIComponent(playbookId)}`
  );
}

export function createCompliancePlaybook(
  payload: PlaybookPayload
): Promise<DevinPlaybook> {
  return postJson<DevinPlaybook>("/compliance/playbooks", payload);
}

export function updateCompliancePlaybook(
  playbookId: string,
  payload: PlaybookPayload
): Promise<DevinPlaybook> {
  return putJson<DevinPlaybook>(
    `/compliance/playbooks/${encodeURIComponent(playbookId)}`,
    payload
  );
}
