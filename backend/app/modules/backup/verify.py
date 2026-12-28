"""Backup verification (FR-102 AC-6; US-072).

A backup is not considered successful until verification passes. Manifest
types are validated defensively; any malformed archive yields a safe FAIL.
"""

from __future__ import annotations

import hashlib
import json
import tarfile
from pathlib import Path, PurePosixPath
from typing import IO

from app.modules.backup.archive import BackupError, sha256_file


def _is_safe_member_name(name: str) -> bool:
    pure = PurePosixPath(name)
    return not pure.is_absolute() and ".." not in pure.parts and "\\" not in name


def _sha256_stream(handle: IO[bytes]) -> str:
    digest = hashlib.sha256()
    while chunk := handle.read(1024 * 1024):
        digest.update(chunk)
    return digest.hexdigest()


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
            if not isinstance(manifest, dict):
                return False, "Manifest backup tidak valid."
            db_info = manifest.get("database")
            if not isinstance(db_info, dict):
                return False, "Informasi database pada manifest tidak valid."
            db_entry = db_info.get("file")
            if (
                not isinstance(db_entry, str)
                or not db_entry
                or not _is_safe_member_name(db_entry)
            ):
                return False, "Dump database tidak ditemukan di arsip."
            db_member_name = f"database/{db_entry}"
            if db_member_name not in names:
                return False, "Dump database tidak ditemukan di arsip."
            expected_db_checksum = db_info.get("checksum_sha256")
            if not isinstance(expected_db_checksum, str) or not expected_db_checksum:
                return False, "Checksum dump database tidak tersedia di manifest."
            db_member = tar.extractfile(db_member_name)
            if db_member is None:
                return False, "Dump database tidak dapat dibaca."
            if _sha256_stream(db_member) != expected_db_checksum:
                return False, "Checksum dump database tidak cocok."
            documents = manifest.get("documents")
            if not isinstance(documents, list):
                return False, "Daftar dokumen pada manifest tidak valid."
            for doc in documents:
                if not isinstance(doc, dict):
                    return False, "Entri dokumen pada manifest tidak valid."
                path = doc.get("path")
                expected = doc.get("checksum_sha256")
                if (
                    not isinstance(path, str)
                    or not isinstance(expected, str)
                    or not _is_safe_member_name(path)
                ):
                    return False, "Entri dokumen pada manifest tidak valid."
                if path not in names:
                    return False, f"File dokumen tidak ditemukan di arsip: {path}"
                member = tar.extractfile(path)
                if member is None:
                    return False, f"File dokumen tidak dapat dibaca: {path}"
                if _sha256_stream(member) != expected:
                    return False, f"Checksum dokumen tidak cocok: {path}"
    except Exception:
        return False, "Arsip backup rusak atau tidak dapat dibaca."
    return True, "Verifikasi arsip lulus (checksum, manifest, dump database, dan dokumen utuh)."


def verify_and_raise(archive_path: Path, expected_checksum: str | None) -> None:
    ok, detail = verify_archive(archive_path, expected_checksum)
    if not ok:
        raise BackupError(detail)
