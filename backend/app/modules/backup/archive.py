"""Backup archive builder (FR-102; US-072; ARD §12.4).

Builds a tar.gz archive containing manifest.json, database dump and documents
directory. Checksums are SHA-256. No secrets are written into manifest/error
messages (INV-28). Restoration/verification lives in verify.py/drill.py.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import tarfile
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Protocol

from sqlalchemy.engine import URL, make_url


class BackupError(Exception):
    """Safe, redacted error for backup operations."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.safe_message = message


@dataclass(frozen=True)
class ArchiveResult:
    path: Path
    checksum_sha256: str
    size_bytes: int


class BackupSource(Protocol):
    def dump(self, out_dir: Path) -> Path: ...


class SqliteFileBackupSource:
    """Dev/test source: copies the SQLite database file."""

    engine = "sqlite"

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path

    def dump(self, out_dir: Path) -> Path:
        if not self.db_path.is_file():
            raise BackupError("File database SQLite tidak ditemukan untuk backup.")
        dest = out_dir / "database.sqlite"
        shutil.copy2(self.db_path, dest)
        return dest


class PostgresDumpBackupSource:
    """PostgreSQL source via pg_dump (OQ2 tooling; fails safe if unavailable)."""

    engine = "postgresql"

    def __init__(self, database_url: str) -> None:
        self.database_url = database_url

    def dump(self, out_dir: Path) -> Path:
        if shutil.which("pg_dump") is None:
            raise BackupError("pg_dump tidak tersedia pada environment ini.")
        dest = out_dir / "database.dump"
        try:
            url = make_url(self.database_url)
        except Exception:
            raise BackupError("URL database tidak valid untuk backup.") from None
        # F-02: never pass credentials in argv; use PGPASSWORD env and a
        # password-less URL (INV-28).
        password = url.password
        # pg_dump (libpq) only understands postgresql:// / postgres://, not the
        # SQLAlchemy dialect suffix (postgresql+psycopg://). Normalize scheme.
        pg_drivername = "postgresql" if url.drivername.startswith("postgres") else url.drivername
        sanitized_url = URL.create(
            drivername=pg_drivername,
            username=url.username,
            password=None,
            host=url.host,
            port=url.port,
            database=url.database,
            query=url.query,
        ).render_as_string(hide_password=False)
        env = os.environ.copy()
        if password:
            env["PGPASSWORD"] = password
        try:
            completed = subprocess.run(
                [
                    "pg_dump",
                    "--no-password",
                    "--format=custom",
                    "--file",
                    str(dest),
                    sanitized_url,
                ],
                capture_output=True,
                timeout=120,
                check=False,
                env=env,
            )
        except Exception:
            raise BackupError("pg_dump gagal dijalankan.") from None
        if completed.returncode != 0 or not dest.is_file():
            raise BackupError("pg_dump gagal membuat dump database.")
        return dest


def make_backup_source(database_url: str) -> BackupSource:
    try:
        url = make_url(database_url)
    except Exception:
        raise BackupError("URL database tidak valid untuk backup.") from None
    if url.drivername.startswith("sqlite"):
        db_file = url.database or ""
        return SqliteFileBackupSource(Path(db_file))
    return PostgresDumpBackupSource(database_url)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def build_archive(
    *,
    database_url: str,
    docs_root: str,
    backup_root: str,
    app_version: str,
    alembic_head: str | None,
) -> ArchiveResult:
    root = Path(backup_root)
    root.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(root, 0o700)  # F-03: restrict access to backup root where supported.
    except OSError:
        pass
    tmp = root / f".tmp-{uuid.uuid4().hex}"
    tmp.mkdir(parents=True, exist_ok=True)
    try:
        source = make_backup_source(database_url)
        db_file = source.dump(tmp)
        manifest: dict[str, object] = {
            "format_version": 1,
            "created_at": datetime.now(UTC).isoformat(),
            "app_version": app_version,
            "alembic_head": alembic_head,
            "database": {
                "file": db_file.name,
                "engine": getattr(source, "engine", "sqlite"),
                "size_bytes": db_file.stat().st_size,
                "checksum_sha256": sha256_file(db_file),
            },
            "documents": [],
            # FR-102 AC-5 / FR-070: config registry not implemented yet (seam).
            "config_registry": "not_present",
        }
        documents: list[dict[str, object]] = []
        docs_path = Path(docs_root) if (docs_root or "").strip() else None
        docs_tmp: Path | None = None
        if docs_path is not None and docs_path.is_dir():
            docs_tmp = tmp / "documents"
            docs_tmp.mkdir(parents=True, exist_ok=True)
            for item in sorted(docs_path.rglob("*")):
                if not item.is_file():
                    continue
                rel = item.relative_to(docs_path)
                target = docs_tmp / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(item, target)
                documents.append(
                    {
                        "path": f"documents/{rel.as_posix()}",
                        "size_bytes": item.stat().st_size,
                        "checksum_sha256": sha256_file(item),
                    }
                )
        manifest["documents"] = documents
        manifest_path = tmp / "manifest.json"
        manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

        stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
        archive_path = root / f"backup-{stamp}-{uuid.uuid4().hex[:8]}.tar.gz"
        with tarfile.open(archive_path, "w:gz") as tar:
            tar.add(manifest_path, arcname="manifest.json")
            tar.add(db_file, arcname=f"database/{db_file.name}")
            if docs_tmp is not None:
                tar.add(docs_tmp, arcname="documents")
        try:
            os.chmod(archive_path, 0o600)
        except OSError:
            pass
        return ArchiveResult(
            path=archive_path,
            checksum_sha256=sha256_file(archive_path),
            size_bytes=archive_path.stat().st_size,
        )
    except BackupError:
        raise
    except Exception:
        raise BackupError("Pembuatan arsip backup gagal.") from None
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
