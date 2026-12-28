"""Error envelope (docs/05 §5) and correlation ID propagation (FR-100 AC-2)."""

from __future__ import annotations

import re
import uuid
from contextvars import ContextVar
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response

correlation_id_ctx: ContextVar[str] = ContextVar("correlation_id", default="")


def get_correlation_id() -> str:
    cid = correlation_id_ctx.get()
    if not cid:
        cid = str(uuid.uuid4())
        correlation_id_ctx.set(cid)
    return cid


class AppError(Exception):
    def __init__(
        self,
        code: str,
        message: str,
        status_code: int = 400,
        details: list[dict[str, Any]] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details or []


def error_payload(error: dict[str, Any]) -> dict[str, Any]:
    return {"error": error}


def error_response(
    code: str,
    message: str,
    status_code: int,
    details: list[dict[str, Any]] | None = None,
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=error_payload(
            {
                "code": code,
                "message": message,
                "details": details or [],
                "correlation_id": get_correlation_id(),
            }
        ),
    )


CORRELATION_ID_RE = re.compile(r"^[A-Za-z0-9_.:-]{1,64}$")


def sanitize_correlation_id(raw: str | None) -> str:
    if raw and CORRELATION_ID_RE.fullmatch(raw):
        return raw
    return str(uuid.uuid4())


class CorrelationIdMiddleware(BaseHTTPMiddleware):
    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        cid = sanitize_correlation_id(request.headers.get("X-Correlation-ID"))
        token = correlation_id_ctx.set(cid)
        try:
            response = await call_next(request)
            response.headers["X-Correlation-ID"] = cid
            return response
        finally:
            correlation_id_ctx.reset(token)


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def handle_app_error(_: Request, exc: AppError) -> JSONResponse:
        return error_response(exc.code, exc.message, exc.status_code, exc.details)

    @app.exception_handler(RequestValidationError)
    async def handle_validation(_: Request, exc: RequestValidationError) -> JSONResponse:
        details = [
            {"field": ".".join(str(p) for p in err.get("loc", [])[1:]), "issue": err.get("msg")}
            for err in exc.errors()
        ]
        return error_response("VALIDATION_FAILED", "Data tidak valid.", 422, details)

    @app.exception_handler(IntegrityError)
    async def handle_integrity(_: Request, exc: IntegrityError) -> JSONResponse:
        # Race conditions hit DB constraints despite application checks (M-3).
        is_unique = "unique" in str(getattr(exc, "orig", exc)).lower()
        code = "DUPLICATE_CODE" if is_unique else "INTEGRITY_ERROR"
        return error_response(
            code, "Data konflik dengan data yang sudah ada.", 409
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_http(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        code = "NOT_FOUND" if exc.status_code == 404 else "HTTP_ERROR"
        message = "Data tidak ditemukan." if exc.status_code == 404 else str(exc.detail)
        return error_response(code, message, exc.status_code)

    @app.exception_handler(Exception)
    async def handle_unexpected(_: Request, __: Exception) -> JSONResponse:
        # Do not leak internals (ARD §10.3).
        return error_response(
            "INTERNAL_ERROR", "Terjadi kesalahan pada server.", 500
        )
