"""Master data API routers (FR-004; INV-25/26; docs/05)."""

from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Body, Depends, File, Header, Query, UploadFile
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.permissions import permission_guard
from app.core.tenant_context import TenantScope
from app.modules.identity.deps import get_current_scope
from app.modules.master_data import import_service, service
from app.modules.master_data.import_schemas import (
    ImportCommitRequest,
    ImportCommitResponse,
    ImportPreviewResponse,
)
from app.modules.master_data.schemas import ReasonRequest
from app.shared.pagination import PageParams, meta_for

router = APIRouter(prefix="/api/v1/master", tags=["master-data"])
DbSession = Annotated[Session, Depends(get_db)]


def _guard(code: str):  # type: ignore[no-untyped-def]
    return permission_guard(code, get_current_scope)


def _register_resource(cfg: service.ResourceConfig) -> None:
    base = f"/{cfg.key}"

    @router.get(base)
    def list_resource(
        db: DbSession,
        scope: Annotated[TenantScope, Depends(_guard("master_data.view"))],
        q: str | None = None,
        status: str | None = None,
        page: int = Query(1, ge=1),
        page_size: int = Query(25, ge=1, le=100),
    ) -> dict[str, Any]:
        items, total = service.list_entities(
            db, scope, cfg.key, q=q, status=status, page=page, page_size=page_size
        )
        filters: dict[str, Any] = {}
        if q:
            filters["q"] = q
        if status:
            filters["status"] = status
        return {
            "data": [service.serialize_read(cfg, item).model_dump(mode="json") for item in items],
            "meta": meta_for(total, PageParams(page=page, page_size=page_size), filters),
        }

    @router.post(base, status_code=201)
    def create_resource(
        payload: Annotated[dict[str, Any], Body()],
        db: DbSession,
        scope: Annotated[TenantScope, Depends(_guard("master_data.create"))],
    ) -> dict[str, Any]:
        obj = service.create_entity(db, scope, cfg.key, payload)
        return service.serialize_read(cfg, obj).model_dump(mode="json")

    @router.get(base + "/{entity_id}")
    def get_resource(
        entity_id: UUID,
        db: DbSession,
        scope: Annotated[TenantScope, Depends(_guard("master_data.view"))],
    ) -> dict[str, Any]:
        obj = service.get_entity(db, scope, cfg.key, entity_id)
        return service.serialize_read(cfg, obj).model_dump(mode="json")

    @router.patch(base + "/{entity_id}")
    def update_resource(
        entity_id: UUID,
        payload: Annotated[dict[str, Any], Body()],
        db: DbSession,
        scope: Annotated[TenantScope, Depends(_guard("master_data.update"))],
    ) -> dict[str, Any]:
        obj = service.update_entity(db, scope, cfg.key, entity_id, payload)
        return service.serialize_read(cfg, obj).model_dump(mode="json")

    @router.post(base + "/{entity_id}/deactivate")
    def deactivate_resource(
        entity_id: UUID,
        payload: ReasonRequest,
        db: DbSession,
        scope: Annotated[TenantScope, Depends(_guard("master_data.admin"))],
    ) -> dict[str, Any]:
        obj = service.deactivate_entity(db, scope, cfg.key, entity_id, payload.reason)
        return service.serialize_read(cfg, obj).model_dump(mode="json")


for _cfg in service.RESOURCES.values():
    _register_resource(_cfg)


@router.post("/{resource}/import/preview", response_model=ImportPreviewResponse)
async def preview_import(
    resource: str,
    db: DbSession,
    scope: Annotated[TenantScope, Depends(_guard("master_data.create"))],
    file: Annotated[UploadFile, File()],
) -> dict[str, Any]:
    settings = get_settings()
    content = await file.read(settings.max_import_bytes + 1)
    batch = import_service.preview_import(
        db,
        scope,
        resource,
        file.filename or "",
        file.content_type,
        content,
    )
    return import_service.preview_summary(batch)


@router.post("/{resource}/import/commit", response_model=ImportCommitResponse)
def commit_import(
    resource: str,
    payload: ImportCommitRequest,
    db: DbSession,
    scope: Annotated[TenantScope, Depends(_guard("master_data.create"))],
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> dict[str, Any]:
    return import_service.commit_import(
        db, scope, resource, payload.preview_id, idempotency_key or ""
    )


@router.get("/uom-conversions")
def list_conversions(
    db: DbSession,
    scope: Annotated[TenantScope, Depends(_guard("master_data.view"))],
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
) -> dict[str, Any]:
    items = service.list_conversions(db, scope)
    start = (page - 1) * page_size
    sliced = items[start : start + page_size]
    return {
        "data": [service.serialize_conversion(c).model_dump(mode="json") for c in sliced],
        "meta": meta_for(len(items), PageParams(page=page, page_size=page_size)),
    }


@router.post("/uom-conversions", status_code=201)
def create_conversion(
    payload: Annotated[dict[str, Any], Body()],
    db: DbSession,
    scope: Annotated[TenantScope, Depends(_guard("master_data.create"))],
) -> dict[str, Any]:
    conv = service.create_conversion(db, scope, payload)
    return service.serialize_conversion(conv).model_dump(mode="json")
