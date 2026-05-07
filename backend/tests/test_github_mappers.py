from __future__ import annotations

import unittest

from app.github.mappers import to_summary, to_vulnerability


RAW_ISSUE = {
    "id": 987,
    "number": 12,
    "title": "Fix stored XSS in dashboard markdown",
    "state": "open",
    "html_url": "https://github.com/example/repo/issues/12",
    "user": {"login": "octocat"},
    "labels": [{"name": "vulnerability"}, {"name": "xss"}],
    "body": "Issue body",
}


class GitHubMapperTests(unittest.TestCase):
    def test_to_summary_preserves_issue_fields(self):
        summary = to_summary(RAW_ISSUE)

        self.assertEqual(summary.number, 12)
        self.assertEqual(summary.title, "Fix stored XSS in dashboard markdown")
        self.assertEqual(summary.state, "open")
        self.assertEqual(summary.html_url, "https://github.com/example/repo/issues/12")
        self.assertEqual(summary.user_login, "octocat")
        self.assertEqual(summary.labels, ["vulnerability", "xss"])
        self.assertEqual(summary.body, "Issue body")

    def test_to_vulnerability_preserves_id_and_type(self):
        issue = to_vulnerability(RAW_ISSUE)

        self.assertEqual(issue.id, 987)
        self.assertEqual(issue.number, 12)
        self.assertEqual(issue.title, "Fix stored XSS in dashboard markdown")
        self.assertEqual(issue.state, "open")
        self.assertEqual(issue.labels, ["vulnerability", "xss"])
        self.assertEqual(issue.vulnerability_type, "xss")
