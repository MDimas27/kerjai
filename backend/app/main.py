"""FastAPI application factory (ARD §5.2, §11)."""

from fastapi import FastAPI

from app.core.config import get_settings
from app.core.errors import CorrelationIdMiddleware, register_error_handlers
from app.modules.workspace.router import router as workspace_router


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
    )
    app.add_middleware(CorrelationIdMiddleware)
    register_error_handlers(app)

    app.include_router(workspace_router)

    @app.get("/api/v1/meta")
    def meta() -> dict[str, str]:
        # Minimal service metadata. System health (FR-101) is a separate task.
        return {"app": settings.app_name, "environment": settings.environment}

    return app


app = create_app()
