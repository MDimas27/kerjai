"""S-2 unit tests: system health evaluator (FR-101; INV-28; INV-33)."""

import json
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.audit.models import SecurityEvent
from app.modules.system_health import service
from app.modules.system_health.schemas import ComponentHealth, HealthStatus

EXPECTED_COMPONENTS = [
    "database",
    "storage",
    "queue",
    "ai_runtime",
    "cloud_connection",
    "backup",
    "license",
    "version",
]


def test_evaluate_health_reports_factual_and_not_configured(
    db_session: Session, override_settings, tmp_path: Path
) -> None:
    override_settings(KERJAI_DOCUMENT_STORAGE_ROOT=str(tmp_path))
    report = service.evaluate_health(db_session)
    names = [c.name for c in report.components]
    assert names == EXPECTED_COMPONENTS
    by_name = {c.name: c.status for c in report.components}
    assert by_name["database"] == HealthStatus.OK
    assert by_name["storage"] == HealthStatus.OK
    assert by_name["version"] == HealthStatus.OK
    assert by_name["queue"] == HealthStatus.NOT_CONFIGURED
    assert by_name["ai_runtime"] == HealthStatus.NOT_CONFIGURED
    assert by_name["cloud_connection"] == HealthStatus.NOT_CONFIGURED
    assert by_name["backup"] == HealthStatus.NOT_CONFIGURED
    assert by_name["license"] == HealthStatus.NOT_CONFIGURED
    assert report.overall_status == HealthStatus.OK
    assert report.versions.app
    assert report.versions.python


def test_storage_status_variants(tmp_path: Path) -> None:
    ok_dir = tmp_path / "docs"
    ok_dir.mkdir()
    assert service._evaluate_storage(str(ok_dir)).status == HealthStatus.OK

    missing = tmp_path / "missing"
    assert service._evaluate_storage(str(missing)).status == HealthStatus.DEGRADED

    file_path = tmp_path / "not-a-dir"
    file_path.write_text("x")
    assert service._evaluate_storage(str(file_path)).status == HealthStatus.DOWN

    assert service._evaluate_storage("   ").status == HealthStatus.NOT_CONFIGURED


def test_database_down_component() -> None:
    class BrokenDb:
        def execute(self, *args: object, **kwargs: object) -> object:
            raise RuntimeError("db down")

    component = service._evaluate_database(BrokenDb())  # type: ignore[arg-type]
    assert component.status == HealthStatus.DOWN


def test_aggregate_priority() -> None:
    down = ComponentHealth(name="a", status=HealthStatus.DOWN)
    degraded = ComponentHealth(name="b", status=HealthStatus.DEGRADED)
    ok = ComponentHealth(name="c", status=HealthStatus.OK)
    nc = ComponentHealth(name="d", status=HealthStatus.NOT_CONFIGURED)
    assert service._aggregate([nc]) == HealthStatus.NOT_CONFIGURED
    assert service._aggregate([nc, ok]) == HealthStatus.OK
    assert service._aggregate([ok, degraded]) == HealthStatus.DEGRADED
    assert service._aggregate([ok, degraded, down]) == HealthStatus.DOWN


def test_down_component_writes_health_critical_security_event(
    db_session: Session, override_settings, tmp_path: Path, monkeypatch
) -> None:
    override_settings(KERJAI_DOCUMENT_STORAGE_ROOT=str(tmp_path))

    def fake_db(db: Session) -> ComponentHealth:
        return ComponentHealth(name="database", status=HealthStatus.DOWN, detail="x")

    monkeypatch.setattr(service, "_evaluate_database", fake_db)
    report = service.evaluate_health(db_session)
    assert report.overall_status == HealthStatus.DOWN
    events = db_session.execute(select(SecurityEvent)).scalars().all()
    assert any(
        e.event_type == "HEALTH_CRITICAL" and (e.details or {}).get("component") == "database"
        for e in events
    )


def test_diagnostics_redacts_secrets(
    db_session: Session, override_settings, tmp_path: Path
) -> None:
    override_settings(
        KERJAI_DOCUMENT_STORAGE_ROOT=str(tmp_path),
        KERJAI_BOOTSTRAP_TOKEN="supersecret-token",
        KERJAI_BOOTSTRAP_ADMIN_PASSWORD="supersecret-pass",
        KERJAI_DATABASE_URL="postgresql+psycopg://user:supersecret-db@localhost/db",
    )
    snapshot = service.build_diagnostics(db_session)
    dumped = json.dumps(snapshot.model_dump(mode="json"))
    assert "supersecret" not in dumped
    assert "***" in snapshot.config["database_url"]
    assert snapshot.environment == "development"


def test_mask_database_url() -> None:
    masked = service._mask_database_url(
        "postgresql+psycopg://kerjai:topsecret@db:5432/kerjai"
    )
    assert "topsecret" not in masked
    assert "kerjai:***@db:5432/kerjai" in masked
    assert service._mask_database_url("sqlite:///./dev.db") == "sqlite:///./dev.db"
    query_masked = service._mask_database_url(
        "postgresql://dbhost/kerjai?user=kerjai&password=querysecret&sslmode=require"
    )
    assert "querysecret" not in query_masked
    assert "sslmode=require" in query_masked


def test_evaluate_health_survives_broken_db_session(
    override_settings, tmp_path: Path
) -> None:
    override_settings(KERJAI_DOCUMENT_STORAGE_ROOT=str(tmp_path))

    class BrokenSession:
        def __init__(self) -> None:
            self.rollbacks = 0

        def execute(self, *args: object, **kwargs: object) -> object:
            raise RuntimeError("db down")

        def add(self, obj: object) -> None:
            self._last = obj

        def flush(self) -> None:
            raise RuntimeError("db down")

        def commit(self) -> None:
            raise RuntimeError("db down")

        def rollback(self) -> None:
            self.rollbacks += 1

    broken = BrokenSession()
    report = service.evaluate_health(broken)  # type: ignore[arg-type]
    assert report.overall_status == HealthStatus.DOWN
    by_name = {c.name: c.status for c in report.components}
    assert by_name["database"] == HealthStatus.DOWN
    assert broken.rollbacks >= 2

def test_backup_component_reflects_factual_backup_runs(
    db_session: Session, override_settings, tmp_path: Path
) -> None:
    from datetime import timedelta

    from app.core.models_base import utcnow
    from app.modules.backup.models import BackupRun

    override_settings(KERJAI_DOCUMENT_STORAGE_ROOT=str(tmp_path))
    report = service.evaluate_health(db_session)
    by_name = {c.name: c.status for c in report.components}
    assert by_name["backup"] == HealthStatus.NOT_CONFIGURED

    db_session.add(
        BackupRun(
            kind="BACKUP",
            status="FAILED",
            started_at=utcnow(),
            encryption_status="NONE",
            verification_status="FAILED",
        )
    )
    db_session.commit()
    report_failed = service.evaluate_health(db_session)
    by_name = {c.name: c.status for c in report_failed.components}
    assert by_name["backup"] == HealthStatus.DEGRADED

    db_session.add(
        BackupRun(
            kind="BACKUP",
            status="VERIFIED",
            started_at=utcnow() + timedelta(seconds=5),
            encryption_status="ENCRYPTED",
            verification_status="PASSED",
        )
    )
    db_session.commit()
    report_ok = service.evaluate_health(db_session)
    by_name = {c.name: c.status for c in report_ok.components}
    assert by_name["backup"] == HealthStatus.OK
