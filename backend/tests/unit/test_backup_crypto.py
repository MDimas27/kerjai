"""S-6 unit tests: backup encryption AES-256-GCM + key recovery (FR-102; OQ1 Opsi a; ADR-014)."""

import os
import shutil
from pathlib import Path

import pytest

from app.modules.backup import archive, crypto


def _key_file(tmp_path: Path, name: str = "keys/backup.key") -> Path:
    return crypto.write_key_file(tmp_path / name)


def test_write_key_file_format_and_load(tmp_path: Path) -> None:
    key_path = _key_file(tmp_path)
    raw = key_path.read_text(encoding="ascii").strip()
    assert len(raw) == 64
    assert all(ch in "0123456789abcdef" for ch in raw)
    assert crypto.load_key(key_path) == bytes.fromhex(raw)


def test_encrypt_decrypt_roundtrip_streaming_and_unique_nonces(tmp_path: Path) -> None:
    key_path = _key_file(tmp_path)
    src = tmp_path / "archive.tar.gz"
    data = os.urandom(2 * 1024 * 1024 + 123)  # >1 MiB chunk to exercise streaming
    src.write_bytes(data)

    enc1 = crypto.encrypt_file(src, tmp_path / "a.enc", key_path)
    enc2 = crypto.encrypt_file(src, tmp_path / "b.enc", key_path)
    assert enc1.read_bytes() != enc2.read_bytes()  # random nonce per archive
    assert enc1.read_bytes().startswith(crypto.MAGIC)
    expected_len = len(crypto.MAGIC) + crypto.NONCE_BYTES + len(data) + crypto.TAG_BYTES
    assert len(enc1.read_bytes()) == expected_len
    assert data[:100] not in enc1.read_bytes()

    out = crypto.decrypt_file(enc1, tmp_path / "out.tar.gz", key_path)
    assert out.read_bytes() == data


def test_key_recovery_with_separate_key_copy(tmp_path: Path) -> None:
    key_path = _key_file(tmp_path)
    recovery_copy = tmp_path / "offline-key-copy" / "recovery.key"
    recovery_copy.parent.mkdir(parents=True)
    shutil.copy2(key_path, recovery_copy)

    src = tmp_path / "archive.tar.gz"
    src.write_bytes(b"backup-payload")
    enc = crypto.encrypt_file(src, tmp_path / "archive.enc", key_path)
    out = crypto.decrypt_file(enc, tmp_path / "recovered.tar.gz", recovery_copy)
    assert out.read_bytes() == b"backup-payload"


def test_wrong_key_and_tampered_ciphertext_fail_safely(tmp_path: Path) -> None:
    key_path = _key_file(tmp_path, "keys/a.key")
    other_key = _key_file(tmp_path, "keys/b.key")
    src = tmp_path / "archive.tar.gz"
    src.write_bytes(b"secret-backup-payload")
    enc = crypto.encrypt_file(src, tmp_path / "archive.enc", key_path)

    with pytest.raises(archive.BackupError) as exc:
        crypto.decrypt_file(enc, tmp_path / "out1", other_key)
    assert "Dekripsi" in exc.value.safe_message
    assert other_key.read_text().strip() not in exc.value.safe_message
    assert not (tmp_path / "out1").exists()

    tampered = tmp_path / "tampered.enc"
    blob = bytearray(enc.read_bytes())
    blob[-1] ^= 0xFF  # flip tag byte
    tampered.write_bytes(bytes(blob))
    with pytest.raises(archive.BackupError):
        crypto.decrypt_file(tampered, tmp_path / "out2", key_path)

    bad_magic = tmp_path / "not-encrypted.tar.gz"
    bad_magic.write_bytes(b"not-a-kenc-archive")
    with pytest.raises(archive.BackupError) as exc2:
        crypto.decrypt_file(bad_magic, tmp_path / "out3", key_path)
    assert "Format" in exc2.value.safe_message


def test_key_validation_errors_and_key_location_outside_backup_root(tmp_path: Path) -> None:
    backup_root = tmp_path / "backups"
    inside_key = crypto.write_key_file(backup_root / "key.txt")
    with pytest.raises(archive.BackupError) as exc:
        crypto.load_key(inside_key, backup_root=backup_root)
    assert "di luar direktori backup" in exc.value.safe_message

    with pytest.raises(archive.BackupError) as exc_missing:
        crypto.load_key(tmp_path / "missing.key", backup_root=backup_root)
    assert "tidak ditemukan" in exc_missing.value.safe_message

    bad_format = tmp_path / "bad.key"
    bad_format.write_text("not-valid-hex", encoding="ascii")
    with pytest.raises(archive.BackupError) as exc_fmt:
        crypto.load_key(bad_format, backup_root=backup_root)
    assert "Format" in exc_fmt.value.safe_message

    wrong_len = tmp_path / "short.key"
    wrong_len.write_text("abcd", encoding="ascii")
    with pytest.raises(archive.BackupError):
        crypto.load_key(wrong_len, backup_root=backup_root)


def test_unconfigured_or_unknown_algorithm_helpers(tmp_path: Path) -> None:
    assert crypto.normalize_algorithm(" AES_256_GCM ") == "aes-256-gcm"
    assert crypto.resolve_algorithm("aes_256_gcm") == "aes-256-gcm"
    with pytest.raises(archive.BackupError):
        crypto.resolve_algorithm("rot13")

def test_write_key_file_refuses_overwrite(tmp_path: Path) -> None:
    key_path = crypto.write_key_file(tmp_path / "k" / "key.txt")
    original = key_path.read_text(encoding="ascii")
    with pytest.raises(archive.BackupError) as exc:
        crypto.write_key_file(key_path)
    assert "sudah ada" in exc.value.safe_message
    assert key_path.read_text(encoding="ascii") == original
