# Laporan Task — T-20261229-r0-backup-restore

| Field | Nilai |
|---|---|
| Task ID | T-20261229-r0-backup-restore |
| Tanggal selesai | 29 Desember 2026 |
| Review | APPROVE (`03-review.md`, Round 2 + verifikasi lanjutan `ca49c25`, 29 Desember 2026) |
| Stage | LAPORAN (Gate 2) |
| Status | **GATE 2 HOLD** — S-1..S-5 + A-1..A-3 selesai & APPROVE; **S-6 (enkripsi + key recovery) BLOCKED menunggu keputusan PO OQ1** |

## 1. Ringkasan

Task membangun fondasi **Backup & Restore R0** (FR-102; US-072; TS-13) sesuai plan Gate 1: migration `0009_backup_run`, modul backend `backup` (arsip tar.gz berisi manifest + dump database + dokumen + checksum, source SQLite/`pg_dump` fail-safe, verifikasi checksum/manifest/dump/dokumen, restore drill terisolasi dengan validasi database nyata), API `/api/v1/backup` (`status`, `runs` GET/POST, `restore-drill` POST) dengan `Idempotency-Key` wajib, audit `backup`/`restore_drill`, permission `backup.view`/`backup.run` (skeleton Owner/Admin — Q9), integrasi komponen `backup` di System Health (faktual, tanpa ambang RPO — OD-08), serta UI `SCR-BACKUP-01` permission-aware berbahasa Indonesia.

**Enkripsi backup (FR-102 AC-1/AC-5) tidak diimplementasikan (S-6 BLOCKED — `TODO-DECISION(OQ1)`)** karena algoritma/key management/key recovery tidak ditemukan di dokumen. Guard fail-closed aktif: setiap run backup berstatus `FAILED` (`encryption_status=NONE`, `verification_status=FAILED`) dengan alasan ter-redaksi memuat `TODO-DECISION(OQ1)`; tidak ada backup yang pernah ditandai `VERIFIED` tanpa enkripsi. Review Round 1 BLOCK (F-01 HIGH: drill belum memvalidasi database) diperbaiki, Round 2 APPROVE, temuan non-blocking R2-1..R2-7 ditutup dan diverifikasi. Gate 2 berstatus HOLD menunggu keputusan manusia/OQ1.

## 2. Requirement terpenuhi

| Ref | Acceptance criteria | Bukti (test/file) |
|---|---|---|
| FR-102 AC-2 | Trigger backup + riwayat + status | `POST/GET /api/v1/backup/runs`, `GET /backup/status`; `test_backup_api.py`; `BackupView.tsx`; e2e `r0-backup-restore.spec.ts` |
| FR-102 AC-3/AC-4 | Restore drill terisolasi + durasi aktual | `drill.py` (temp dir, `filter="data"`, data live tidak tersentuh); `test_backup_verify_drill.py`; `test_backup_drill.py` (happy path sintetis, `duration_ms`, `result_summary`) |
| FR-102 AC-6 | Verifikasi sebelum backup dianggap berhasil | `verify.py` (checksum arsip, manifest, checksum dump DB, checksum dokumen); `test_verify_archive_*`; tidak ada jalur `VERIFIED` tanpa verifikasi + enkripsi |
| FR-102 AC-1/AC-5 | Backup terenkripsi + key recovery | **BELUM — S-6 BLOCKED (OQ1)**; fail-closed guard `service.py`; tanpa dependency baru (`cryptography` tidak ditambahkan) |
| FR-100 AC-1; INV-27 | Audit aksi sensitif | Audit `backup`/`restore_drill` entity `backup_run` dalam transaksi yang sama; `test_backup_service.py`, `test_backup_api.py`, `test_backup_drill.py` |
| INV-06 | Idempotency | `Idempotency-Key` wajib (422 bila absen), replay 200, lintas kind/scope 409 `IDEMPOTENCY_CONFLICT`, race ditangani; `test_backup_api.py`, `test_backup_service.py` |
| INV-25/26 | Auth + permission server-side | 401 tanpa sesi, 403 tanpa `backup.view`/`backup.run` untuk semua endpoint; `test_backup_api.py`; e2e role operations 403 |
| INV-28 | Tidak ada secret bocor | Error ter-redaksi (`BackupError.safe_message`), manifest tanpa secret, password `pg_dump` via `PGPASSWORD` env (bukan argv), test anti-secret |
| INV-16/32 | Migration + tanpa dependency baru | `0009_backup_run.py` (naik/turun bersih); `requirements.txt` tidak berubah |
| INV-33; OD-08/OD-20 | Tanpa angka RPO/RTO/retensi/offsite | Tidak ada klaim angka; komponen health faktual; runbook hanya placeholder |
| TS-01 / TS-13 | Permission matrix + restore drill | 401/403 matrix + e2e; drill terisolasi dengan validasi DB (SQLite `PRAGMA integrity_check`; PostgreSQL `pg_restore --list`) dan test negatif |
| FR-101 AC-1 | Integrasi komponen health | Komponen `backup`: `NOT_CONFIGURED`/`DEGRADED`/`OK` (hanya `VERIFIED`+`ENCRYPTED`); `test_system_health_service.py` |

## 3. Files changed

| Modul | File | Jenis |
|---|---|---|
| Config/permission | `backend/app/core/config.py`, `backend/app/modules/identity/permission_registry.py` | modify |
| Migration | `backend/migrations/versions/0009_backup_run.py` | new |
| Backup module | `backend/app/modules/backup/{__init__,models,schemas,repository,archive,verify,drill,service,router}.py` | new |
| Wiring | `backend/app/main.py`, `backend/app/models_registry.py`, `backend/app/modules/system_health/service.py` | modify |
| Backend tests | `backend/tests/unit/{test_backup_archive,test_backup_verify_drill,test_permission_registry,test_system_health_service}.py`, `backend/tests/integration/{test_backup_service,test_backup_drill,test_backup_api,test_system_health,test_migration_schema}.py` | new/modify |
| Infra | `infra/compose/docker-compose.dev.yml`, `.env.example` | modify |
| Docs | `docs/api/{openapi-r0.json (59 path),README.md}`, `docs/data-dictionary/README.md`, `docs/runbooks/backup-restore.md`, `docs/ux/mockups/README.md` (`SCR-BACKUP-01` TANPA MOCKUP), `docs/ecc/T-20261229-r0-backup-restore/{00-brief,01-plan,03-review,04-laporan}.md`, `docs/ecc/lessons.md` | new/modify |
| Frontend | `frontend/lib/{types,i18n,permissions,mocks/handlers}.ts`, `frontend/features/backup/BackupView.tsx`, `frontend/app/(workspace)/settings/backup/page.tsx` | new/modify |
| Frontend tests | `frontend/tests/components/BackupView.test.tsx`, `frontend/tests/e2e/r0-backup-restore.spec.ts`, `frontend/tests/lib/{mocks-contract,i18n-permissions}.test.ts` | new/modify |

Commit task (di atas `dab4370`): `52d2d98`, `6267aca`, `b6b4b09`, `78b7318`, `e1be345`, lanjutan A-1/A-2/A-3, `d86f115`, fix review `0f57b28`, fix review `ca49c25`, plus commit laporan ini.

## 4. Bukti kualitas

| Item | Hasil |
|---|---|
| Unit test backend | Termasuk dalam **133 passed** total suite (verify/drill, archive, backup service, permission registry, system health) |
| Integration test | Termasuk dalam 133 passed — API 401/403 matrix, idempotency replay/conflict, audit, migration schema, health backup component |
| Frontend test | **37 passed** (10 file; `BackupView` 6 test: aksi owner, view-only, permission, empty, loading, error) |
| E2E | **9 passed** (Playwright: 2 backup + 2 docs + 2 system health + 3 foundation) |
| Lint/type check | Backend `ruff check .` OK, `mypy app` OK; Frontend `npm run lint` OK, `npm run typecheck` OK, `npm run build` OK |
| Dependency scan | Tidak ada dependency baru (`cryptography` tidak ditambahkan) |
| Migration | `alembic upgrade head → downgrade base → upgrade head` OK (termasuk `0009_backup_run`) |
| Compose | `docker compose config --quiet` OK |
| OpenAPI | `docs/api/openapi-r0.json` 59 path (termasuk `/backup/*`, enum filter) |
| Review | `/ecc-review` **APPROVE** (`03-review.md`) |

## 5. Deviasi dari plan

| Deviasi | Alasan | Dampak |
|---|---|---|
| Tabel `backup_run` mendapat kolom `idempotency_key` (unik) di luar daftar kolom awal plan | Replay idempotency INV-06 | Migration `0009`; tercatat plan §12 |
| OQ5 diimplementasikan deployment-level (`workspace_id`/`company_id` nullable menyimpan konteks pemanggil) | Rekomendasi plan disetujui Gate 1 | Replay `Idempotency-Key` terikat scope pemanggil; kind/scope berbeda → 409 |
| S-6 tidak dieksekusi | OQ1 OPEN: algoritma/key management/key recovery tidak ada di dokumen | Semua backup `FAILED` fail-closed; arsip mentah tersimpan untuk operator; TS-13 parsial sampai S-6 |
| Restore drill happy path diuji dengan baris `BackupRun` sintetis (`VERIFIED`+`ENCRYPTED`) | Belum ada jalur produksi yang menghasilkan status itu tanpa S-6 | Test integrasi mensyaratkan DB SQLite valid; PostgreSQL memakai unit test `pg_restore` |
| Komponen `backup` health bersifat faktual (bukan `NOT_CONFIGURED` tetap) | Lanjutan FR-101 setelah modul backup ada | `NOT_CONFIGURED`/`DEGRADED`/`OK` tanpa ambang RPO (OD-08) |
| Review menemukan F-01 HIGH (drill belum validasi DB) | Kekurangan implementasi awal | Diperbaiki di `0f57b28`; Round 2 APPROVE |
| `pg_dump` butuh binary eksternal (OQ2) | Tooling dipilih plan | Gagal ter-redaksi bila `pg_dump` tidak tersedia; bukan dependency Python |

## 6. TODO-DECISION & open decisions

| OD / Q | Status | Default aman di kode | Perlu keputusan sebelum |
|---|---|---|---|
| OQ1 enkripsi + key management + key recovery | **OPEN — BLOCKING S-6** | `backup_encryption_algorithm=none`; semua run `FAILED` + `TODO-DECISION(OQ1)`; tidak pernah `VERIFIED` | Implementasi S-6, backup produksi, FR-102 AC-1/AC-5 |
| OQ2 tooling dump PostgreSQL | Disetujui plan (pg_dump) | `PostgresDumpBackupSource` fail-closed bila binary absen | Pilot PostgreSQL |
| OQ5 scope backup_run | Diputuskan Gate 1 (deployment-level) | `workspace_id`/`company_id` nullable, replay terikat scope | — |
| OQ6 status health backup | Diputuskan Gate 1 | `NOT_CONFIGURED`/`DEGRADED`/`OK` (VERIFIED+ENCRYPTED) | — |
| OQ8 restore in-place | Diputuskan Gate 1 (bukan API) | Runbook operator | Otomatisasi restore |
| OQ9 permission backup | Skeleton Owner/Admin | `backup.view`/`backup.run` | Matriks role final/Q9 IT Admin |
| OD-08 RPO/RTO/jadwal drill | OPEN | Tanpa angka/ambang; durasi aktual dicatat | Penjadwalan/alert/SLA |
| OD-20 retensi/purge/offsite | OPEN | Backup lokal saja; arsip lama tidak dihapus otomatis | Operasi produksi |
| OD-23 job queue | OPEN | Tanpa scheduler/internal queue | Penjadwalan otomatis |

## 7. Sisa risiko & tindak lanjut

- **S-6 BLOCKED (OQ1):** enkripsi + key recovery belum ada → FR-102 AC-1/AC-5 belum terpenuhi dan TS-13 parsial; backup produksi tidak dapat dianggap berhasil sampai S-6 disetujui & diimplementasikan. Gate 2 berstatus **HOLD** untuk keputusan ini.
- **Arsip plaintext tersimpan** saat run `FAILED` untuk inspeksi operator (root `0700`, file `0600` best-effort); retensi/pembersihan menunggu OD-20/OQ1.
- **Jalur PostgreSQL nyata belum diuji end-to-end di lokal:** runner lokal SQLite (Docker daemon tidak aktif); unit test memverifikasi sanitasi URL + env `PGPASSWORD` + cabang `pg_restore`; restore drill PG nyata tetap di CI/ops.
- **Verifikasi DB drill PostgreSQL** memakai `pg_restore --list` (validasi arsip dump), bukan restore penuh ke database sementara; restore penuh tetap prosedur operator (OQ8).
- **Backlog LOW review (N-1/N-2):** assertion `"user" not in joined` vacuous (kosmetik); checksum dokumen string kosong bergantung mismatch hash.
- **CI remote belum dijalankan**; verifikasi lokal lengkap.

## 8. Lessons (disalin ke `docs/ecc/lessons.md`)

- `2026-12-29 | T-20261229-r0-backup-restore | Restore drill tidak boleh mengklaim database_restored/integrity tanpa memvalidasi dump (SQLite PRAGMA integrity_check; PostgreSQL pg_restore --list) | Validasi DB nyata + test dump rusak; jangan set field sukses hanya dari keberadaan file`
- `2026-12-29 | T-20261229-r0-backup-restore | Kredensial pg_dump tidak boleh di argv; gunakan PGPASSWORD + URL tanpa password; libpq butuh skema postgresql:// (bukan postgresql+psycopg://) | Normalkan scheme + sanitasi kredensial; test argv tidak memuat password`
- `2026-12-29 | T-20261229-r0-backup-restore | Nilai path dari manifest arsip tetap input tidak tepercaya; validasi terhadap .. dan path absolut sebelum dipakai | Guard PurePosixPath untuk database.file/doc.path + test traversal`
- `2026-12-29 | T-20261229-r0-backup-restore | Replay Idempotency-Key pada resource deployment-level harus terikat scope pemanggil dan tahan race unique constraint | Bandingkan scope+kind; tangkap IntegrityError → replay/409 IDEMPOTENCY_CONFLICT`
- `2026-12-29 | T-20261229-r0-backup-restore | Fitur dengan TODO-DECISION blocking (enkripsi OQ1) harus fail-closed: status gagal jujur + alasan ter-redaksi, dan Gate 2 ditandai HOLD bukan selesai | Guard fail-closed + catat residual; jangan menandai VERIFIED sebelum syarat keamanan terpenuhi`

## 9. Gate 2 checklist

- [x] `/ecc-review` = APPROVE (`03-review.md`, Round 2 + verifikasi `ca49c25`)
- [x] DoD AGENTS.md §6 lulus (item per item):
  - [x] Kode sesuai plan; deviasi tercatat (§5 + `01-plan.md` §12/§14)
  - [x] Unit + integration + frontend + e2e lulus (133 backend, 37 frontend, 9 e2e)
  - [x] Permission/tenant-scope test untuk endpoint baru (TS-01: 401/403 matrix + e2e)
  - [x] Audit event untuk aksi sensitif (`backup`, `restore_drill`)
  - [x] Migration Alembic bersih (naik/turun/naik)
  - [x] Lint + type check + scan dependensi lulus
  - [x] Business rule baru menyebut ID sumber (FR-102/FR-100/INV-xx/OD/OQ/Q9)
  - [x] Dokumen diperbarui (OpenAPI 59 path, data dictionary, runbook, mockups registry)
- [x] Audit event untuk aksi sensitif ada
- [x] Dokumen diperbarui bila contract berubah
- [ ] **Tidak ada blocking TODO-DECISION untuk merge** — **BELUM:** OQ1 (enkripsi + key recovery) memblokir FR-102 AC-1/AC-5 dan step S-6; keputusan manusia diperlukan
- [ ] **Menunggu persetujuan manusia untuk merge/PR (no silent approval)** — **GATE 2 HOLD**

> Catatan Gate 2: S-1..S-5 + A-1..A-3 lengkap, teruji, dan APPROVE; penggabungan parsial (tanpa S-6) atau menunggu keputusan OQ1 adalah keputusan manusia/PO. Tidak ada auto-merge.
