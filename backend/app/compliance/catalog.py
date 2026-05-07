from __future__ import annotations

from dataclasses import dataclass

COMPLIANCE_LABEL = "compliance-coverage"
DEMO_LABEL = "bofa-demo"

CONTROL_LABELS = {
    "auth": ("0e8a16", "Authentication, authorization, and RLS controls"),
    "pii": ("8b5cf6", "PII handling and privacy controls"),
    "audit": ("0369a1", "Auditability and trace coverage controls"),
    "data-validation": ("f97316", "Input validation and SSRF prevention controls"),
    "security": ("dc2626", "Security hardening and deployment controls"),
}

COVERAGE_STANDARD_LABELS = {
    "transaction-processing": (
        "f59e0b",
        "Transaction processing coverage standard",
        "Transaction Processing",
    ),
    "authentication": (
        "0e8a16",
        "Authentication coverage standard",
        "Authentication",
    ),
    "pii-handling": ("8b5cf6", "PII handling coverage standard", "PII Handling"),
    "audit-logging": ("0369a1", "Audit logging coverage standard", "Audit Logging"),
}

BASE_LABELS = {
    COMPLIANCE_LABEL: ("2563eb", "BofA onsite demo compliance coverage gap"),
    DEMO_LABEL: ("64748b", "Seeded issue for the BofA Devin onsite demo"),
}


@dataclass(frozen=True)
class DemoGap:
    key: str
    title: str
    coverage_standard_label: str
    control_label: str
    control_area: str
    repo_path: str
    risk: str
    audience_concern: str
    summary: str
    acceptance: tuple[str, ...]

    @property
    def labels(self) -> list[str]:
        return [
            COMPLIANCE_LABEL,
            DEMO_LABEL,
            self.coverage_standard_label,
            self.control_label,
        ]

    def body(self) -> str:
        acceptance = "\n".join(f"- [ ] {item}" for item in self.acceptance)
        return f"""<!-- bofa-demo-gap:{self.key} -->
## BofA compliance coverage gap

Control: {self.control_area}
Coverage standard: {self.coverage_standard_label}
Control label: {self.control_label}
Repo path: {self.repo_path}
Risk: {self.risk}
Audience concern: {self.audience_concern}

## Why this matters for the OCC exam
{self.summary}

## Acceptance criteria
{acceptance}

## Devin instructions
Add or improve targeted regression tests first. Make minimal production-code
fixes only if a test exposes a real defect. Link the PR back to this issue and
include evidence a security or OCC reviewer could inspect.
"""


DEMO_GAPS = [
    DemoGap(
        key="guest-token-rls",
        title="Add guest token auth/RLS regression coverage",
        coverage_standard_label="authentication",
        control_label="auth",
        control_area="Authentication and RLS",
        repo_path="superset/security/manager.py",
        risk="Embedded dashboard guest tokens can bypass authorization or row-level security if regressions slip through.",
        audience_concern="VP Engineering wants confidence that millions of digital banking sessions remain isolated by customer and entitlement.",
        summary=(
            "Guest token and row-level-security checks are compliance-critical "
            "because they gate data exposure in embedded analytics flows."
        ),
        acceptance=(
            "Identify the relevant guest token and RLS test surface.",
            "Add regression coverage for denied and allowed access paths.",
            "Run the focused test target or document the command that should pass in CI.",
        ),
    ),
    DemoGap(
        key="dataset-import-url-validation",
        title="Add dataset import URL validation / SSRF regression coverage",
        coverage_standard_label="transaction-processing",
        control_label="data-validation",
        control_area="Transaction processing validation",
        repo_path="superset/commands/dataset/importers",
        risk="Dataset imports that accept untrusted URLs can become SSRF or unsafe-fetch paths.",
        audience_concern="Security needs proof that input validation blocks internal-network and malformed URL cases.",
        summary=(
            "Import flows sit near privileged data movement paths, so URL "
            "validation coverage gives BofA concrete evidence for data ingress controls."
        ),
        acceptance=(
            "Find the dataset import URL validation path.",
            "Add regression tests for blocked internal, malformed, and allowed URL cases.",
            "Keep production changes minimal unless the tests reveal a real validation gap.",
        ),
    ),
    DemoGap(
        key="mcp-auth-audit",
        title="Add MCP auth-default and audit coverage",
        coverage_standard_label="audit-logging",
        control_label="audit",
        control_area="Audit logging and default auth posture",
        repo_path="superset/mcp",
        risk="MCP endpoints can create audit blind spots if default auth and access logging are not tested.",
        audience_concern="Chief Architect needs a repeatable pattern for proving new integration surfaces inherit enterprise controls.",
        summary=(
            "MCP-style integrations are exactly where financial institutions "
            "need default-deny behavior and traceability before broad rollout."
        ),
        acceptance=(
            "Identify MCP auth defaults and audit/event hooks.",
            "Add tests proving unauthorized access is rejected by default.",
            "Add or extend tests that validate auditable events for allowed access.",
        ),
    ),
    DemoGap(
        key="default-credential-hardening",
        title="Add default credential / deployment hardening regression coverage",
        coverage_standard_label="pii-handling",
        control_label="security",
        control_area="PII handling deployment controls",
        repo_path="superset/config.py",
        risk="Default credentials or insecure deployment defaults can violate internal security policy in regulated environments.",
        audience_concern="Security and platform leaders need evidence that unsafe defaults cannot reach production unnoticed.",
        summary=(
            "Deployment defaults are a high-leverage control for BofA because "
            "they prevent repeated misconfiguration across many downstream teams."
        ),
        acceptance=(
            "Locate the hardening/default credential checks or config tests.",
            "Add regression coverage for unsafe defaults and secure override behavior.",
            "Document any environment assumptions in the PR for security review.",
        ),
    ),
]


def label_definitions() -> dict[str, tuple[str, str]]:
    labels = dict(BASE_LABELS)
    labels.update(CONTROL_LABELS)
    labels.update(
        {
            name: (color, description)
            for name, (color, description, _) in COVERAGE_STANDARD_LABELS.items()
        }
    )
    return labels
