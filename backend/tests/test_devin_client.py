from __future__ import annotations

import unittest

from app.devin.client import _compact_params, _devin_id


class DevinClientHelperTests(unittest.TestCase):
    def test_devin_id_adds_required_prefix_for_insights_endpoints(self):
        self.assertEqual(_devin_id("abc123"), "devin-abc123")
        self.assertEqual(_devin_id("devin-abc123"), "devin-abc123")

    def test_compact_params_preserves_playbook_cursor_values(self):
        self.assertEqual(
            _compact_params({"first": 100, "after": "cursor", "empty": None}),
            {"first": 100, "after": "cursor"},
        )
