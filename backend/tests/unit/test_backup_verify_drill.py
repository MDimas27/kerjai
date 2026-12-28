"""S-3 unit tests: backup verification + isolated restore drill (FR-102; TS-13)."""

import io
import tarfile
from pathlib import Path

import pytest

from app.modules.backup import archive, drill, verify


def _make_archive(tmp_path: Path) -> archive.ArchiveResult:
    db_file = tmp_path / "app.sqlite"
    db_file.write_bytes(b"sqlite-fixture")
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
    assert summary["documents_restored"] == 1
    assert summary["integrity"] == "passed"
    assert summary["isolated_environment"] is True
    assert (live_docs / "doc-a.txt").read_bytes() == before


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
