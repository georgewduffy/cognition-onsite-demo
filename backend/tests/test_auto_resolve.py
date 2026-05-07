from __future__ import annotations

import unittest

from app.github.auto_resolve import auto_resolvable_issue_id


def _payload(*, state: str = "open", labels: list[str] | None = None):
    return {
        "issue": {
            "id": 123,
            "state": state,
            "labels": [{"name": label} for label in (labels or [])],
        }
    }


class AutoResolveDecisionTests(unittest.TestCase):
    def test_accepts_open_vulnerability_issue_events(self):
        payload = _payload(labels=["vulnerability", "xss"])

        self.assertEqual(
            auto_resolvable_issue_id("issues", "opened", payload),
            123,
        )
        self.assertEqual(
            auto_resolvable_issue_id("issues", "labeled", payload),
            123,
        )

    def test_rejects_non_matching_webhook_payloads(self):
        self.assertIsNone(
            auto_resolvable_issue_id(
                "issues", "closed", _payload(labels=["vulnerability"])
            )
        )
        self.assertIsNone(
            auto_resolvable_issue_id("pull_request", "opened", _payload())
        )
        self.assertIsNone(
            auto_resolvable_issue_id("issues", "opened", _payload(labels=["bug"]))
        )
        self.assertIsNone(
            auto_resolvable_issue_id(
                "issues", "opened", _payload(state="closed", labels=["vulnerability"])
            )
        )
