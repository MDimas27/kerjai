"""Isolated restore drill (FR-102 AC-3/AC-4; US-072; TS-13).

Extracts an archive into a temporary directory, validates integrity, and
removes it afterwards. Never touches live database/document storage.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import tarfile
import tempfile
from pathlib import Path

from app.modules.backup.archive import BackupError


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def restore_archive_isolated(archive_path: Path) -> dict[str, object]:
    if not archive_path.is_file():
        raise BackupError("Arsip restore drill tidak ditemukan.")
    tmp = Path(tempfile.mkdtemp(prefix="kerjai-restore-"))
    try:
        with tarfile.open(archive_path, "r:gz") as tar:
            members = tar.getmembers()
            for member in members:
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
        db_name = manifest.get("database", {}).get("file")
        if not db_name or not (tmp / "database" / str(db_name)).is_file():
            raise BackupError("Database hasil restore drill tidak ditemukan.")
        documents_restored = 0
        for doc in manifest.get("documents", []):
            doc_path = tmp / str(doc.get("path", ""))
            if not doc_path.is_file():
                raise BackupError("Dokumen hasil restore drill tidak ditemukan.")
            if _sha256(doc_path) != doc.get("checksum_sha256"):
                raise BackupError("Integritas dokumen hasil restore drill gagal.")
            documents_restored += 1
        return {
            "database_restored": True,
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
