"""Application settings.

Values below are development placeholders. Production values for session TTL,
rate limits and password policy MUST be decided by the PO (Q5, brief §8;
TODO-DECISION(Q5)). Do not treat them as business rules.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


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


@lru_cache
def get_settings() -> Settings:
    return Settings()
