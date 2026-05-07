from __future__ import annotations

import hashlib
import hmac
import unittest

from app.github.webhook import verify_signature


class WebhookSignatureTests(unittest.TestCase):
    def test_accepts_valid_hmac_sha256_signature(self):
        secret = "shared-secret"
        payload = b'{"action":"opened"}'
        digest = hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()

        self.assertTrue(
            verify_signature(
                secret=secret,
                payload=payload,
                header_value=f"sha256={digest}",
            )
        )

    def test_rejects_missing_or_invalid_signature(self):
        self.assertFalse(
            verify_signature(secret="secret", payload=b"{}", header_value=None)
        )
        self.assertFalse(
            verify_signature(secret="secret", payload=b"{}", header_value="bad")
        )
        self.assertFalse(
            verify_signature(
                secret="secret",
                payload=b"{}",
                header_value="sha256=not-the-right-digest",
            )
        )
