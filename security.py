"""Small security helpers for optional administrator-only demo operations."""

import hmac
import os


MIN_ADMIN_TOKEN_LENGTH = 32


def demo_reset_is_enabled() -> bool:
    """Demo reset is off by default and requires a strong server-side token."""
    enabled = os.getenv("DEMO_RESET_ENABLED", "false").strip().lower() in {"1", "true", "yes"}
    token = os.getenv("DEMO_RESET_TOKEN", "").strip()
    return enabled and len(token) >= MIN_ADMIN_TOKEN_LENGTH


def demo_reset_token_matches(supplied_token: str, configured_token: str) -> bool:
    """Constant-time comparison for the optional administrator reset token."""
    configured = (configured_token or "").strip()
    supplied = supplied_token or ""
    return len(configured) >= MIN_ADMIN_TOKEN_LENGTH and bool(supplied) and hmac.compare_digest(supplied, configured)
