"""Application settings.

Values below are development placeholders. Production values for session TTL,
rate limits and password policy MUST be decided by the PO (Q5, brief §8;
TODO-DECISION(Q5)). Do not treat them as business rules.
"""

import os
from functools import lru_cache

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PRODUCTION_REQUIRED_ENV = (
    "KERJAI_SESSION_TTL_MINUTES",
    "KERJAI_SESSION_IDLE_TIMEOUT_MINUTES",
    "KERJAI_LOGIN_RATE_LIMIT_MAX_ATTEMPTS",
    "KERJAI_LOGIN_RATE_LIMIT_WINDOW_SECONDS",
    "KERJAI_PASSWORD_MIN_LENGTH",
)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="KERJAI_", extra="ignore")

    app_name: str = "KERJAI ERP API"
    environment: str = "development"
    database_url: str = "sqlite:///./kerjai_dev.db"

    # TODO-DECISION(Q5): session / rate-limit / password policy values are
    # placeholders until the PO sets production values (AGENTS.md §4).
    session_ttl_minutes: int = 60
    session_idle_timeout_minutes: int = 30
    login_rate_limit_max_attempts: int = 5
    login_rate_limit_window_seconds: int = 900
    password_min_length: int = 12
    # TODO-DECISION(Q6/Q5): invite validity placeholder until PO decides.
    invite_ttl_hours: int = 24

    cookie_secure: bool = False
    csrf_enabled: bool = True
    max_import_bytes: int = 1_048_576
    bootstrap_token: str | None = None
    bootstrap_admin_password: str | None = None
    cors_origins: str = ""

    @model_validator(mode="after")
    def _production_guard(self) -> "Settings":
        # M-5: fail-closed for production - no silent insecure defaults.
        if self.environment == "production":
            if not self.cookie_secure:
                raise ValueError("cookie_secure wajib true pada environment production")
            missing = [key for key in PRODUCTION_REQUIRED_ENV if not os.environ.get(key)]
            if missing:
                raise ValueError(
                    "Nilai keamanan Q5 wajib diset eksplisit di production: "
                    + ", ".join(missing)
                )
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
