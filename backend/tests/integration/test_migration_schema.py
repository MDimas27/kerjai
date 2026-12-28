"""H-1 regression: run real Alembic migrations then exercise endpoints (schema drift).

Uses a temp SQLite DB locally, or KERJAI_TEST_DATABASE_URL (PostgreSQL in CI)
when provided.
"""

import os
import shutil
import tempfile
import uuid
from pathlib import Path

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import get_settings
from app.core.database import get_db, get_engine, get_session_factory
from app.core.tenant_context import TenantScope
from app.main import create_app
from app.modules.identity.deps import get_current_scope

BACKEND_DIR = Path(__file__).resolve().parents[2]


def _run_migrations(url: str) -> None:
    os.environ["KERJAI_DATABASE_URL"] = url
    get_settings.cache_clear()
    get_engine.cache_clear()
    get_session_factory.cache_clear()
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_DIR / "migrations"))
    command.upgrade(config, "head")


def test_migrated_schema_supports_uom_conversion_and_item() -> None:
    test_url = os.environ.get("KERJAI_TEST_DATABASE_URL")
    if test_url:
        url = test_url
    else:
        db_path = BACKEND_DIR / f"migration_test_{uuid.uuid4().hex}.db"
        url = f"sqlite:///{db_path.as_posix()}"
    _run_migrations(url)
    docs_root = tempfile.mkdtemp(prefix="kerjai_docs_")
    os.environ["KERJAI_DOCUMENT_STORAGE_ROOT"] = docs_root
    get_settings.cache_clear()
    engine = create_engine(url, future=True)
    from sqlalchemy import inspect

    tables = set(inspect(engine).get_table_names())
    assert {"document", "document_version", "document_link"} <= tables
    assert "backup_run" in tables
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    db = factory()
    try:
        from app.modules.workspace.models import Company, Workspace

        ws = Workspace(name="WS Migrasi")
        db.add(ws)
        db.flush()
        co = Company(
            workspace_id=ws.id,
            legal_name="PT Migrasi",
            display_name="Migrasi",
            base_currency="IDR",
            timezone="Asia/Jakarta",
        )
        db.add(co)
        db.commit()
        scope = TenantScope(
            workspace_id=ws.id,
            company_id=co.id,
            branch_id=None,
            user_id=uuid.uuid4(),
            permissions=frozenset(
                {
                    "master_data.view",
                    "master_data.create",
                    "master_data.update",
                    "master_data.admin",
                    "document.view",
                    "document.create",
                    "document.export",
                }
            ),
        )
        app = create_app()

        def _override_db():
            yield db

        app.dependency_overrides[get_db] = _override_db
        app.dependency_overrides[get_current_scope] = lambda: scope
        client = TestClient(app)

        pcs = client.post("/api/v1/master/uoms", json={"code": "PCS", "name": "Pieces"})
        assert pcs.status_code == 201, pcs.text
        box = client.post("/api/v1/master/uoms", json={"code": "BOX", "name": "Box"})
        assert box.status_code == 201, box.text
        conv = client.post(
            "/api/v1/master/uom-conversions",
            json={
                "from_uom_id": pcs.json()["id"],
                "to_uom_id": box.json()["id"],
                "factor": "12",
            },
        )
        assert conv.status_code == 201, conv.text
        item = client.post(
            "/api/v1/master/items",
            json={"code": "I1", "name": "Item", "base_uom_id": pcs.json()["id"]},
        )
        assert item.status_code == 201, item.text
        uploaded = client.post(
            "/api/v1/documents",
            files={"file": ("doc.txt", b"migrated schema doc", "text/plain")},
            data={"name": "Dokumen Migrasi"},
            headers={"Idempotency-Key": "mig-1"},
        )
        assert uploaded.status_code == 201, uploaded.text
        downloaded = client.get(f"/api/v1/documents/{uploaded.json()['id']}/download")
        assert downloaded.status_code == 200
        assert downloaded.content == b"migrated schema doc"
    finally:
        db.close()
        engine.dispose()
        if not test_url:
            Path(url.replace("sqlite:///", "")).unlink(missing_ok=True)
            os.environ.pop("KERJAI_DATABASE_URL", None)
        os.environ.pop("KERJAI_DOCUMENT_STORAGE_ROOT", None)
        shutil.rmtree(docs_root, ignore_errors=True)
        get_settings.cache_clear()
        get_engine.cache_clear()
        get_session_factory.cache_clear()
