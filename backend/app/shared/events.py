"""Shared request/correlation helpers (FR-100 AC-2; PRD §7.6)."""

from __future__ import annotations

import uuid

from app.core.errors import correlation_id_ctx, get_correlation_id


def new_correlation_id() -> str:
    return str(uuid.uuid4())


def current_correlation_id() -> str:
    return get_correlation_id()


__all__ = ["new_correlation_id", "current_correlation_id", "correlation_id_ctx"]
