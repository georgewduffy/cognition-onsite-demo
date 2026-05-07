from __future__ import annotations

from app.compliance.models import ComplianceGap


def build_compliance_prompt(gap: ComplianceGap, repo: str, body: str | None) -> str:
    issue_body = (body or gap.body or "").strip() or "(no issue body provided)"
    return f"""You are Devin acting as a Bank of America compliance coverage agent.

Repository: `{repo}`
Issue: #{gap.number} - {gap.title}
Issue URL: {gap.html_url}

Control area: {gap.control_area}
Coverage standard: {gap.coverage_standard}
Control label: {gap.control_label}
Relevant repo path: {gap.repo_path}
Risk: {gap.risk}
Executive / security concern: {gap.audience_concern}

Issue body:
---
{issue_body}
---

Objective:
Add or improve targeted tests that prove this compliance-critical path is
covered for an OCC/security review. Prioritize regression tests over production
changes. Make the smallest production-code fix only if the new test exposes a
real defect.

Rules:
1. Stay focused on this control path; do not refactor unrelated code.
2. Link the pull request back to issue #{gap.number}.
3. In the PR description, include the tests added, commands run, and what
   evidence an OCC examiner or BofA security reviewer should inspect.
4. If a full test run is too expensive, run the narrowest relevant test target
   and document the broader CI expectation.

Return when the pull request is open. Do not ask clarifying questions; use the
issue and repository context to make the best targeted coverage improvement.
"""
