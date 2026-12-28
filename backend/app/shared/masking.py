"""Sensitive field masking for audit payloads (FR-100 AC-5; INV-27)."""

from __future__ import annotations

from typing import Any

SENSITIVE_KEY_PARTS = (
    "password",
    "passwd",
    "secret",
    "token",
    "api_key",
    "apikey",
    "authorization",
    "cookie",
    "credential",
    "private_key",
)

MASK = "***"


def _is_sensitive(key: str) -> bool:
    lowered = key.lower()
    return any(part in lowered for part in SENSITIVE_KEY_PARTS)


def mask_sensitive(payload: Any) -> Any:
    """Recursively mask sensitive fields; non-dict payloads pass through."""

    if isinstance(payload, dict):
        masked: dict[str, Any] = {}
        for key, value in payload.items():
            if _is_sensitive(str(key)):
                masked[key] = MASK
            else:
                masked[key] = mask_sensitive(value)
        return masked
    if isinstance(payload, list):
        return [mask_sensitive(item) for item in payload]
    return payload
