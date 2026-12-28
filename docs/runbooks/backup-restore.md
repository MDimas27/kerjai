# Runbook — Backup & Restore Drill (R0)

> Cakupan: FR-102 (AC-1..6), US-072, TS-13; ARD §12.4/§10.3; ADR-014 (enkripsi + key recovery). **Tidak ada klaim RPO/RTO** — target per service tier & jadwal drill = OD-08 OPEN; retensi/offsite = OD-20 OPEN; penjadwalan = OD-23 OPEN.

## 1. Prasyarat

- Root backup lokal: `KERJAI_BACKUP_ROOT` (default `./data/backups`; compose dev: volume `kerjai_backups`).
- Root dokumen: `KERJAI_DOCUMENT_STORAGE_ROOT` (volume `kerjai_documents`).
- Database: PostgreSQL 18.7 (produksi/CI) atau SQLite (dev/test).
- Akses: permission `backup.view` / `backup.run` (skeleton Owner/Admin — Q9 IT Admin menunggu PO).
- **Enkripsi (FR-102 AC-1/AC-5; ADR-014):**
  - `KERJAI_BACKUP_ENCRYPTION_ALGORITHM=aes-256-gcm`
  - `KERJAI_BACKUP_ENCRYPTION_KEY_PATH=/path/di/luar/backup_root/backup.key` (wajib di luar `KERJAI_BACKUP_ROOT`)
  - Key file: 64 karakter hex (32 byte) + newline opsional, permission `0600`.
  - Default `none`/key kosong/tidak valid → **fail-closed**: run backup `FAILED` dan tidak pernah `VERIFIED`.

### 1.1 Membuat key file (operator)

```bash
mkdir -p /etc/kerjai/secrets && chmod 700 /etc/kerjai/secrets
python -c "import secrets; print(secrets.token_hex(32))" > /etc/kerjai/secrets/backup.key
chmod 600 /etc/kerjai/secrets/backup.key
```

- Simpan **salinan key recovery** di lokasi terpisah/offline (mis. password manager/escrow offline); jangan letakkan salinan di dalam `backup_root`.
- Jangan pernah menaruh isi key di env/log/audit/repo (INV-28).

## 2. Trigger backup

- API: `POST /api/v1/backup/runs` dengan header `Idempotency-Key` (wajib) → membuat `BackupRun` (`BACKUP`).
- UI: menu **Backup & Restore** (`SCR-BACKUP-01`) → tombol **Jalankan Backup**.
- Status: `GET /api/v1/backup/status` (backup terakhir, drill terakhir, status komponen); riwayat: `GET /api/v1/backup/runs`.
- Setiap aksi tercatat di audit (`action=backup`, `entity=backup_run`) — FR-100 AC-1; INV-27.
- Replay `Idempotency-Key` hanya untuk scope pemanggil yang sama; scope/kind berbeda → `409 IDEMPOTENCY_CONFLICT`.
- Root backup dibuat dengan permission ketat (`0700`; arsip `0600` bila OS mendukung).

### Penjadwalan (placeholder)

- Scheduler internal belum ada (OD-23); tidak ada Valkey/Redis di R0 (ADR-013).
- Contoh cron host (hanya contoh operasional; interval/target RPO/RTO **bukan** keputusan agent — OD-08):

```cron
# Contoh placeholder — sesuaikan dengan keputusan PO (OD-08/OD-23)
# 0 2 * * * curl -fsS -X POST -H "Cookie: ..." -H "X-CSRF-Token: ..." -H "Idempotency-Key: cron-$(date +\%s)" http://127.0.0.1:8000/api/v1/backup/runs
```

## 3. Isi arsip

- `manifest.json` — `format_version`, `created_at`, `app_version`, `alembic_head`, `database: {file, engine, size_bytes, checksum_sha256}`, daftar dokumen + checksum SHA-256, `config_registry: "not_present"` (FR-070 belum diimplementasikan — seam).
- `database/database.sqlite` (dev/test) atau `database/database.dump` (PostgreSQL via `pg_dump` — OQ2 tooling; gagal ter-redaksi bila `pg_dump` tidak tersedia).
- `documents/…` — salinan file dari root dokumen (FR-090; FR-102 AC-5).
- Arsip plaintext (tar.gz) dienkripsi menjadi `<nama>.tar.gz.enc` dengan AES-256-GCM (`MAGIC || nonce 12B || ciphertext || tag 16B`; ADR-014). Plaintext dihapus setelah enkripsi + verifikasi lulus.
- `backup_run.checksum_sha256` = SHA-256 arsip terenkripsi; `size_bytes` = ukuran arsip terenkripsi; `result_summary.archive_checksum_sha256` = SHA-256 arsip plaintext untuk verifikasi drill.
- Tidak ada secret (key/password) di manifest/error/audit (INV-28).

## 4. Verifikasi (FR-102 AC-6)

- Backup tidak dianggap berhasil sampai verifikasi lulus: checksum arsip plaintext, manifest + dump database ada, checksum dump database & setiap dokumen cocok.
- Alur: bangun arsip → enkripsi AES-256-GCM → dekripsi uji ke direktori temp + verifikasi → status `VERIFIED`, `encryption_status=ENCRYPTED`, `encryption_algorithm=aes-256-gcm`.
- Kegagalan enkripsi/verifikasi → run `FAILED` ter-redaksi, arsip tidak ditandai berhasil (file enc yang gagal dihapus).

## 5. Restore drill terisolasi (FR-102 AC-3/AC-4; US-072; TS-13)

- API: `POST /api/v1/backup/restore-drill` (`Idempotency-Key` wajib) — atau tombol **Jalankan Restore Drill** di UI.
- Prasyarat: ada backup `VERIFIED` + `ENCRYPTED`; jika belum ada → drill `FAILED` ("Belum ada backup terverifikasi+terenkripsi.").
- Drill memverifikasi checksum arsip terenkripsi, mendekripsi ke direktori temp (temp dir dihapus setelah drill), memverifikasi checksum arsip plaintext/manifest/dump/dokumen, mengekstrak ke direktori temp terisolasi (`filter="data"`, path traversal ditolak), lalu memvalidasi database hasil ekstrak secara nyata: SQLite → `PRAGMA integrity_check` (read-only); PostgreSQL → `pg_restore --list`. **Tidak** menyentuh database/dokumen live.
- Hasil drill (`duration_ms` aktual, `result_summary`: `database_restored`, `database_validation` (`sqlite_integrity_ok`/`pg_restore_list_ok`), `documents_restored`, `integrity`, `isolated_environment`, `decrypted`) disimpan di `backup_run` (`kind=RESTORE_DRILL`) + audit `restore_drill` dan `decrypt`.
- Key salah/arsip rusak → drill `FAILED` dengan pesan ter-redaksi (tanpa key material).

## 6. Key recovery (FR-102 AC-5; US-072; ADR-014)

1. Ambil salinan key recovery (yang disimpan terpisah) dan letakkan di path aman di server, mis. `/etc/kerjai/secrets/backup.key` (di luar `backup_root`, permission `0600`).
2. Set `KERJAI_BACKUP_ENCRYPTION_KEY_PATH` ke path tersebut; restart backend.
3. Verifikasi dengan menjalankan restore drill (`POST /api/v1/backup/restore-drill` → status `VERIFIED` + `result_summary.decrypted=true`).
4. Prosedur ini diuji otomatis memakai salinan key terpisah (`test_restore_drill_decrypts_encrypted_backup_with_key_recovery_copy`); key salah teruji gagal aman.

## 7. Restore in-place (operator — bukan API; OQ8)

Restore produksi tidak diekspos lewat API/UI. Prosedur operator (setelah keputusan OQ2/OD-20):

1. Hentikan penerimaan trafik aplikasi; buat backup baru bila memungkinkan.
2. Siapkan environment terisolasi untuk verifikasi arsip (checksum, manifest, dokumen).
3. Dekripsi arsip memakai key sesuai §6 (format ADR-014: `MAGIC || nonce || ciphertext || tag`; gunakan `app.modules.backup.crypto.decrypt_file`).
4. Restore database: `pg_restore` ke database target (PostgreSQL) atau salin file SQLite (dev).
5. Salin `documents/` ke `KERJAI_DOCUMENT_STORAGE_ROOT`.
6. Jalankan verifikasi integritas (jumlah/checksum dokumen; cek aplikasi/health) sebelum membuka trafik.
7. Catat durasi, hasil, dan aktor di laporan insiden/audit.

## 8. Batas R0 & backlog

- RPO/RTO target & jadwal drill (OD-08) — **belum ditetapkan**; hanya durasi aktual yang dicatat.
- Retensi/purge/offsite (OD-20) — belum ada; backup lokal saja.
- Rotasi kunci, HSM/KMS, dan multi-key — belum ada (ADR-014 §3 backlog).
- Tooling PostgreSQL `pg_dump` (OQ2) — `PostgresDumpBackupSource` gagal ter-redaksi bila binary tidak tersedia.
- Notifikasi kegagalan backup (FR-082) — R1; R0 hanya status/audit/UI.
- Enkripsi storage dokumen (FR-090) — hanya ikut dibackup, bukan enkripsi at-rest dokumen.
