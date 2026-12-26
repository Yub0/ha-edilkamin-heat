"""Pure recursive redaction helper for diagnostics (no Home Assistant import).

Sensitive keys are matched case-insensitively and ignoring underscores/hyphens
so ``Deadman_Url``, ``deadmanUrl`` and ``DEADMAN_URL`` are all redacted.
Input data is never mutated.
"""
from __future__ import annotations

from typing import Any, FrozenSet

REDACTED = "**REDACTED**"

#: Canonical sensitive keys (lowercase with underscores).
REDACT_KEYS: FrozenSet[str] = frozenset(
    {
        "deadman_url",
        "dead_man_url",
        "ping_url",
        "deadman_ping_url",
        "healthcheck_url",
        "healthchecks_url",
        "uptime_kuma_url",
        "webhook_url",
        "contact_phone",
        "contact_name",
        "phone",
        "phone_number",
        "mobile",
        "contact_email",
        "email",
        "notify_service",
        "token",
        "auth_token",
        "access_token",
        "refresh_token",
        "api_key",
        "apikey",
        "password",
        "passphrase",
        "secret",
        "client_secret",
        "wifi_password",
        "mqtt_password",
        "user_id",
        "context_user_id",
    }
)


def _normalize_key(key: Any) -> str:
    if not isinstance(key, str):
        return ""
    return key.strip().lower().replace("_", "").replace("-", "").replace(" ", "")


_NORMALIZED_REDACT_KEYS = frozenset(_normalize_key(key) for key in REDACT_KEYS)


def is_sensitive_key(key: Any) -> bool:
    """Return True when ``key`` matches a sensitive key (normalized)."""
    if not isinstance(key, str):
        return False
    return _normalize_key(key) in _NORMALIZED_REDACT_KEYS


def redact_data(data: Any) -> Any:
    """Return a deep copy of ``data`` with sensitive keys replaced by REDACTED.

    Dicts and lists/tuples are traversed recursively; scalars are returned
    as-is. A sensitive key replaces its whole value (even nested containers)
    with ``"**REDACTED**"``. The input object is never mutated.
    """
    if isinstance(data, dict):
        redacted = {}
        for key, value in data.items():
            if is_sensitive_key(key):
                redacted[key] = REDACTED
            else:
                redacted[key] = redact_data(value)
        return redacted
    if isinstance(data, list):
        return [redact_data(item) for item in data]
    if isinstance(data, tuple):
        return tuple(redact_data(item) for item in data)
    return data


__all__ = ["REDACTED", "REDACT_KEYS", "is_sensitive_key", "redact_data"]
