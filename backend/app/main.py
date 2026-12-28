"""FastAPI application factory (ARD §5.2, §11)."""

from fastapi import FastAPI

from app.core.config import get_settings
from app.core.errors import CorrelationIdMiddleware, register_error_handlers
from app.core.security import CsrfMiddleware, RequestBodyLimitMiddleware
from app.modules.audit.router import router as audit_router
from app.modules.backup.router import router as backup_router
from app.modules.documents.router import router as documents_router
from app.modules.identity.router import auth_router, identity_router
from app.modules.master_data.router import router as master_data_router
from app.modules.system_health.router import router as system_health_router
from app.modules.workspace.router import router as workspace_router


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
    )
    # Order matters: CorrelationIdMiddleware is outermost so errors include it.
    app.add_middleware(RequestBodyLimitMiddleware)
    app.add_middleware(CsrfMiddleware)
    app.add_middleware(CorrelationIdMiddleware)
    register_error_handlers(app)

    app.include_router(auth_router)
    app.include_router(identity_router)
    app.include_router(master_data_router)
    app.include_router(workspace_router)
    app.include_router(audit_router)
    app.include_router(documents_router)
    app.include_router(system_health_router)
    app.include_router(backup_router)

    @app.get("/api/v1/meta")
    def meta() -> dict[str, str]:
        # Minimal anonymous service metadata (F-07: no environment disclosure).
        # System health (FR-101) is a separate task.
        return {"app": settings.app_name}

    return app


app = create_app()
