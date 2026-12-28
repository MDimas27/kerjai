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
    # Q10 (FR-090/INV-29): production must set document upload limits explicitly.
    "KERJAI_DOCUMENT_STORAGE_ROOT",
    "KERJAI_MAX_UPLOAD_BYTES",
    "KERJAI_ALLOWED_UPLOAD_MIMES",
)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="KERJAI_", extra="ignore")

    app_name: str = "KERJAI ERP API"
    # Informational version shown by System Health (FR-101 AC-1; OD-24 informational).
    app_version: str = "0.1.0"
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

    # TODO-DECISION(Q10): document upload limits/MIME allowlist are development
    # placeholders; the PO must set production values (AGENTS.md §4). Do not
    # treat these numbers as business rules.
    document_storage_root: str = "./data/documents"
    max_upload_bytes: int = 10_485_760
    allowed_upload_mimes: str = (
        "application/pdf,image/png,image/jpeg,text/plain,text/csv"
    )
    # FR-090 AC-3 "malware scanning bila tersedia": seam only, no AV engine in
    # the ARD stack (§1.1).
    malware_scan_enabled: bool = False

    # FR-102 Backup & Restore. OQ1 decided Option (a) - ADR-014: AES-256-GCM
    # (cryptography pin) + key file outside backup_root. Default "none" keeps
    # backups fail-closed (never VERIFIED) until an operator configures both
    # algorithm = "aes-256-gcm" and a valid key path. RPO/RTO (OD-08) and
    # retention/offsite (OD-20) remain TODO-DECISION.
    backup_root: str = "./data/backups"
    backup_encryption_key_path: str = ""
    backup_encryption_algorithm: str = "none"

    bootstrap_token: str | None = None
    bootstrap_admin_password: str | None = None
    cors_origins: str = ""

    @property
    def allowed_upload_mime_set(self) -> frozenset[str]:
        return frozenset(
            item.strip().lower()
            for item in self.allowed_upload_mimes.split(",")
            if item.strip()
        )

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
