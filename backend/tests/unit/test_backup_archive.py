"""S-2 unit tests: backup archive builder (FR-102; INV-28)."""

import hashlib
import json
import tarfile
from pathlib import Path

import pytest

from app.modules.backup import archive


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def test_build_archive_contains_manifest_database_and_documents(tmp_path: Path) -> None:
    db_file = tmp_path / "app.sqlite"
    db_file.write_bytes(b"sqlite-bytes")
    docs = tmp_path / "docs"
    (docs / "sub").mkdir(parents=True)
    doc_bytes = b"document content"
    (docs / "sub" / "a.txt").write_bytes(doc_bytes)
    backup_root = tmp_path / "backups"

    result = archive.build_archive(
        database_url=f"sqlite:///{db_file.as_posix()}",
        docs_root=str(docs),
        backup_root=str(backup_root),
        app_version="0.1.0",
        alembic_head="0009_backup_run",
    )
    assert result.path.exists()
    assert result.path.parent == backup_root
    assert result.checksum_sha256 == archive.sha256_file(result.path)
    assert result.size_bytes == result.path.stat().st_size
    # temp directory cleaned up
    assert not list(backup_root.glob(".tmp-*"))

    with tarfile.open(result.path, "r:gz") as tar:
        names = set(tar.getnames())
        assert "manifest.json" in names
        assert "database/database.sqlite" in names
        assert "documents/sub/a.txt" in names
        manifest = json.loads(tar.extractfile("manifest.json").read().decode("utf-8"))
    assert manifest["config_registry"] == "not_present"
    assert manifest["app_version"] == "0.1.0"
    assert manifest["alembic_head"] == "0009_backup_run"
    assert len(manifest["documents"]) == 1
    entry = manifest["documents"][0]
    assert entry["path"] == "documents/sub/a.txt"
    assert entry["checksum_sha256"] == _sha(doc_bytes)
    assert "secret" not in json.dumps(manifest).lower()


def test_missing_sqlite_file_raises_safe_error(tmp_path: Path) -> None:
    with pytest.raises(archive.BackupError) as exc:
        archive.build_archive(
            database_url=f"sqlite:///{(tmp_path / 'missing.db').as_posix()}",
            docs_root=str(tmp_path / "docs"),
            backup_root=str(tmp_path / "backups"),
            app_version="0.1.0",
            alembic_head=None,
        )
    assert "SQLite" in exc.value.safe_message


def test_postgres_dump_source_fails_safe_without_pg_dump(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setattr(archive.shutil, "which", lambda name: None)
    source = archive.make_backup_source(
        "postgresql+psycopg://user:supersecret@db:5432/kerjai"
    )
    assert isinstance(source, archive.PostgresDumpBackupSource)
    with pytest.raises(archive.BackupError) as exc:
        source.dump(tmp_path)
    assert "pg_dump" in exc.value.safe_message
    assert "supersecret" not in exc.value.safe_message
