import {
  DevinActionState,
  type ComplianceGap,
  type FixIssueStatus,
} from "@/api/client";

export function getEffectiveCoverageStatus(
  gap: ComplianceGap,
  fixStatuses: Record<number, FixIssueStatus>
): FixIssueStatus | undefined {
  const existing = fixStatuses[gap.id];
  const prUrl = gap.linked_pr_url ?? gap.open_pr_url ?? existing?.pr_url ?? null;

  if (gap.state === "closed") {
    return {
      issue_id: gap.id,
      state: DevinActionState.RESOLVED,
      session_id: existing?.session_id ?? null,
      session_url: existing?.session_url ?? null,
      pr_url: prUrl,
      acus_consumed: existing?.acus_consumed ?? null,
      error: null,
    };
  }

  if (existing?.state === DevinActionState.RESOLVED) {
    return existing;
  }

  if (gap.linked_pr_state === "open" && prUrl) {
    return {
      issue_id: gap.id,
      state: DevinActionState.FIXED,
      session_id: existing?.session_id ?? null,
      session_url: existing?.session_url ?? null,
      pr_url: prUrl,
      acus_consumed: existing?.acus_consumed ?? null,
      error: null,
    };
  }

  return existing;
}

export function isAssignableCoverageGap(
  gap: ComplianceGap,
  fixStatuses: Record<number, FixIssueStatus>
): boolean {
  const status = getEffectiveCoverageStatus(gap, fixStatuses);
  return (
    (status?.state ?? DevinActionState.NOT_FIXED) === DevinActionState.NOT_FIXED
  );
}
