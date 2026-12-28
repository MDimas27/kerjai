"""OIDC seam for future SSO (ARD §10.1).

MVP uses application-managed accounts; this interface is a seam only. Do not
build an identity provider here (out of scope R0/R4).
"""

from __future__ import annotations

from typing import Protocol

from app.core.errors import AppError


class OIDCProvider(Protocol):
    def authorization_url(self, state: str) -> str: ...

    async def exchange_code(self, code: str) -> dict[str, str]: ...


class DisabledOIDCProvider:
    """Default provider: OIDC is not enabled in R0."""

    def authorization_url(self, state: str) -> str:
        raise AppError("OIDC_NOT_CONFIGURED", "SSO/OIDC belum diaktifkan.", 501)

    async def exchange_code(self, code: str) -> dict[str, str]:
        raise AppError("OIDC_NOT_CONFIGURED", "SSO/OIDC belum diaktifkan.", 501)


def get_oidc_provider() -> OIDCProvider:
    return DisabledOIDCProvider()
