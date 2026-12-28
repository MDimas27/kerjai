"""Backup archive encryption (FR-102 AC-1/AC-5; US-072; INV-28; OQ1 Opsi (a)).

Decision: docs/adr/ADR-014-backup-encryption.md. AES-256-GCM (AEAD) via
`cryptography` pinned exact (INV-32). Key file (32 bytes hex, 0600) lives
outside `backup_root`; key recovery uses a separate key-file copy.

Binary format: MAGIC || 12-byte nonce || ciphertext || 16-byte GCM tag.
MAGIC is authenticated as AAD. Errors are safe/redacted (never include key
material or path contents).
"""

from __future__ import annotations

import os
import secrets
from pathlib import Path

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

from app.modules.backup.archive import BackupError

ALGORITHM_AES_256_GCM = "aes-256-gcm"
SUPPORTED_ALGORITHMS = frozenset({ALGORITHM_AES_256_GCM})
MAGIC = b"KERJAI-BACKUP-ENC-V1\n"
NONCE_BYTES = 12
KEY_BYTES = 32
TAG_BYTES = 16
_CHUNK = 1024 * 1024


def generate_key() -> str:
    """Return a new random 256-bit key encoded as 64 hex characters."""

    return secrets.token_hex(KEY_BYTES)


def write_key_file(path: Path) -> Path:
    """Create a NEW backup key file atomically with 0600 mode; never overwrites."""

    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        raise BackupError(
            "File key enkripsi backup sudah ada; file tidak ditimpa."
        ) from None
    except OSError:
        raise BackupError("File key enkripsi backup tidak dapat dibuat.") from None
    try:
        with os.fdopen(fd, "w", encoding="ascii") as handle:
            handle.write(generate_key() + "\n")
    except Exception:
        path.unlink(missing_ok=True)
        raise BackupError("File key enkripsi backup tidak dapat dibuat.") from None
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass
    return path


def normalize_algorithm(value: str) -> str:
    return value.strip().lower().replace("_", "-")


def resolve_algorithm(value: str) -> str:
    normalized = normalize_algorithm(value)
    if normalized not in SUPPORTED_ALGORITHMS:
        raise BackupError("Algoritma enkripsi backup tidak didukung.")
    return normalized


def _is_within(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def load_key(key_path: Path, *, backup_root: Path | None = None) -> bytes:
    """Load and validate a 32-byte key; enforce key location outside backup_root."""

    if backup_root is not None and _is_within(key_path, backup_root):
        raise BackupError(
            "File key enkripsi backup harus berada di luar direktori backup."
        )
    if not key_path.is_file():
        raise BackupError("File key enkripsi backup tidak ditemukan.")
    try:
        raw = key_path.read_text(encoding="ascii").strip()
    except (OSError, UnicodeDecodeError):
        raise BackupError("File key enkripsi backup tidak dapat dibaca.") from None
    if len(raw) != KEY_BYTES * 2:
        raise BackupError("Format file key enkripsi backup tidak valid.")
    try:
        key = bytes.fromhex(raw)
    except ValueError:
        raise BackupError("Format file key enkripsi backup tidak valid.") from None
    if len(key) != KEY_BYTES:
        raise BackupError("Format file key enkripsi backup tidak valid.")
    return key


def encrypt_file(
    src: Path,
    dest: Path,
    key_path: Path,
    *,
    backup_root: Path | None = None,
) -> Path:
    """Encrypt `src` to `dest` with AES-256-GCM (streaming chunks)."""

    if not src.is_file():
        raise BackupError("Arsip backup tidak ditemukan untuk dienkripsi.")
    key = load_key(key_path, backup_root=backup_root)
    nonce = os.urandom(NONCE_BYTES)
    cipher = Cipher(algorithms.AES(key), modes.GCM(nonce))
    encryptor = cipher.encryptor()
    encryptor.authenticate_additional_data(MAGIC)
    try:
        dest.parent.mkdir(parents=True, exist_ok=True)
        with src.open("rb") as fin, dest.open("wb") as fout:
            fout.write(MAGIC)
            fout.write(nonce)
            while chunk := fin.read(_CHUNK):
                fout.write(encryptor.update(chunk))
            tail = encryptor.finalize()
            if tail:
                fout.write(tail)
            fout.write(encryptor.tag)
        try:
            os.chmod(dest, 0o600)
        except OSError:
            pass
        return dest
    except BackupError:
        dest.unlink(missing_ok=True)
        raise
    except Exception:
        dest.unlink(missing_ok=True)
        raise BackupError("Enkripsi arsip backup gagal.") from None


def decrypt_file(
    src: Path,
    dest: Path,
    key_path: Path,
    *,
    backup_root: Path | None = None,
) -> Path:
    """Decrypt `src` to `dest`; fails closed on wrong key/tampered data."""

    if not src.is_file():
        raise BackupError("Arsip backup terenkripsi tidak ditemukan.")
    key = load_key(key_path, backup_root=backup_root)
    header_len = len(MAGIC) + NONCE_BYTES
    try:
        total = src.stat().st_size
        if total < header_len + TAG_BYTES:
            raise BackupError("Format arsip backup terenkripsi tidak valid.")
        with src.open("rb") as fin:
            if fin.read(len(MAGIC)) != MAGIC:
                raise BackupError("Format arsip backup terenkripsi tidak valid.")
            nonce = fin.read(NONCE_BYTES)
            if len(nonce) != NONCE_BYTES:
                raise BackupError("Format arsip backup terenkripsi tidak valid.")
            fin.seek(total - TAG_BYTES)
            tag = fin.read(TAG_BYTES)
            if len(tag) != TAG_BYTES:
                raise BackupError("Format arsip backup terenkripsi tidak valid.")
            fin.seek(header_len)
            remaining = total - header_len - TAG_BYTES
            decryptor = Cipher(algorithms.AES(key), modes.GCM(nonce, tag)).decryptor()
            decryptor.authenticate_additional_data(MAGIC)
            dest.parent.mkdir(parents=True, exist_ok=True)
            try:
                with dest.open("wb") as fout:
                    while remaining > 0:
                        chunk = fin.read(min(_CHUNK, remaining))
                        if not chunk:
                            raise BackupError(
                                "Format arsip backup terenkripsi tidak valid."
                            )
                        remaining -= len(chunk)
                        fout.write(decryptor.update(chunk))
                    fout.write(decryptor.finalize())
            except BackupError:
                dest.unlink(missing_ok=True)
                raise
            except InvalidTag:
                dest.unlink(missing_ok=True)
                raise BackupError(
                    "Dekripsi arsip backup gagal: key salah atau arsip rusak."
                ) from None
            except Exception:
                dest.unlink(missing_ok=True)
                raise BackupError("Dekripsi arsip backup gagal.") from None
        try:
            os.chmod(dest, 0o600)
        except OSError:
            pass
        return dest
    except BackupError:
        raise
    except Exception:
        dest.unlink(missing_ok=True)
        raise BackupError("Dekripsi arsip backup gagal.") from None
