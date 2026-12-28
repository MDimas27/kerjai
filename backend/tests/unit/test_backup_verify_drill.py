"""S-3 unit tests: backup verification + isolated restore drill (FR-102; TS-13)."""

import io
import sqlite3
import tarfile
from pathlib import Path

import pytest

from app.modules.backup import archive, drill, verify


def _make_sqlite_db(path: Path) -> None:
    conn = sqlite3.connect(path)
    try:
        conn.execute("CREATE TABLE demo (id INTEGER PRIMARY KEY, name TEXT)")
        conn.execute("INSERT INTO demo (name) VALUES ('x')")
        conn.commit()
    finally:
        conn.close()


def _make_archive(tmp_path: Path) -> archive.ArchiveResult:
    db_file = tmp_path / "app.sqlite"
    _make_sqlite_db(db_file)
    docs = tmp_path / "docs"
    docs.mkdir(exist_ok=True)
    (docs / "doc-a.txt").write_bytes(b"document-a")
    return archive.build_archive(
        database_url=f"sqlite:///{db_file.as_posix()}",
        docs_root=str(docs),
        backup_root=str(tmp_path / "backups"),
        app_version="0.1.0",
        alembic_head="0009_backup_run",
    )


def test_verify_archive_pass_and_fail_cases(tmp_path: Path) -> None:
    result = _make_archive(tmp_path)
    ok, detail = verify.verify_archive(result.path, result.checksum_sha256)
    assert ok is True and "lulus" in detail

    ok_bad_checksum, detail_bad = verify.verify_archive(result.path, "0" * 64)
    assert ok_bad_checksum is False
    assert "Checksum" in detail_bad

    ok_missing, _ = verify.verify_archive(tmp_path / "missing.tar.gz", None)
    assert ok_missing is False

    corrupt = tmp_path / "corrupt.tar.gz"
    corrupt.write_bytes(b"not a tar archive")
    ok_corrupt, detail_corrupt = verify.verify_archive(corrupt, None)
    assert ok_corrupt is False
    assert "rusak" in detail_corrupt


def test_restore_drill_isolated_checks_integrity_and_does_not_touch_live(
    tmp_path: Path,
) -> None:
    result = _make_archive(tmp_path)
    live_docs = tmp_path / "docs"
    before = (live_docs / "doc-a.txt").read_bytes()

    summary = drill.restore_archive_isolated(result.path)
    assert summary["database_restored"] is True
    assert summary["database_validation"] == "sqlite_integrity_ok"
    assert summary["documents_restored"] == 1
    assert summary["integrity"] == "passed"
    assert summary["isolated_environment"] is True
    assert (live_docs / "doc-a.txt").read_bytes() == before


def test_restore_drill_fails_on_corrupt_sqlite_dump(tmp_path: Path) -> None:
    db_file = tmp_path / "broken.sqlite"
    db_file.write_bytes(b"this is not a sqlite database")
    docs = tmp_path / "docs"
    docs.mkdir()
    result = archive.build_archive(
        database_url=f"sqlite:///{db_file.as_posix()}",
        docs_root=str(docs),
        backup_root=str(tmp_path / "backups"),
        app_version="0.1.0",
        alembic_head="0009_backup_run",
    )
    with pytest.raises(archive.BackupError) as exc:
        drill.restore_archive_isolated(result.path)
    assert "database" in exc.value.safe_message.lower() or "Integritas" in exc.value.safe_message


def test_verify_rejects_malformed_manifest_types(tmp_path: Path) -> None:
    bad = tmp_path / "badtypes.tar.gz"
    payload = b'{"database":"should-be-object","documents":"should-be-list"}'
    with tarfile.open(bad, "w:gz") as tar:
        info = tarfile.TarInfo("manifest.json")
        info.size = len(payload)
        tar.addfile(info, io.BytesIO(payload))
    ok, detail = verify.verify_archive(bad, None)
    assert ok is False
    assert "tidak valid" in detail


def test_verify_detects_database_checksum_mismatch(tmp_path: Path) -> None:
    bad = tmp_path / "badchecksum.tar.gz"
    manifest = (
        b'{"database":{"file":"database.sqlite","checksum_sha256":"' + b"0" * 64 + b'"},'
        b'"documents":[]}'
    )
    db_bytes = b"sqlite-bytes"
    with tarfile.open(bad, "w:gz") as tar:
        minfo = tarfile.TarInfo("manifest.json")
        minfo.size = len(manifest)
        tar.addfile(minfo, io.BytesIO(manifest))
        dinfo = tarfile.TarInfo("database/database.sqlite")
        dinfo.size = len(db_bytes)
        tar.addfile(dinfo, io.BytesIO(db_bytes))
    ok, detail = verify.verify_archive(bad, None)
    assert ok is False
    assert "dump database" in detail


def test_restore_drill_rejects_unsafe_tar_members(tmp_path: Path) -> None:
    bad = tmp_path / "evil.tar.gz"
    with tarfile.open(bad, "w:gz") as tar:
        info = tarfile.TarInfo("../evil.txt")
        data = b"evil"
        info.size = len(data)
        tar.addfile(info, io.BytesIO(data))
    with pytest.raises(archive.BackupError) as exc:
        drill.restore_archive_isolated(bad)
    assert "tidak aman" in exc.value.safe_message
    assert not (tmp_path.parent / "evil.txt").exists()
