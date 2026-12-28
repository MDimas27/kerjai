"""S-2 tests: LocalDiskStorage adapter (ARD §9.1; INV-29)."""

import hashlib
import io
from pathlib import Path

import pytest

from app.modules.documents.storage import LocalDiskStorage


def test_save_and_open_roundtrip_with_checksum(tmp_path: Path) -> None:
    storage = LocalDiskStorage(tmp_path)
    content = b"hello document storage"
    stored = storage.save(io.BytesIO(content), mime="text/plain")
    assert stored.size_bytes == len(content)
    assert stored.checksum_sha256 == hashlib.sha256(content).hexdigest()
    assert "/" not in stored.key and "\\" not in stored.key
    with storage.open(stored.key) as handle:
        assert handle.read() == content
    assert (tmp_path / stored.key).exists()


def test_open_rejects_path_traversal_and_missing_key(tmp_path: Path) -> None:
    storage = LocalDiskStorage(tmp_path)
    for bad in ("../secret", "a/b", "a\\b", "", "..", "x/../../y"):
        with pytest.raises(ValueError):
            storage.open(bad)
    with pytest.raises(FileNotFoundError):
        storage.open("does-not-exist")


def test_keys_are_server_generated_unique(tmp_path: Path) -> None:
    storage = LocalDiskStorage(tmp_path)
    a = storage.save(io.BytesIO(b"a"), mime="text/plain")
    b = storage.save(io.BytesIO(b"a"), mime="text/plain")
    assert a.key != b.key
    assert a.checksum_sha256 == b.checksum_sha256
