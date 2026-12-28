"""Pagination helpers (docs/05 §4, [PROPOSAL-ADR] followed as default)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from fastapi import Query


@dataclass(frozen=True)
class PageParams:
    page: int = 1
    page_size: int = 25

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size

    @property
    def limit(self) -> int:
        return self.page_size


def page_params(
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
) -> PageParams:
    return PageParams(page=page, page_size=page_size)


def meta_for(
    total: int, params: PageParams, filters: dict[str, Any] | None = None
) -> dict[str, Any]:
    return {
        "page": params.page,
        "page_size": params.page_size,
        "total": total,
        "filters_applied": filters or {},
        "as_of": datetime.now(UTC).isoformat(),
    }
