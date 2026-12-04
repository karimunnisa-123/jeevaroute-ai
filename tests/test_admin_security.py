import os
import unittest
from unittest.mock import patch

from security import demo_reset_is_enabled, demo_reset_token_matches


class DemoResetSecurityTests(unittest.TestCase):
    def test_reset_disabled_by_default(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertFalse(demo_reset_is_enabled())

    def test_reset_requires_enabled_flag_and_strong_token(self):
        with patch.dict(os.environ, {"DEMO_RESET_ENABLED": "true", "DEMO_RESET_TOKEN": "short"}, clear=True):
            self.assertFalse(demo_reset_is_enabled())
        with patch.dict(os.environ, {"DEMO_RESET_ENABLED": "false", "DEMO_RESET_TOKEN": "x" * 40}, clear=True):
            self.assertFalse(demo_reset_is_enabled())

    def test_matching_admin_token(self):
        token = "a-random-admin-token-that-is-at-least-32-chars"
        self.assertTrue(demo_reset_token_matches(token, token))

    def test_missing_or_wrong_admin_token_rejected(self):
        token = "a-random-admin-token-that-is-at-least-32-chars"
        self.assertFalse(demo_reset_token_matches("", token))
        self.assertFalse(demo_reset_token_matches("wrong-token", token))

    def test_weak_configured_token_rejected(self):
        self.assertFalse(demo_reset_token_matches("short", "short"))


if __name__ == "__main__":
    unittest.main()
