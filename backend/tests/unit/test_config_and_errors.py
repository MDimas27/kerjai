"""Fix-cycle tests: production guard (M-5), correlation id sanitize (M-4), OIDC seam (M-7)."""

import pytest

from app.core.config import Settings
from app.core.errors import AppError, sanitize_correlation_id
from app.core.oidc import DisabledOIDCProvider, get_oidc_provider


def test_production_requires_secure_cookie_and_explicit_q5(monkeypatch) -> None:
    for key in (
        "KERJAI_SESSION_TTL_MINUTES",
        "KERJAI_SESSION_IDLE_TIMEOUT_MINUTES",
        "KERJAI_LOGIN_RATE_LIMIT_MAX_ATTEMPTS",
        "KERJAI_LOGIN_RATE_LIMIT_WINDOW_SECONDS",
        "KERJAI_PASSWORD_MIN_LENGTH",
    ):
        monkeypatch.delenv(key, raising=False)
    with pytest.raises(ValueError):
        Settings(environment="production", cookie_secure=True, _env_file=None)
    with pytest.raises(ValueError):
        Settings(environment="production", cookie_secure=False, _env_file=None)
    monkeypatch.setenv("KERJAI_SESSION_TTL_MINUTES", "60")
    monkeypatch.setenv("KERJAI_SESSION_IDLE_TIMEOUT_MINUTES", "30")
    monkeypatch.setenv("KERJAI_LOGIN_RATE_LIMIT_MAX_ATTEMPTS", "5")
    monkeypatch.setenv("KERJAI_LOGIN_RATE_LIMIT_WINDOW_SECONDS", "900")
    monkeypatch.setenv("KERJAI_PASSWORD_MIN_LENGTH", "12")
    monkeypatch.setenv("KERJAI_DOCUMENT_STORAGE_ROOT", "/var/lib/kerjai/documents")
    monkeypatch.setenv("KERJAI_MAX_UPLOAD_BYTES", "10485760")
    monkeypatch.setenv("KERJAI_ALLOWED_UPLOAD_MIMES", "application/pdf")
    settings = Settings(environment="production", cookie_secure=True, _env_file=None)
    assert settings.environment == "production"
    assert settings.cookie_secure is True
    # Q10 must be explicit in production too (R2-06)
    monkeypatch.delenv("KERJAI_MAX_UPLOAD_BYTES")
    with pytest.raises(ValueError):
        Settings(environment="production", cookie_secure=True, _env_file=None)


def test_correlation_id_is_sanitized() -> None:
    assert sanitize_correlation_id("corr-ok_1.2:3") == "corr-ok_1.2:3"
    long_value = "x" * 200
    sanitized = sanitize_correlation_id(long_value)
    assert sanitized != long_value
    assert len(sanitized) == 36
    assert len(sanitize_correlation_id(None)) == 36


def test_oidc_seam_is_disabled_by_default() -> None:
    provider = get_oidc_provider()
    assert isinstance(provider, DisabledOIDCProvider)
    with pytest.raises(AppError) as exc:
        provider.authorization_url("state")
    assert exc.value.code == "OIDC_NOT_CONFIGURED"
