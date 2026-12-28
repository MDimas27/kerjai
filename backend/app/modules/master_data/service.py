"""Master data services (FR-004; INV-01, INV-07; audit FR-100).

Generic CRUD across the R0 master entities. Deactivation only - no delete path
(FR-004 AC-2). Item has no costing fields (TODO-DECISION(OD-02)); TaxCode has no
rate or tax engine (TODO-DECISION(OD-03)).
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ValidationError
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import AppError, get_correlation_id
from app.core.tenant_context import TenantScope
from app.modules.audit.schemas import AuditEventDraft
from app.modules.audit.service import AuditService
from app.modules.master_data import models
from app.modules.master_data.schemas import (
    CodeNameCreate,
    CodeNameUpdate,
    CurrencyCreate,
    CurrencyRead,
    CurrencyUpdate,
    CustomerRead,
    ItemCreate,
    ItemRead,
    ItemUpdate,
    PartyCreate,
    PartyUpdate,
    SupplierRead,
    TaxCodeRead,
    UomConversionCreate,
    UomConversionRead,
    UomRead,
    WarehouseCreate,
    WarehouseRead,
    WarehouseUpdate,
)
from app.shared.numbering import ensure_unique_code, normalize_code


@dataclass(frozen=True)
class ResourceConfig:
    key: str
    label: str
    model: type[Any]
    create_schema: type[BaseModel]
    update_schema: type[BaseModel]
    read_schema: type[BaseModel]
    extra_fields: tuple[str, ...] = ()


RESOURCES: dict[str, ResourceConfig] = {
    "uoms": ResourceConfig(
        "uoms", "UOM", models.Uom, CodeNameCreate, CodeNameUpdate, UomRead
    ),
    "currencies": ResourceConfig(
        "currencies", "Currency", models.Currency, CurrencyCreate, CurrencyUpdate, CurrencyRead
    ),
    "warehouses": ResourceConfig(
        "warehouses",
        "Warehouse",
        models.Warehouse,
        WarehouseCreate,
        WarehouseUpdate,
        WarehouseRead,
        ("address",),
    ),
    "items": ResourceConfig(
        "items", "Item", models.Item, ItemCreate, ItemUpdate, ItemRead,
        ("description", "base_uom_id"),
    ),
    "customers": ResourceConfig(
        "customers",
        "Customer",
        models.Customer,
        PartyCreate,
        PartyUpdate,
        CustomerRead,
        ("email", "phone", "address"),
    ),
    "suppliers": ResourceConfig(
        "suppliers",
        "Supplier",
        models.Supplier,
        PartyCreate,
        PartyUpdate,
        SupplierRead,
        ("email", "phone", "address"),
    ),
    "tax-codes": ResourceConfig(
        "tax-codes", "TaxCode", models.TaxCode, CodeNameCreate, CodeNameUpdate, TaxCodeRead
    ),
}


def _jsonable(value: Any) -> Any:
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, UUID):
        return str(value)
    if isinstance(value, dict):
        return {k: _jsonable(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_jsonable(v) for v in value]
    return value


def _snapshot(cfg: ResourceConfig, obj: Any) -> dict[str, Any]:
    data: dict[str, Any] = {
        "code": getattr(obj, "code", None),
        "name": getattr(obj, "name", None),
        "status": getattr(obj, "status", None),
    }
    for field in cfg.extra_fields:
        data[field] = getattr(obj, field, None)
    return _jsonable(data)


def _audit(
    db: Session,
    scope: TenantScope,
    *,
    action: str,
    entity: str,
    entity_id: str,
    before: Mapping[str, object] | None,
    after: Mapping[str, object] | None,
    reason: str | None = None,
) -> None:
    AuditService(db).write(
        AuditEventDraft(
            actor=scope.actor_label,
            actor_user_id=scope.user_id,
            workspace_id=scope.workspace_id,
            company_id=scope.company_id,
            action=action,
            entity=entity,
            entity_id=entity_id,
            before=dict(before) if before is not None else None,
            after=dict(after) if after is not None else None,
            reason=reason,
            request_id=get_correlation_id(),
            source="api",
        )
    )


def get_config(resource: str) -> ResourceConfig:
    cfg = RESOURCES.get(resource)
    if cfg is None:
        raise AppError("NOT_FOUND", "Resource tidak ditemukan.", 404)
    return cfg


def _company_id(scope: TenantScope) -> UUID:
    if scope.company_id is None:
        raise AppError("TENANT_SCOPE_VIOLATION", "Scope company tidak tersedia.", 403)
    return scope.company_id


def validate_payload(
    schema: type[BaseModel], payload: Mapping[str, Any]
) -> BaseModel:
    try:
        return schema.model_validate(dict(payload))
    except ValidationError as exc:
        details = [
            {"field": ".".join(str(p) for p in err.get("loc", [])), "issue": err.get("msg")}
            for err in exc.errors()
        ]
        raise AppError("VALIDATION_FAILED", "Data tidak valid.", 422, details) from exc


def _get(db: Session, scope: TenantScope, cfg: ResourceConfig, entity_id: UUID) -> Any:
    stmt = select(cfg.model).where(
        cfg.model.id == entity_id,
        cfg.model.workspace_id == scope.workspace_id,
        cfg.model.company_id == scope.company_id,
    )
    obj = db.execute(stmt).scalar_one_or_none()
    if obj is None:
        # Cross-tenant access denied by scope filter (INV-25).
        raise AppError("NOT_FOUND", f"{cfg.label} tidak ditemukan.", 404)
    return obj


def _validate_hooks(
    db: Session,
    scope: TenantScope,
    cfg: ResourceConfig,
    values: dict[str, Any],
    existing_id: UUID | None = None,
) -> None:
    if cfg.key == "items":
        uom_id = values.get("base_uom_id")
        if uom_id is not None:
            uom = db.execute(
                select(models.Uom).where(
                    models.Uom.id == uom_id,
                    models.Uom.workspace_id == scope.workspace_id,
                    models.Uom.company_id == scope.company_id,
                )
            ).scalar_one_or_none()
            if uom is None or uom.status != models.STATUS_ACTIVE:
                raise AppError(
                    "VALIDATION_FAILED",
                    "Unit dasar tidak valid atau tidak aktif.",
                    422,
                    [{"field": "base_uom_id", "issue": "invalid"}],
                )


def list_entities(
    db: Session,
    scope: TenantScope,
    resource: str,
    *,
    q: str | None = None,
    status: str | None = None,
    page: int = 1,
    page_size: int = 25,
) -> tuple[list[Any], int]:
    cfg = get_config(resource)
    base = select(cfg.model).where(
        cfg.model.workspace_id == scope.workspace_id,
        cfg.model.company_id == scope.company_id,
    )
    count = select(func.count(cfg.model.id)).where(
        cfg.model.workspace_id == scope.workspace_id,
        cfg.model.company_id == scope.company_id,
    )
    if status:
        base = base.where(cfg.model.status == status)
        count = count.where(cfg.model.status == status)
    if q:
        like = f"%{q.lower()}%"
        condition = func.lower(cfg.model.code).like(like) | func.lower(cfg.model.name).like(like)
        base = base.where(condition)
        count = count.where(condition)
    total = int(db.execute(count).scalar_one())
    stmt = base.order_by(cfg.model.code.asc()).offset((page - 1) * page_size).limit(page_size)
    return list(db.execute(stmt).scalars().all()), total


def get_entity(db: Session, scope: TenantScope, resource: str, entity_id: UUID) -> Any:
    return _get(db, scope, get_config(resource), entity_id)


def create_entity(
    db: Session,
    scope: TenantScope,
    resource: str,
    payload: Mapping[str, Any],
    *,
    commit: bool = True,
) -> Any:
    cfg = get_config(resource)
    data = validate_payload(cfg.create_schema, payload)
    values = data.model_dump()
    code = ensure_unique_code(
        db,
        cfg.model,
        workspace_id=scope.workspace_id,
        company_id=_company_id(scope),
        code=str(values["code"]),
    )
    values["code"] = code
    _validate_hooks(db, scope, cfg, values)
    obj = cfg.model(workspace_id=scope.workspace_id, company_id=scope.company_id, **values)
    db.add(obj)
    db.flush()
    _audit(
        db,
        scope,
        action="create",
        entity=cfg.label.lower(),
        entity_id=str(obj.id),
        before=None,
        after=_snapshot(cfg, obj),
    )
    if commit:
        db.commit()
        db.refresh(obj)
    else:
        db.flush()
    return obj


def update_entity(
    db: Session,
    scope: TenantScope,
    resource: str,
    entity_id: UUID,
    payload: Mapping[str, Any],
) -> Any:
    cfg = get_config(resource)
    obj = _get(db, scope, cfg, entity_id)
    schema = cfg.update_schema
    data = validate_payload(schema, payload)
    changes = data.model_dump(exclude_unset=True)
    for required_field in ("code", "name", "base_uom_id"):
        if required_field in changes and changes[required_field] is None:
            raise AppError(
                "VALIDATION_FAILED",
                "Field wajib tidak boleh null.",
                422,
                [{"field": required_field, "issue": "null_not_allowed"}],
            )
    if "code" in changes:
        changes["code"] = ensure_unique_code(
            db,
            cfg.model,
            workspace_id=scope.workspace_id,
            company_id=_company_id(scope),
            code=str(changes["code"]),
            exclude_id=obj.id,
        )
    _validate_hooks(db, scope, cfg, changes, existing_id=obj.id)
    before = _snapshot(cfg, obj)
    for field, value in changes.items():
        if field in {"code", "name", *cfg.extra_fields}:
            setattr(obj, field, value)
    after = _snapshot(cfg, obj)
    _audit(
        db,
        scope,
        action="update",
        entity=cfg.label.lower(),
        entity_id=str(obj.id),
        before=before,
        after=after,
    )
    db.commit()
    db.refresh(obj)
    return obj


def deactivate_entity(
    db: Session, scope: TenantScope, resource: str, entity_id: UUID, reason: str
) -> Any:
    cfg = get_config(resource)
    obj = _get(db, scope, cfg, entity_id)
    if obj.status == models.STATUS_INACTIVE:
        return obj
    used = count_usage(db, scope, resource, entity_id)
    before = _snapshot(cfg, obj)
    obj.status = models.STATUS_INACTIVE
    after = _snapshot(cfg, obj)
    after["usage_count"] = used
    _audit(
        db,
        scope,
        action="deactivate",
        entity=cfg.label.lower(),
        entity_id=str(obj.id),
        before=before,
        after=after,
        reason=reason,
    )
    db.commit()
    db.refresh(obj)
    return obj


def count_usage(db: Session, scope: TenantScope, resource: str, entity_id: UUID) -> int:
    """Usage count for FR-004 AC-2 (data used by transactions is never deleted)."""

    if resource == "uoms":
        stmt = select(func.count(models.Item.id)).where(
            models.Item.workspace_id == scope.workspace_id,
            models.Item.company_id == scope.company_id,
            models.Item.base_uom_id == entity_id,
        )
        return int(db.execute(stmt).scalar_one())
    if resource == "uom-conversions":
        stmt = select(func.count(models.UomConversion.id)).where(
            models.UomConversion.workspace_id == scope.workspace_id,
            models.UomConversion.company_id == scope.company_id,
            (models.UomConversion.from_uom_id == entity_id)
            | (models.UomConversion.to_uom_id == entity_id),
        )
        return int(db.execute(stmt).scalar_one())
    return 0


def list_conversions(db: Session, scope: TenantScope) -> list[models.UomConversion]:
    stmt = (
        select(models.UomConversion)
        .where(
            models.UomConversion.workspace_id == scope.workspace_id,
            models.UomConversion.company_id == scope.company_id,
        )
        .order_by(models.UomConversion.created_at.asc())
    )
    return list(db.execute(stmt).scalars().all())


def create_conversion(
    db: Session, scope: TenantScope, payload: Mapping[str, Any]
) -> models.UomConversion:
    parsed = validate_payload(UomConversionCreate, payload)
    assert isinstance(parsed, UomConversionCreate)
    data = parsed
    if data.from_uom_id == data.to_uom_id:
        raise AppError(
            "VALIDATION_FAILED",
            "Unit asal dan tujuan tidak boleh sama.",
            422,
            [{"field": "to_uom_id", "issue": "must differ from from_uom_id"}],
        )
    if data.factor <= Decimal("0"):
        raise AppError(
            "VALIDATION_FAILED",
            "Factor konversi harus lebih dari 0.",
            422,
            [{"field": "factor", "issue": "must be > 0"}],
        )
    uom_ids = {data.from_uom_id, data.to_uom_id}
    found = db.execute(
        select(models.Uom).where(
            models.Uom.id.in_(uom_ids),
            models.Uom.workspace_id == scope.workspace_id,
            models.Uom.company_id == scope.company_id,
            models.Uom.status == models.STATUS_ACTIVE,
        )
    ).scalars().all()
    if len(found) != 2:
        raise AppError(
            "VALIDATION_FAILED",
            "Unit konversi tidak valid atau tidak aktif (FR-004 AC-6).",
            422,
            [{"field": "from_uom_id/to_uom_id", "issue": "invalid"}],
        )
    existing = db.execute(
        select(models.UomConversion.id).where(
            models.UomConversion.workspace_id == scope.workspace_id,
            models.UomConversion.company_id == scope.company_id,
            models.UomConversion.from_uom_id == data.from_uom_id,
            models.UomConversion.to_uom_id == data.to_uom_id,
        )
    ).first()
    if existing is not None:
        raise AppError(
            "DUPLICATE_CODE", "Konversi unit sudah ada.", 409
        )
    conv = models.UomConversion(
        workspace_id=scope.workspace_id,
        company_id=scope.company_id,
        from_uom_id=data.from_uom_id,
        to_uom_id=data.to_uom_id,
        factor=data.factor,
    )
    db.add(conv)
    db.flush()
    _audit(
        db,
        scope,
        action="create",
        entity="uom_conversion",
        entity_id=str(conv.id),
        before=None,
        after=_jsonable(
            {
                "from_uom_id": conv.from_uom_id,
                "to_uom_id": conv.to_uom_id,
                "factor": conv.factor,
                "status": conv.status,
            }
        ),
    )
    db.commit()
    db.refresh(conv)
    return conv


def serialize_read(cfg: ResourceConfig, obj: Any) -> BaseModel:
    return cfg.read_schema.model_validate(obj)


def serialize_conversion(conv: models.UomConversion) -> UomConversionRead:
    return UomConversionRead.model_validate(conv)


_ = normalize_code  # referenced by imports; kept for potential direct use
