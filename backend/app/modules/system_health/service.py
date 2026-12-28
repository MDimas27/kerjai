"""System health evaluator (FR-101; INV-28; INV-33; ARD §10.4).

TODO-DECISION(OD-07): ai_runtime NOT_CONFIGURED (blocked-by-benchmark).
TODO-DECISION(OD-08): backup NOT_CONFIGURED (RPO/RTO open).
TODO-DECISION(OD-09): license NOT_CONFIGURED (entitlement open).
TODO-DECISION(OD-18): cloud_connection NOT_CONFIGURED (offline scope open).
TODO-DECISION(OD-23): queue NOT_CONFIGURED (runtime job queue open/ADR-013).
There are no latency thresholds from documents; status is reachability-based
only (INV-33; AGENTS §4).
"""

from __future__ import annotations

import os
import platform
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import get_correlation_id
from app.modules.audit.schemas import SecurityEventDraft
from app.modules.audit.service import AuditService
from app.modules.system_health.schemas import (
    ComponentHealth,
    DiagnosticSnapshot,
    HealthReport,
    HealthStatus,
    VersionsInfo,
)
from app.shared.masking import mask_sensitive


def _aggregate(components: list[ComponentHealth]) -> HealthStatus:
    """DOWN > DEGRADED > OK; NOT_CONFIGURED alone does not make health OK."""

    if any(c.status == HealthStatus.DOWN for c in components):
        return HealthStatus.DOWN
    if any(c.status == HealthStatus.DEGRADED for c in components):
        return HealthStatus.DEGRADED
    if any(c.status == HealthStatus.OK for c in components):
        return HealthStatus.OK
    return HealthStatus.NOT_CONFIGURED


def _safe_rollback(db: Session) -> None:
    try:
        db.rollback()
    except Exception:
        pass


def _evaluate_database(db: Session) -> ComponentHealth:
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        # F#1: rollback so a failed health probe does not poison the session.
        _safe_rollback(db)
        return ComponentHealth(
            name="database", status=HealthStatus.DOWN, detail="Koneksi database gagal."
        )
    return ComponentHealth(
        name="database", status=HealthStatus.OK, detail="Koneksi database tersedia."
    )


def _evaluate_storage(root: str) -> ComponentHealth:
    if not (root or "").strip():
        return ComponentHealth(
            name="storage",
            status=HealthStatus.NOT_CONFIGURED,
            detail="Root storage dokumen belum dikonfigurasi (TODO-DECISION(Q10)).",
        )
    path = Path(root)
    if path.is_file():
        return ComponentHealth(
            name="storage", status=HealthStatus.DOWN, detail="Root storage bukan direktori."
        )
    if not path.exists():
        return ComponentHealth(
            name="storage",
            status=HealthStatus.DEGRADED,
            detail="Direktori storage belum tersedia.",
        )
    if not os.access(path, os.W_OK):
        return ComponentHealth(
            name="storage",
            status=HealthStatus.DEGRADED,
            detail="Direktori storage tidak dapat ditulis.",
        )
    return ComponentHealth(
        name="storage",
        status=HealthStatus.OK,
        detail="Direktori storage tersedia dan dapat ditulis.",
    )


def _alembic_head(db: Session) -> str | None:
    try:
        row = db.execute(text("SELECT version_num FROM alembic_version LIMIT 1")).first()
        return str(row[0]) if row is not None else None
    except Exception:
        _safe_rollback(db)
        return None


def _not_configured_components() -> list[ComponentHealth]:
    return [
        ComponentHealth(
            name="queue",
            status=HealthStatus.NOT_CONFIGURED,
            detail="Menunggu keputusan runtime job queue (TODO-DECISION(OD-23)).",
        ),
        ComponentHealth(
            name="ai_runtime",
            status=HealthStatus.NOT_CONFIGURED,
            detail="Menunggu benchmark & keputusan model lokal (TODO-DECISION(OD-07)).",
        ),
        ComponentHealth(
            name="cloud_connection",
            status=HealthStatus.NOT_CONFIGURED,
            detail="Menunggu keputusan scope offline/cloud (TODO-DECISION(OD-18)).",
        ),
        ComponentHealth(
            name="license",
            status=HealthStatus.NOT_CONFIGURED,
            detail="Menunggu FR-103 entitas lisensi (TODO-DECISION(OD-09)).",
        ),
    ]


def _evaluate_backup(db: Session) -> ComponentHealth:
    """FR-101 AC-1 backup component: factual last BackupRun status.

    No RPO age threshold is applied (OD-08 open).
    """

    try:
        from app.modules.backup.service import get_backup_health

        status_value, detail = get_backup_health(db)
        return ComponentHealth(
            name="backup", status=HealthStatus(status_value), detail=detail
        )
    except Exception:
        _safe_rollback(db)
        return ComponentHealth(
            name="backup",
            status=HealthStatus.NOT_CONFIGURED,
            detail="Status backup tidak dapat dibaca (TODO-DECISION(OD-08)).",
        )


def evaluate_health(db: Session) -> HealthReport:
    settings = get_settings()
    try:
        database_component = _evaluate_database(db)
    except Exception:
        # F#1: evaluator failure must yield DOWN, not a 500 response.
        _safe_rollback(db)
        database_component = ComponentHealth(
            name="database", status=HealthStatus.DOWN, detail="Evaluasi database gagal."
        )
    not_configured = _not_configured_components()
    components = [
        database_component,
        _evaluate_storage(settings.document_storage_root),
        not_configured[0],  # queue
        not_configured[1],  # ai_runtime
        not_configured[2],  # cloud_connection
        _evaluate_backup(db),
        not_configured[3],  # license
        ComponentHealth(
            name="version",
            status=HealthStatus.OK,
            detail=f"app {settings.app_version}",
        ),
    ]
    # FR-101 AC-4: critical alert = security event (delivery/notification is
    # deferred to FR-082 notification center in R1).
    # F#1: alert persistence is best-effort - DB write failure must not turn a
    # DOWN health report into a 500 response.
    for component in components:
        if component.status == HealthStatus.DOWN:
            try:
                AuditService(db).write_security(
                    SecurityEventDraft(
                        event_type="HEALTH_CRITICAL",
                        details={"component": component.name, "detail": component.detail},
                        request_id=get_correlation_id(),
                    )
                )
                db.commit()
            except Exception:
                _safe_rollback(db)
    return HealthReport(
        overall_status=_aggregate(components),
        generated_at=datetime.now(UTC),
        components=components,
        versions=VersionsInfo(
            app=settings.app_version,
            python=platform.python_version(),
            alembic_head=_alembic_head(db),
        ),
    )


_URL_QUERY_SENSITIVE = (
    "password",
    "passwd",
    "pwd",
    "secret",
    "token",
    "key",
    "credential",
)


def _mask_query(query: str) -> str:
    if not query:
        return query
    pairs = parse_qsl(query, keep_blank_values=True)
    masked: list[tuple[str, str]] = []
    for key, value in pairs:
        lowered = key.lower()
        if any(part in lowered for part in _URL_QUERY_SENSITIVE):
            masked.append((key, "***"))
        else:
            masked.append((key, value))
    return urlencode(masked)


def _mask_database_url(url: str) -> str:
    try:
        parts = urlsplit(url)
    except ValueError:
        return "***"
    netloc = parts.netloc
    masked_userinfo = False
    if "@" in netloc:
        host = parts.hostname or ""
        port = f":{parts.port}" if parts.port else ""
        user = parts.username or ""
        if user:
            netloc = f"{user}:***@{host}{port}"
        else:
            netloc = f"***@{host}{port}"
        masked_userinfo = True
    new_query = _mask_query(parts.query)
    if not masked_userinfo and new_query == parts.query:
        return url
    if not netloc:
        base = url.split("?", 1)[0]
        return f"{base}?{new_query}" if new_query else base
    return urlunsplit(
        (parts.scheme, netloc, parts.path, new_query, parts.fragment)
    )


def _redacted_config() -> dict[str, Any]:
    settings = get_settings()
    snapshot: dict[str, Any] = {
        "environment": settings.environment,
        "database_url": _mask_database_url(settings.database_url),
        "document_storage_root": settings.document_storage_root,
        "max_upload_bytes": settings.max_upload_bytes,
        "allowed_upload_mimes": settings.allowed_upload_mimes,
        "malware_scan_enabled": settings.malware_scan_enabled,
        "cookie_secure": settings.cookie_secure,
        "csrf_enabled": settings.csrf_enabled,
    }
    # Defense in depth: mask any key matching the shared sensitive denylist.
    return dict(mask_sensitive(snapshot))


def build_diagnostics(db: Session) -> DiagnosticSnapshot:
    report = evaluate_health(db)
    return DiagnosticSnapshot(
        overall_status=report.overall_status,
        generated_at=report.generated_at,
        components=report.components,
        versions=report.versions,
        environment=get_settings().environment,
        config=_redacted_config(),
    )
