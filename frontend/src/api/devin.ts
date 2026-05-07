import { fetchJson, postJson, putJson } from "@/api/http";
import type { AutoResolveState, FixIssueStatus } from "@/api/types";

export function fetchAutoResolveState(): Promise<AutoResolveState> {
  return fetchJson<AutoResolveState>("/devin/auto_resolve");
}

export function updateAutoResolveState(
  enabled: boolean
): Promise<AutoResolveState> {
  return putJson<AutoResolveState>("/devin/auto_resolve", { enabled });
}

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

export async function startFixIssues(
  issue_ids: number[]
): Promise<Record<number, FixIssueStatus>> {
  const raw = await postJson<Record<string, FixIssueStatus>>(
    "/devin/fix_issue",
    { issue_ids }
  );
  return decodeStatusMap(raw);
}

export async function fetchFixIssueStatuses(
  issue_ids: number[]
): Promise<Record<number, FixIssueStatus>> {
  if (issue_ids.length === 0) return {};
  const raw = await postJson<Record<string, FixIssueStatus>>(
    "/devin/fix_issue/status",
    { issue_ids }
  );
  return decodeStatusMap(raw);
}
