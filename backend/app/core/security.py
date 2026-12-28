"""Security primitives: password hashing, tokens, rate limit, CSRF, cookies.

Password hashing uses Argon2id (ARD §10.1; FR-003 AC-1). Session/rate-limit
values come from settings (placeholders - TODO-DECISION(Q5)).
"""

from __future__ import annotations

import hashlib
import secrets
import time
from collections import defaultdict
from threading import Lock

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from app.core.config import get_settings
from app.core.errors import AppError, error_response

BODY_OVERHEAD_BYTES = 1_048_576


class RequestBodyLimitMiddleware(BaseHTTPMiddleware):
    """R2-10: reject oversized declared bodies before multipart parsing."""

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        settings = get_settings()
        limit = settings.max_upload_bytes + BODY_OVERHEAD_BYTES
        declared = request.headers.get("content-length")
        if declared and declared.isdigit() and int(declared) > limit:
            return error_response(
                "PAYLOAD_TOO_LARGE", "Ukuran permintaan melebihi batas.", 413
            )
        return await call_next(request)

_hasher = PasswordHasher()  # argon2id is the default in argon2-cffi

SESSION_COOKIE = "kerjai_session"
CSRF_COOKIE = "kerjai_csrf"
CSRF_HEADER = "X-CSRF-Token"
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}
CSRF_EXEMPT_PATHS = {
    "/api/v1/auth/login",
    "/api/v1/auth/setup/bootstrap",
    "/api/v1/auth/accept-invite",
}


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def validate_password_policy(password: str) -> None:
    settings = get_settings()
    # TODO-DECISION(Q5): policy beyond minimum length is not decided by PO.
    if len(password) < settings.password_min_length:
        raise AppError(
            "WEAK_PASSWORD",
            f"Password minimal {settings.password_min_length} karakter.",
            422,
            [{"field": "password", "issue": "too_short"}],
        )


def generate_token(nbytes: int = 32) -> str:
    return secrets.token_urlsafe(nbytes)


def hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


class LoginRateLimiter:
    """In-memory failed-login limiter (config-driven; TODO-DECISION(Q5))."""

    def __init__(self) -> None:
        self._failures: dict[str, list[float]] = defaultdict(list)
        self._lock = Lock()

    def _prune(self, key: str, now: float, window: int) -> list[float]:
        recent = [t for t in self._failures.get(key, []) if now - t < window]
        self._failures[key] = recent
        return recent

    def ensure_allowed(self, key: str) -> None:
        settings = get_settings()
        now = time.time()
        with self._lock:
            recent = self._prune(key, now, settings.login_rate_limit_window_seconds)
            if len(recent) >= settings.login_rate_limit_max_attempts:
                raise AppError(
                    "RATE_LIMITED",
                    "Terlalu banyak percobaan login. Coba lagi nanti.",
                    429,
                )

    def record_failure(self, key: str) -> None:
        settings = get_settings()
        now = time.time()
        with self._lock:
            recent = self._prune(key, now, settings.login_rate_limit_window_seconds)
            recent.append(now)
            self._failures[key] = recent

    def reset(self, key: str) -> None:
        with self._lock:
            self._failures.pop(key, None)

    def reset_all(self) -> None:
        with self._lock:
            self._failures.clear()


rate_limiter = LoginRateLimiter()


class CsrfMiddleware(BaseHTTPMiddleware):
    """Double-submit CSRF protection for cookie-authenticated requests (ARD §10.3)."""

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        settings = get_settings()
        if (
            settings.csrf_enabled
            and request.method not in SAFE_METHODS
            and request.url.path not in CSRF_EXEMPT_PATHS
            and request.cookies.get(SESSION_COOKIE)
        ):
            cookie_csrf = request.cookies.get(CSRF_COOKIE, "")
            header_csrf = request.headers.get(CSRF_HEADER, "")
            if not cookie_csrf or not secrets.compare_digest(cookie_csrf, header_csrf):
                return error_response("CSRF_INVALID", "Token CSRF tidak valid.", 403)
        return await call_next(request)


def set_session_cookies(response: Response, token: str, csrf_token: str) -> None:
    settings = get_settings()
    response.set_cookie(
        SESSION_COOKIE,
        token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        path="/",
    )
    response.set_cookie(
        CSRF_COOKIE,
        csrf_token,
        httponly=False,
        secure=settings.cookie_secure,
        samesite="lax",
        path="/",
    )


def clear_session_cookies(response: Response) -> None:
    response.delete_cookie(SESSION_COOKIE, path="/")
    response.delete_cookie(CSRF_COOKIE, path="/")
