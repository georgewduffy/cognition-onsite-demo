from __future__ import annotations

import math
import unittest

from app.devin.fix_polling import parse_acus, parse_pr_url
from app.devin.fix_registry import get_status, reserve_fix, reset_for_tests
from app.devin.models import DevinActionState


class FixHelperTests(unittest.TestCase):
    def test_parse_pr_url_extracts_github_pull_request_number(self):
        self.assertEqual(
            parse_pr_url("https://github.com/georgewduffy/cognition-superset/pull/42"),
            42,
        )
        self.assertIsNone(parse_pr_url("https://github.com/example/repo/issues/42"))
        self.assertIsNone(parse_pr_url("not a url"))

    def test_parse_acus_accepts_finite_numbers_only(self):
        self.assertEqual(parse_acus("1.25"), 1.25)
        self.assertEqual(parse_acus(0), 0.0)
        self.assertIsNone(parse_acus(None))
        self.assertIsNone(parse_acus("not numeric"))
        self.assertIsNone(parse_acus(math.inf))


class FixRegistryTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await reset_for_tests()

    async def asyncTearDown(self):
        await reset_for_tests()

    async def test_reserve_fix_prevents_duplicate_running_attempts(self):
        first = await reserve_fix(123)
        second = await reserve_fix(123)

        self.assertIsNotNone(first)
        self.assertIsNone(second)
        self.assertEqual(get_status(123).state, DevinActionState.REQUEST_SENT)
