import { API_BASE, fetchJson } from "@/api/http";
import type { VulnerabilityIssue } from "@/api/types";

export function fetchVulnerabilities(): Promise<VulnerabilityIssue[]> {
  return fetchJson<VulnerabilityIssue[]>("/github/vulnerabilities");
}

export function subscribeGitHubWebhookEvents(onEvent: () => void): () => void {
  const source = new EventSource(`${API_BASE}/github/webhook/events`);
  const listener = () => onEvent();

  source.addEventListener("github-webhook", listener);

  return () => {
    source.removeEventListener("github-webhook", listener);
    source.close();
  };
}
