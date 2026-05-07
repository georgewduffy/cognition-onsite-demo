export interface HealthResponse {
  status: string;
}

export interface TestResponse {
  original: string;
  scrambled: string;
}

export interface VulnerabilityIssue {
  id: number;
  number: number;
  title: string;
  state: string;
  html_url: string;
  labels: string[];
  vulnerability_type: string | null;
  linked_pr_number: number | null;
  linked_pr_url: string | null;
  linked_pr_state: string | null;
  open_pr_number: number | null;
  open_pr_url: string | null;
}

export const DevinActionState = {
  NOT_FIXED: "NOT_FIXED",
  REQUEST_SENT: "REQUEST_SENT",
  FIXING: "FIXING",
  FIXED: "FIXED",
  RESOLVED: "RESOLVED",
} as const;
export type DevinActionState =
  (typeof DevinActionState)[keyof typeof DevinActionState];

export interface FixIssueStatus {
  issue_id: number;
  state: DevinActionState;
  session_id: string | null;
  session_url: string | null;
  pr_url: string | null;
  acus_consumed: number | null;
  error: string | null;
}

export interface AutoResolveState {
  enabled: boolean;
}

export interface ComplianceGap {
  id: number;
  number: number;
  title: string;
  state: string;
  html_url: string;
  labels: string[];
  coverage_standard_label: string;
  coverage_standard: string;
  control_label: string;
  control_area: string;
  repo_path: string;
  risk: string;
  audience_concern: string;
  demo_key: string | null;
  body: string | null;
  linked_pr_number: number | null;
  linked_pr_url: string | null;
  linked_pr_state: string | null;
  open_pr_number: number | null;
  open_pr_url: string | null;
}

export interface ComplianceSeedResult {
  created: ComplianceGap[];
  existing: ComplianceGap[];
}

export interface MetricSource {
  available: boolean;
  error: string | null;
  data: Record<string, unknown> | null;
}

export interface LocalCoverageMetrics {
  total_gaps: number;
  open_gaps: number;
  resolved_gaps: number;
  sessions_started: number;
  sessions_running: number;
  prs_ready: number;
  acus_consumed: number;
  avg_acus_per_session: number | null;
}

export interface ComplianceAnalytics {
  local: LocalCoverageMetrics;
  usage: MetricSource;
  sessions: MetricSource;
  prs: MetricSource;
  consumption: MetricSource;
}

export interface SessionInsightsResponse {
  session_id: string;
  status: string | null;
  raw: Record<string, unknown> | null;
  error: string | null;
}

export interface DevinPlaybook {
  access_type: string | null;
  body: string | null;
  created_at: number | null;
  created_by: string | null;
  macro: string | null;
  org_id: string | null;
  playbook_id: string;
  title: string;
  updated_at: number | null;
  updated_by: string | null;
}

export interface PlaybookListResponse {
  items: DevinPlaybook[];
  end_cursor: string | null;
  has_next_page: boolean;
  total: number | null;
  available: boolean;
  error: string | null;
}

export interface PlaybookPayload {
  title: string;
  body: string;
  macro: string | null;
}
