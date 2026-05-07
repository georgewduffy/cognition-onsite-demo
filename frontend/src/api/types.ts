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
