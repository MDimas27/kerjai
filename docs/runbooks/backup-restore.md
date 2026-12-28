# Runbook — Backup & Restore Drill (R0)

> Cakupan: FR-102 (AC-1..6), US-072, TS-13; ARD §12.4/§10.3. **Tidak ada klaim RPO/RTO** — target per service tier & jadwal drill = OD-08 OPEN; retensi/offsite = OD-20 OPEN; enkripsi/key recovery = OQ1 OPEN (lihat `docs/ecc/T-20261229-r0-backup-restore/01-plan.md` §8).

## 1. Prasyarat

- Root backup lokal: `KERJAI_BACKUP_ROOT` (default `./data/backups`; compose dev: volume `kerjai_backups`).
- Root dokumen: `KERJAI_DOCUMENT_STORAGE_ROOT` (volume `kerjai_documents`).
- Database: PostgreSQL 18.7 (produksi/CI) atau SQLite (dev/test).
- Akses: permission `backup.view` / `backup.run` (skeleton Owner/Admin — Q9 IT Admin menunggu PO).
- **Enkripsi (FR-102 AC-1/AC-5):** `KERJAI_BACKUP_ENCRYPTION_ALGORITHM=none` secara default → **fail-closed**: run backup berstatus `FAILED` dan tidak pernah `VERIFIED` sampai S-6 dieksekusi. PO sudah memutuskan **OQ1 = Opsi (a)** (Gate 2, 29 Des 2026): AEAD `cryptography` pinned + key file di luar `backup_root` + key recovery salinan key terpisah; implementasi S-6 = follow-up.

## 2. Trigger backup

- API: `POST /api/v1/backup/runs` dengan header `Idempotency-Key` (wajib) → membuat `BackupRun` (`BACKUP`).
- UI: menu **Backup & Restore** (`SCR-BACKUP-01`) → tombol **Jalankan Backup**.
- Status: `GET /api/v1/backup/status` (backup terakhir, drill terakhir, status komponen); riwayat: `GET /api/v1/backup/runs`.
- Setiap aksi tercatat di audit (`action=backup`, `entity=backup_run`) — FR-100 AC-1; INV-27.
- Replay `Idempotency-Key` hanya untuk scope pemanggil yang sama; scope/kind berbeda → `409 IDEMPOTENCY_CONFLICT`.
- Root backup dibuat dengan permission ketat (`0700`; arsip `0600` bila OS mendukung) dan arsip mentah tidak dienkripsi sampai OQ1 diputuskan (OD-20 untuk retensi/pembersihan).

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
- Checksum SHA-256 arsip disimpan di `backup_run.checksum_sha256` dan `size_bytes` aktual.
- Tidak ada secret di manifest/error/audit (INV-28).

## 4. Verifikasi (FR-102 AC-6)

- Backup tidak dianggap berhasil sampai verifikasi lulus: checksum arsip, manifest + dump database ada, checksum setiap dokumen cocok.
- Saat ini run backup berhenti `FAILED` sebelum verifikasi karena enkripsi belum dikonfigurasi (OQ1). Setelah S-6 disetujui, alur: bangun arsip → enkripsi → verifikasi → status `VERIFIED` + `encryption_status=ENCRYPTED`.

## 5. Restore drill terisolasi (FR-102 AC-3/AC-4; US-072; TS-13)

- API: `POST /api/v1/backup/restore-drill` (`Idempotency-Key` wajib) — atau tombol **Jalankan Restore Drill** di UI.
- Prasyarat: ada backup `VERIFIED` + `ENCRYPTED` (saat ini belum ada karena OQ1) → drill berstatus `FAILED` dengan pesan ter-redaksi.
- Drill mengekstrak arsip ke direktori **sementara terisolasi**, memvalidasi path aman (`filter="data"`), manifest, checksum dump database, checksum dokumen, lalu memvalidasi database hasil ekstrak secara nyata: SQLite → `PRAGMA integrity_check` (mode read-only); PostgreSQL → `pg_restore --list` terhadap dump. Direktori temp dihapus setelah drill. **Tidak** menyentuh database/dokumen live.
- Hasil drill (`duration_ms` aktual, `result_summary`: `database_restored`, `database_validation` (`sqlite_integrity_ok`/`pg_restore_list_ok`), `documents_restored`, `integrity`, `isolated_environment`) disimpan di `backup_run` (`kind=RESTORE_DRILL`) + audit `restore_drill`.

## 6. Restore in-place (operator — bukan API; OQ8)

Restore produksi tidak diekspos lewat API/UI. Prosedur operator (setelah keputusan OQ1/OQ2/OD-20):

1. Hentikan penerimaan trafik aplikasi; buat backup baru bila memungkinkan.
2. Siapkan environment terisolasi untuk verifikasi arsip (checksum, manifest, dokumen).
3. Dekripsi arsip menggunakan kunci dari lokasi aman (prosedur **key recovery** menunggu keputusan OQ1 — US-072 "Key recovery procedure diuji").
4. Restore database: `pg_restore` ke database target (PostgreSQL) atau salin file SQLite (dev).
5. Salin `documents/` ke `KERJAI_DOCUMENT_STORAGE_ROOT`.
6. Jalankan verifikasi integritas (jumlah/checksum dokumen; cek aplikasi/health) sebelum membuka trafik.
7. Catat durasi, hasil, dan aktor di laporan insiden/audit.

## 7. Batas R0 & backlog

- RPO/RTO target & jadwal drill (OD-08) — **belum ditetapkan**; hanya durasi aktual yang dicatat.
- Retensi/purge/offsite (OD-20) — belum ada; backup lokal saja.
- Enkripsi + key recovery (OQ1/S-6) — **BLOCKED** sampai keputusan PO/ADR (`TODO-DECISION`).
- Tooling PostgreSQL `pg_dump` (OQ2) — `PostgresDumpBackupSource` gagal ter-redaksi bila binary tidak tersedia.
- Notifikasi kegagalan backup (FR-082) — R1; R0 hanya status/audit/UI.
