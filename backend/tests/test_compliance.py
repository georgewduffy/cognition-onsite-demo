from __future__ import annotations

import unittest
from unittest.mock import AsyncMock

from app.compliance.catalog import DEMO_GAPS
from app.compliance.mappers import to_compliance_gap
from app.compliance.models import ComplianceGap
from app.compliance.prompt import build_compliance_prompt
from app.compliance.service import _metric_source


class ComplianceMapperTests(unittest.TestCase):
    def test_to_compliance_gap_reads_labels_and_body_metadata(self):
        body = DEMO_GAPS[0].body()
        raw = {
            "id": 1001,
            "number": 77,
            "title": DEMO_GAPS[0].title,
            "state": "open",
            "html_url": "https://github.com/georgewduffy/cognition-superset/issues/77",
            "labels": [{"name": label} for label in DEMO_GAPS[0].labels],
            "body": body,
        }

        gap = to_compliance_gap(raw)

        self.assertEqual(gap.id, 1001)
        self.assertEqual(gap.number, 77)
        self.assertEqual(gap.coverage_standard_label, "authentication")
        self.assertEqual(gap.coverage_standard, "Authentication")
        self.assertEqual(gap.control_label, "auth")
        self.assertEqual(gap.control_area, "Authentication and RLS")
        self.assertEqual(gap.demo_key, "guest-token-rls")
        self.assertIn("compliance-coverage", gap.labels)


class CompliancePromptTests(unittest.TestCase):
    def test_prompt_frontloads_bofa_coverage_constraints(self):
        gap = ComplianceGap(
            id=1,
            number=2,
            title="Add auth tests",
            state="open",
            html_url="https://github.com/example/repo/issues/2",
            labels=["compliance-coverage", "authentication", "auth"],
            coverage_standard_label="authentication",
            coverage_standard="Authentication",
            control_label="auth",
            control_area="Authentication",
            repo_path="superset/security",
            risk="Unauthorized data access",
            audience_concern="Security wants OCC evidence",
        )

        prompt = build_compliance_prompt(gap, "georgewduffy/cognition-superset", "body")

        self.assertIn("Bank of America compliance coverage agent", prompt)
        self.assertIn("Add or improve targeted tests", prompt)
        self.assertIn("Link the pull request back to issue #2", prompt)
        self.assertIn("OCC examiner", prompt)


class ComplianceAnalyticsTests(unittest.IsolatedAsyncioTestCase):
    async def test_metric_source_falls_back_when_metrics_are_not_available(self):
        failing_call = AsyncMock(side_effect=RuntimeError("permission denied"))

        source = await _metric_source(failing_call())

        self.assertFalse(source.available)
        self.assertEqual(source.error, "permission denied")
        self.assertIsNone(source.data)

    async def test_metric_source_returns_raw_data_when_available(self):
        successful_call = AsyncMock(return_value={"sessions_count": 3})

        source = await _metric_source(successful_call())

        self.assertTrue(source.available)
        self.assertEqual(source.data, {"sessions_count": 3})
