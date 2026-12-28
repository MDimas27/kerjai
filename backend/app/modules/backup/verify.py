"""Backup verification (FR-102 AC-6; US-072).

A backup is not considered successful until verification passes.
"""

from __future__ import annotations

import hashlib
import json
import tarfile
from pathlib import Path

from app.modules.backup.archive import BackupError, sha256_file


def verify_archive(archive_path: Path, expected_checksum: str | None) -> tuple[bool, str]:
    if not archive_path.is_file():
        return False, "Arsip backup tidak ditemukan."
    actual = sha256_file(archive_path)
    if expected_checksum and actual != expected_checksum:
        return False, "Checksum arsip tidak cocok."
    try:
        with tarfile.open(archive_path, "r:gz") as tar:
            names = set(tar.getnames())
            if "manifest.json" not in names:
                return False, "Manifest backup tidak ditemukan."
            manifest_handle = tar.extractfile("manifest.json")
            if manifest_handle is None:
                return False, "Manifest backup tidak dapat dibaca."
            manifest = json.loads(manifest_handle.read().decode("utf-8"))
            db_entry = manifest.get("database", {}).get("file")
            if not db_entry or f"database/{db_entry}" not in names:
                return False, "Dump database tidak ditemukan di arsip."
            for doc in manifest.get("documents", []):
                path = str(doc.get("path", ""))
                if path not in names:
                    return False, f"File dokumen tidak ditemukan di arsip: {path}"
                member = tar.extractfile(path)
                if member is None:
                    return False, f"File dokumen tidak dapat dibaca: {path}"
                content = member.read()
                if hashlib.sha256(content).hexdigest() != doc.get("checksum_sha256"):
                    return False, f"Checksum dokumen tidak cocok: {path}"
    except (tarfile.TarError, OSError, ValueError, json.JSONDecodeError):
        return False, "Arsip backup rusak atau tidak dapat dibaca."
    return True, "Verifikasi arsip lulus (checksum, manifest, dan dokumen utuh)."


def verify_and_raise(archive_path: Path, expected_checksum: str | None) -> None:
    ok, detail = verify_archive(archive_path, expected_checksum)
    if not ok:
        raise BackupError(detail)
