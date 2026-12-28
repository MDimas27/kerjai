# ADR-014 — Backup Encryption and Key Recovery (R0)

| Field | Nilai |
|---|---|
| Status | Accepted (29 Desember 2026) |
| Pengambil keputusan | PO (keputusan Gate 2 T-20261229-r0-backup-restore, OQ1 = Opsi (a)) |
| Konteks | FR-102 AC-1/AC-5; US-072; INV-28; INV-32; ARD §10.3/§12.4; OQ1 |
| Terkait | `docs/ecc/T-20261229-r0-backup-restore/01-plan.md`; `docs/runbooks/backup-restore.md` |

## 1. Konteks

FR-102 mewajibkan backup terenkripsi (AC-1) dan rencana key recovery yang teruji (AC-5; US-072). Dokumen produk/ARD tidak menetapkan algoritma, manajemen kunci, atau prosedur recovery (OQ1). Implementasi awal (S-1..S-5) berjalan fail-closed: semua run backup `FAILED`, tidak pernah `VERIFIED` tanpa enkripsi. Gate 2 memutuskan OQ1 = Opsi (a).

## 2. Keputusan

1. **Algoritma:** AES-256-GCM (AEAD) melalui pustaka `cryptography` versi **51.0.1** (pinned exact di `backend/requirements.txt`, INV-32).
2. **Verifikasi lisensi & versi:** PyPI JSON API (`https://pypi.org/pypi/cryptography/json`, diakses 29 Desember 2026): versi 51.0.1, `license_expression: Apache-2.0 OR BSD-3-Clause`, `requires_python >=3.9` (classifier Python 3.14 tersedia). Wheel Windows cp39-abi3 sha256 `f2fba05f966c2b3e7f04b7978ffaf79c6c857d1535b8345968bd81958ff3f89b`; wheel Linux cp39-abi3 manylinux_2_28 x86_64 sha256 `a9ce87e3b7c2c61e1372b350b2456e8944704f816fb1d9c16e884e783bf013e3`. Lisensi kompatibel (permissive) — tidak ada dependency non-permissive baru.
3. **Key file:** kunci 256-bit disimpan sebagai 64 karakter hex (+ newline opsional) pada file terpisah di **luar `KERJAI_BACKUP_ROOT`** (`KERJAI_BACKUP_ENCRYPTION_KEY_PATH`), permission `0600` (best-effort). Kode menolak key path yang berada di dalam `backup_root`.
4. **Format arsip terenkripsi:** `MAGIC ("KERJAI-BACKUP-ENC-V1\n") || nonce 12 byte acak || ciphertext || tag GCM 16 byte`. `MAGIC` diautentikasi sebagai AAD; nonce unik per arsip; enkripsi/dekripsi streaming per chunk 1 MiB. File plaintext dihapus permanen setelah enkripsi + verifikasi lulus; arsip tersimpan berekstensi `.enc` dengan checksum SHA-256 file terenkripsi di `backup_run.checksum_sha256`.
5. **Alur backup:** bangun arsip → enkripsi AES-256-GCM → verifikasi dengan mendekripsi ke direktori temp + `verify_archive` (checksum arsip, manifest, dump database, dokumen) → hanya setelah lulus status `VERIFIED` + `encryption_status=ENCRYPTED` (FR-102 AC-1/AC-6).
6. **Restore drill:** memverifikasi checksum arsip terenkripsi, mendekripsi ke direktori temp dengan key yang dikonfigurasi, memverifikasi arsip hasil dekripsi (`verify_archive`), lalu menjalankan restore drill terisolasi (validasi database SQLite `PRAGMA integrity_check` / PostgreSQL `pg_restore --list`). Audit event: `backup`, `restore_drill`, `decrypt` (FR-100; INV-27).
7. **Key recovery:** prosedur = salinan key file terpisah (offline/terpisah dari backup) yang diletakkan di `KERJAI_BACKUP_ENCRYPTION_KEY_PATH` saat recovery; drill/restore diuji memakai salinan key tersebut (`tests/integration/test_backup_service.py::test_restore_drill_decrypts_encrypted_backup_with_key_recovery_copy`). Generator key: `secrets.token_hex(32)` (lihat runbook §1.1).
8. **Default fail-closed:** `KERJAI_BACKUP_ENCRYPTION_ALGORITHM=none` (default) atau key tidak valid → run `FAILED`, tidak pernah `VERIFIED`; arsip plaintext hanya disimpan untuk kasus konfigurasi default none (inspeksi operator), bukan backup terverifikasi.

## 3. Konsekuensi

- Tidak ada backup yang ditandai berhasil tanpa enkripsi + verifikasi; risiko kegagalan dekripsi (key salah/arsip rusak) fail-closed dengan pesan ter-redaksi (INV-28).
- Operasional harus mengelola key file di luar backup root dan menyimpan salinan recovery terpisah; kehilangan key = backup tidak dapat dipulihkan (tidak ada KMS di stack R0).
- Rotasi kunci, HSM/KMS, retensi/purge/offsite (OD-20), RPO/RTO/jadwal (OD-08), dan penjadwalan otomatis (OD-23) berada di luar ADR ini dan tetap `TODO-DECISION`/backlog.
- Setiap upgrade `cryptography` wajib melalui perubahan pin exact + verifikasi versi/lisensi ulang (INV-32).
