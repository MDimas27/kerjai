"""Isolated restore drill (FR-102 AC-3/AC-4; US-072; TS-13).

Extracts an archive into a temporary directory, validates document checksums
AND performs real database validation (SQLite integrity_check / pg_restore
--list for PostgreSQL), then removes the temporary directory. Never touches
live database/document storage.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import sqlite3
import subprocess
import tarfile
import tempfile
from pathlib import Path, PurePosixPath
from typing import Any

from app.modules.backup.archive import BackupError


def _is_safe_relative(name: str) -> bool:
    pure = PurePosixPath(name)
    return not pure.is_absolute() and ".." not in pure.parts and "\\" not in name


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def _validate_database(tmp: Path, db_info: dict[str, Any], db_path: Path) -> str:
    engine = str(db_info.get("engine", "sqlite")).lower()
    if engine == "sqlite":
        try:
            conn = sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True)
            try:
                row = conn.execute("PRAGMA integrity_check").fetchone()
            finally:
                conn.close()
        except sqlite3.DatabaseError:
            raise BackupError("Validasi database hasil restore drill gagal.") from None
        if not row or str(row[0]).lower() != "ok":
            raise BackupError("Integritas database hasil restore drill gagal.")
        return "sqlite_integrity_ok"
    if engine == "postgresql":
        if shutil.which("pg_restore") is None:
            raise BackupError("pg_restore tidak tersedia untuk validasi dump PostgreSQL.")
        try:
            completed = subprocess.run(
                ["pg_restore", "--list", str(db_path)],
                capture_output=True,
                timeout=60,
                check=False,
            )
        except Exception:
            raise BackupError("Validasi dump PostgreSQL gagal dijalankan.") from None
        if completed.returncode != 0:
            raise BackupError("Validasi dump PostgreSQL gagal.")
        return "pg_restore_list_ok"
    raise BackupError("Engine database arsip tidak dikenal.")


def restore_archive_isolated(archive_path: Path) -> dict[str, object]:
    if not archive_path.is_file():
        raise BackupError("Arsip restore drill tidak ditemukan.")
    tmp = Path(tempfile.mkdtemp(prefix="kerjai-restore-"))
    try:
        with tarfile.open(archive_path, "r:gz") as tar:
            for member in tar.getmembers():
                name = member.name.replace("\\", "/")
                parts = Path(name).parts
                if name.startswith("/") or ".." in parts:
                    raise BackupError("Arsip restore memuat path tidak aman.")
                if not (member.isfile() or member.isdir()):
                    raise BackupError("Arsip restore memuat entri tidak aman.")
            tar.extractall(tmp, filter="data")
        manifest_path = tmp / "manifest.json"
        if not manifest_path.is_file():
            raise BackupError("Manifest restore drill tidak ditemukan.")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if not isinstance(manifest, dict):
            raise BackupError("Manifest restore drill tidak valid.")
        db_info = manifest.get("database")
        if not isinstance(db_info, dict):
            raise BackupError("Informasi database manifest tidak valid.")
        db_name = db_info.get("file")
        if not isinstance(db_name, str) or not db_name or not _is_safe_relative(db_name):
            raise BackupError("Database hasil restore drill tidak ditemukan.")
        db_path = tmp / "database" / db_name
        if not db_path.is_file():
            raise BackupError("Database hasil restore drill tidak ditemukan.")
        expected_db_checksum = db_info.get("checksum_sha256")
        if not isinstance(expected_db_checksum, str) or not expected_db_checksum:
            raise BackupError("Checksum dump database tidak tersedia di manifest.")
        if _sha256(db_path) != expected_db_checksum:
            raise BackupError("Checksum dump database hasil restore drill tidak cocok.")
        documents = manifest.get("documents")
        if not isinstance(documents, list):
            raise BackupError("Daftar dokumen manifest tidak valid.")
        documents_restored = 0
        for doc in documents:
            if not isinstance(doc, dict):
                raise BackupError("Entri dokumen manifest tidak valid.")
            doc_rel = doc.get("path")
            if not isinstance(doc_rel, str) or not _is_safe_relative(doc_rel):
                raise BackupError("Entri dokumen manifest tidak valid.")
            doc_path = tmp / doc_rel
            if not doc_path.is_file():
                raise BackupError("Dokumen hasil restore drill tidak ditemukan.")
            expected_doc_checksum = doc.get("checksum_sha256")
            if not isinstance(expected_doc_checksum, str):
                raise BackupError("Entri dokumen manifest tidak valid.")
            if _sha256(doc_path) != expected_doc_checksum:
                raise BackupError("Integritas dokumen hasil restore drill gagal.")
            documents_restored += 1
        # F-01: actually validate the restored database dump.
        validation = _validate_database(tmp, db_info, db_path)
        return {
            "database_restored": True,
            "database_validation": validation,
            "documents_restored": documents_restored,
            "integrity": "passed",
            "isolated_environment": True,
        }
    except BackupError:
        raise
    except Exception:
        raise BackupError("Restore drill gagal dijalankan.") from None
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
