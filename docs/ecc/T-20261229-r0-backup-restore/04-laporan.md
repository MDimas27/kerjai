# Laporan Task — T-20261229-r0-backup-restore

| Field | Nilai |
|---|---|
| Task ID | T-20261229-r0-backup-restore |
| Tanggal selesai | 29 Desember 2026 |
| Review | APPROVE (`03-review.md`, Round 2 + verifikasi lanjutan `ca49c25`, 29 Desember 2026) |
| Stage | LAPORAN (Gate 2) |
| Keputusan manusia | **SETUJU MERGE**; **OQ1 = Opsi (a)** (AEAD `cryptography`/AES-256-GCM + key file di luar `backup_root` + key recovery salinan key terpisah) |
| Status | **GATE 2 READY** — disetujui manusia untuk merge/PR; S-6 (implementasi enkripsi + key recovery) menjadi follow-up sebelum klaim FR-102 AC-1/AC-5 / rilis produksi |

## 0. Keputusan manusia (Gate 2, 29 Desember 2026)

- **Merge:** SETUJU MERGE untuk scope yang telah direview (`S-1..S-5` + `A-1..A-3`; commit terakhir sebelum laporan `ca49c25`).
- **OQ1 = Opsi (a)** sesuai rekomendasi brief §8: enkripsi arsip dengan AEAD pustaka standar (`cryptography`, versi pinned exact + verifikasi lisensi saat execute — INV-32), key file di luar direktori backup (`KERJAI_BACKUP_ENCRYPTION_KEY_PATH`), key recovery = prosedur salinan key terpisah yang terdokumentasi dan diuji (FR-102 AC-1/AC-5; US-072).
- **Konsekuensi:** S-6 tidak diimplementasikan di rangkaian commit ini (sebelumnya BLOCKED); keputusan OQ1 membuka S-6 sebagai **follow-up execution** (tambah `cryptography` pinned, modul `crypto`, alur backup → `VERIFIED` + `ENCRYPTED`, drill sukses, runbook key recovery, test). Sampai S-6 dieksekusi dan direview, guard fail-closed tetap aktif: semua run backup `FAILED` (`encryption_status=NONE`), tidak ada backup yang ditandai `VERIFIED`.
- **Tidak ada auto-merge/push/deploy** yang dilakukan stage laporan; eksekusi merge/PR/push tetap tindakan manusia.

## 1. Ringkasan

Task membangun fondasi **Backup & Restore R0** (FR-102; US-072; TS-13) sesuai plan Gate 1: migration `0009_backup_run`, modul backend `backup` (arsip tar.gz berisi manifest + dump database + dokumen + checksum, source SQLite/`pg_dump` fail-safe, verifikasi checksum/manifest/dump/dokumen, restore drill terisolasi dengan validasi database nyata), API `/api/v1/backup` (`status`, `runs` GET/POST, `restore-drill` POST) dengan `Idempotency-Key` wajib, audit `backup`/`restore_drill`, permission `backup.view`/`backup.run` (skeleton Owner/Admin — Q9), integrasi komponen `backup` di System Health (faktual, tanpa ambang RPO — OD-08), serta UI `SCR-BACKUP-01` permission-aware berbahasa Indonesia.

**Enkripsi backup (FR-102 AC-1/AC-5) belum diimplementasikan pada commit ini** — S-6 awalnya BLOCKED karena OQ1 belum diputuskan; pada Gate 2 PO memutuskan **Opsi (a)** dan menyetujui merge scope yang ada. Guard fail-closed aktif: setiap run backup berstatus `FAILED` (`encryption_status=NONE`, `verification_status=FAILED`) dengan alasan ter-redaksi memuat `TODO-DECISION(OQ1)`; tidak ada backup yang pernah ditandai `VERIFIED` tanpa enkripsi. Review Round 1 BLOCK (F-01 HIGH: drill belum memvalidasi database) diperbaiki (`0f57b28`), Round 2 APPROVE, temuan non-blocking R2-1..R2-7 ditutup (`ca49c25`) dan diverifikasi APPROVE.

## 2. Requirement terpenuhi

| Ref | Acceptance criteria | Bukti (test/file) |
|---|---|---|
| FR-102 AC-2 | Trigger backup + riwayat + status | `POST/GET /api/v1/backup/runs`, `GET /backup/status`; `test_backup_api.py`; `BackupView.tsx`; e2e `r0-backup-restore.spec.ts` |
| FR-102 AC-3/AC-4 | Restore drill terisolasi + durasi aktual | `drill.py` (temp dir, `filter="data"`, data live tidak tersentuh; validasi DB SQLite `PRAGMA integrity_check` / PostgreSQL `pg_restore --list`); `test_backup_verify_drill.py`; `test_backup_drill.py` (happy path sintetis, `duration_ms`, `result_summary`) |
| FR-102 AC-6 | Verifikasi sebelum backup dianggap berhasil | `verify.py` (checksum arsip, manifest, checksum dump DB, checksum dokumen); `test_verify_archive_*`; tidak ada jalur `VERIFIED` tanpa verifikasi + enkripsi |
| FR-102 AC-1/AC-5 | Backup terenkripsi + key recovery | **BELUM terpenuhi pada commit ini** — S-6 belum dieksekusi; **PO memutuskan OQ1 = Opsi (a)** pada Gate 2 → siap dieksekusi sebagai follow-up; fail-closed guard `service.py` tetap aktif; tanpa dependency baru di commit ini (`cryptography` belum ditambahkan) |
| FR-100 AC-1; INV-27 | Audit aksi sensitif | Audit `backup`/`restore_drill` entity `backup_run` dalam transaksi yang sama; `test_backup_service.py`, `test_backup_api.py`, `test_backup_drill.py` |
| INV-06 | Idempotency | `Idempotency-Key` wajib (422 bila absen), replay 200, lintas kind/scope 409 `IDEMPOTENCY_CONFLICT`, race ditangani; `test_backup_api.py`, `test_backup_service.py` |
| INV-25/26 | Auth + permission server-side | 401 tanpa sesi, 403 tanpa `backup.view`/`backup.run` untuk semua endpoint; `test_backup_api.py`; e2e role operations 403 |
| INV-28 | Tidak ada secret bocor | Error ter-redaksi (`BackupError.safe_message`), manifest tanpa secret, password `pg_dump` via `PGPASSWORD` env (bukan argv), test anti-secret |
| INV-16/32 | Migration + tanpa dependency baru | `0009_backup_run.py` (naik/turun bersih); `requirements.txt` tidak berubah (S-6 akan menambah `cryptography` pinned saat dieksekusi) |
| INV-33; OD-08/OD-20 | Tanpa angka RPO/RTO/retensi/offsite | Tidak ada klaim angka; komponen health faktual; runbook hanya placeholder |
| TS-01 / TS-13 | Permission matrix + restore drill | 401/403 matrix + e2e; drill terisolasi dengan validasi DB + test negatif |
| FR-101 AC-1 | Integrasi komponen health | Komponen `backup`: `NOT_CONFIGURED`/`DEGRADED`/`OK` (hanya `VERIFIED`+`ENCRYPTED`); `test_system_health_service.py` |
| FR-090 AC-1..2 | Dokumen ikut dibackup | `archive.py` menyalin `KERJAI_DOCUMENT_STORAGE_ROOT` ke `documents/` + checksum manifest; `test_backup_archive.py` |

## 3. Files changed

| Modul | File | Jenis |
|---|---|---|
| Config/permission | `backend/app/core/config.py`, `backend/app/modules/identity/permission_registry.py` | modify |
| Migration | `backend/migrations/versions/0009_backup_run.py` | new (migration) |
| Backup module | `backend/app/modules/backup/{__init__,models,schemas,repository,archive,verify,drill,service,router}.py` | new |
| Wiring | `backend/app/main.py`, `backend/app/models_registry.py`, `backend/app/modules/system_health/service.py` | modify |
| Backend tests | `backend/tests/unit/{test_backup_archive,test_backup_verify_drill,test_permission_registry,test_system_health_service}.py`, `backend/tests/integration/{test_backup_service,test_backup_drill,test_backup_api,test_system_health,test_migration_schema}.py` | new/modify |
| Infra | `infra/compose/docker-compose.dev.yml`, `.env.example` | modify |
| Docs | `docs/api/{openapi-r0.json (59 path),README.md}`, `docs/data-dictionary/README.md`, `docs/runbooks/backup-restore.md`, `docs/ux/mockups/README.md` (`SCR-BACKUP-01` TANPA MOCKUP), `docs/ecc/T-20261229-r0-backup-restore/{00-brief,01-plan,03-review,04-laporan}.md`, `docs/ecc/lessons.md` | new/modify |
| Frontend | `frontend/lib/{types,i18n,permissions,mocks/handlers}.ts`, `frontend/features/backup/BackupView.tsx`, `frontend/app/(workspace)/settings/backup/page.tsx` | new/modify |
| Frontend tests | `frontend/tests/components/BackupView.test.tsx`, `frontend/tests/e2e/r0-backup-restore.spec.ts`, `frontend/tests/lib/{mocks-contract,i18n-permissions}.test.ts` | new/modify |

Commit task (di atas `dab4370`): `52d2d98` (S-1), `6267aca` (S-2), `b6b4b09` (S-3), `78b7318` (S-4), `e1be345` (S-5), `344ccd0` (A-1), `9d33d25` (A-2), `f60ff2a` (A-3), `d86f115` (deviasi), `0f57b28` (fix review R1), `ca49c25` (fix review R2), `5a82aab` (review+laporan), plus commit penutupan Gate 2 (keputusan PO).

## 4. Bukti kualitas

| Item | Hasil |
|---|---|
| Unit test backend | Termasuk dalam **133 passed** total suite (verify/drill, archive, backup service, permission registry, system health) |
| Integration test | Termasuk dalam 133 passed — API 401/403 matrix, idempotency replay/conflict, audit, migration schema, health backup component |
| Frontend test | **37 passed** (10 file; `BackupView` 6 test: aksi owner, view-only, permission, empty, loading, error) |
| E2E | **9 passed** (Playwright: 2 backup + 2 docs + 2 system health + 3 foundation) |
| Lint/type check | Backend `ruff check .` OK, `mypy app` OK; Frontend `npm run lint` OK, `npm run typecheck` OK, `npm run build` OK |
| Dependency scan | Tidak ada dependency baru di commit ini; `cryptography` ditambahkan hanya saat S-6 dieksekusi (pinned exact + lisensi diverifikasi — INV-32) |
| Migration | `alembic upgrade head → downgrade base → upgrade head` OK (termasuk `0009_backup_run`); `docker compose config --quiet` OK |
| OpenAPI | `docs/api/openapi-r0.json` 59 path (termasuk `/backup/*`, enum filter) |
| Review | `/ecc-review` **APPROVE** (`03-review.md`: Round 2 + verifikasi `ca49c25`) |

## 5. Deviasi dari plan

| Deviasi | Alasan | Dampak |
|---|---|---|
| Tabel `backup_run` mendapat kolom `idempotency_key` (unik) di luar daftar kolom awal plan | Replay idempotency INV-06 | Migration `0009`; tercatat plan §12 |
| OQ5 diimplementasikan deployment-level (`workspace_id`/`company_id` nullable menyimpan konteks pemanggil) | Rekomendasi plan disetujui Gate 1 | Replay `Idempotency-Key` terikat scope pemanggil; kind/scope berbeda → 409 |
| S-6 tidak dieksekusi dalam rangkaian commit ini | OQ1 belum diputuskan saat `/ecc-execute`; keputusan PO Opsi (a) datang di Gate 2 | Follow-up wajib sebelum klaim FR-102 AC-1/AC-5 / produksi; guard fail-closed sementara |
| Restore drill happy path diuji dengan baris `BackupRun` sintetis (`VERIFIED`+`ENCRYPTED`) | Belum ada jalur produksi yang menghasilkan status itu tanpa S-6 | Test integrasi mensyaratkan DB SQLite valid; PostgreSQL memakai unit test `pg_restore` |
| Komponen `backup` health bersifat faktual (bukan `NOT_CONFIGURED` tetap) | Lanjutan FR-101 setelah modul backup ada | `NOT_CONFIGURED`/`DEGRADED`/`OK` tanpa ambang RPO (OD-08) |
| Review menemukan F-01 HIGH (drill belum validasi DB) | Kekurangan implementasi awal | Diperbaiki di `0f57b28`; Round 2 APPROVE |
| `pg_dump` butuh binary eksternal (OQ2) | Tooling dipilih plan | Gagal ter-redaksi bila `pg_dump` tidak tersedia; bukan dependency Python |

## 6. TODO-DECISION & open decisions

| OD / Q | Status | Default aman di kode | Perlu keputusan sebelum |
|---|---|---|---|
| OQ1 enkripsi + key management + key recovery | **DECIDED — Opsi (a)** (PO, Gate 2 29 Des 2026) | Guard fail-closed tetap aktif sampai S-6 dieksekusi (`TODO-DECISION(OQ1)` di pesan error); belum ada `cryptography` | S-6 execution (follow-up) sebelum backup terenkripsi/produksi; ADR + runbook key recovery + test |
| OQ2 tooling dump PostgreSQL | Disetujui plan (pg_dump) | `PostgresDumpBackupSource` fail-closed bila binary absen | Pilot PostgreSQL |
| OQ3 penjadwalan | OPEN (OD-08/OD-23) | Tanpa scheduler; runbook cron placeholder | Backup terjadwal otomatis |
| OQ4 lokasi & retensi backup | OPEN (OD-20) | `backup_root` lokal; tanpa purge/offsite | Operasi produksi |
| OQ5 scope backup_run | Diputuskan Gate 1 (deployment-level) | `workspace_id`/`company_id` nullable, replay terikat scope | — |
| OQ6 status health backup | Diputuskan Gate 1 | `NOT_CONFIGURED`/`DEGRADED`/`OK` (VERIFIED+ENCRYPTED) | — |
| OQ7 manifest config registry | Seam `config_registry: "not_present"` | Menunggu FR-070 | Integrasi FR-070 |
| OQ8 restore in-place | Diputuskan Gate 1 (bukan API) | Runbook operator | Otomatisasi restore |
| OQ9 permission backup | Skeleton Owner/Admin (Q9 OPEN) | `backup.view`/`backup.run` | Matriks role final/IT Admin |
| OD-08 RPO/RTO/jadwal drill | OPEN | Tanpa angka/ambang; durasi aktual dicatat | Penjadwalan/alert/SLA |
| OD-20 retensi/purge/offsite | OPEN | Backup lokal saja; arsip lama tidak dihapus otomatis | Operasi produksi |
| OD-23 job queue | OPEN | Tanpa scheduler/internal queue | Penjadwalan otomatis |

## 7. Sisa risiko & tindak lanjut

- **S-6 follow-up (sudah diputuskan Opsi a, belum diimplementasikan):** tambahkan `cryptography` versi pinned exact (verifikasi versi/lisensi resmi + catat link — AGENTS §4; INV-32), modul `crypto.py` (AES-256-GCM, key file di luar `backup_root`), alur backup `VERIFIED` + `encryption_status=ENCRYPTED` hanya setelah verifikasi/decrypt lulus, restore drill decrypt + validasi, prosedur + test key recovery (salinan key terpisah), ADR keputusan enkripsi/key recovery, update runbook/config. Sampai selesai: FR-102 AC-1/AC-5 belum terpenuhi dan TS-13 parsial; jangan aktifkan backup produksi.
- **Arsip plaintext tersimpan** saat run `FAILED` untuk inspeksi operator (root `0700`, file `0600` best-effort); retensi/pembersihan menunggu OD-20/S-6.
- **Jalur PostgreSQL nyata belum diuji end-to-end di lokal:** runner lokal SQLite (Docker daemon tidak aktif); unit test memverifikasi sanitasi URL + env `PGPASSWORD` + cabang `pg_restore`; restore drill PG nyata tetap di CI/ops.
- **Verifikasi DB drill PostgreSQL** memakai `pg_restore --list` (validasi arsip dump), bukan restore penuh ke database sementara; restore penuh tetap prosedur operator (OQ8).
- **Backlog LOW review (N-1/N-2):** assertion `"user" not in joined` vacuous (kosmetik); checksum dokumen string kosong bergantung mismatch hash.
- **CI remote belum dijalankan/push**; verifikasi lokal lengkap. Merge/push/tag adalah tindakan manusia.

## 8. Lessons (disalin ke `docs/ecc/lessons.md`)

- `2026-12-29 | T-20261229-r0-backup-restore | Restore drill tidak boleh mengklaim database_restored/integrity tanpa memvalidasi dump (SQLite PRAGMA integrity_check; PostgreSQL pg_restore --list) | Validasi DB nyata + test dump rusak; jangan set field sukses hanya dari keberadaan file`
- `2026-12-29 | T-20261229-r0-backup-restore | Kredensial pg_dump tidak boleh di argv; gunakan PGPASSWORD + URL tanpa password; libpq butuh skema postgresql:// (bukan postgresql+psycopg://) | Normalkan scheme + sanitasi kredensial; test argv tidak memuat password`
- `2026-12-29 | T-20261229-r0-backup-restore | Nilai path dari manifest arsip tetap input tidak tepercaya; validasi terhadap .. dan path absolut sebelum dipakai | Guard PurePosixPath untuk database.file/doc.path + test traversal`
- `2026-12-29 | T-20261229-r0-backup-restore | Replay Idempotency-Key pada resource deployment-level harus terikat scope pemanggil dan tahan race unique constraint | Bandingkan scope+kind; tangkap IntegrityError → replay/409 IDEMPOTENCY_CONFLICT`
- `2026-12-29 | T-20261229-r0-backup-restore | Fitur dengan TODO-DECISION blocking (enkripsi OQ1) harus fail-closed: status gagal jujur + alasan ter-redaksi, dan Gate 2 ditandai HOLD bukan selesai | Guard fail-closed + catat residual; jangan menandai VERIFIED sebelum syarat keamanan terpenuhi`
- `2026-12-29 | T-20261229-r0-backup-restore | Keputusan PO dapat diberikan saat Gate 2 dan mengubah status OQ dari OPEN menjadi DECIDED tanpa implementasi menyusul otomatis | Catat keputusan di plan/laporan + buka follow-up eksplisit; jangan klaim acceptance criteria yang belum diimplementasikan`

## 9. Gate 2 checklist

- [x] `/ecc-review` = APPROVE (`03-review.md`, Round 2 + verifikasi `ca49c25`)
- [x] DoD AGENTS.md §6 lulus item per item:
  - [x] Kode sesuai plan; deviasi tercatat (§5 + `01-plan.md` §12–§15)
  - [x] Unit + integration + frontend + e2e lulus (133 backend, 37 frontend, 9 e2e)
  - [x] Permission/tenant-scope test untuk endpoint baru (TS-01: 401/403 matrix + e2e)
  - [x] Audit event untuk aksi sensitif (`backup`, `restore_drill`)
  - [x] Migration Alembic bersih (naik/turun/naik)
  - [x] Lint + type check + scan dependensi lulus
  - [x] Business rule baru menyebut ID sumber (FR-102/FR-100/INV-xx/OD/OQ/Q9)
  - [x] Dokumen diperbarui (OpenAPI 59 path, data dictionary, runbook, mockups registry)
- [x] Audit event untuk aksi sensitif ada
- [x] Dokumen diperbarui bila contract berubah
- [x] Tidak ada blocking TODO-DECISION untuk merge — **OQ1 diputuskan PO = Opsi (a)**; implementasi S-6 dicatat sebagai follow-up (bukan blocker merge scope yang disetujui); OD-08/OD-20/OD-23/Q9 tetap seam/default aman
- [x] **Persetujuan manusia diberikan:** SETUJU MERGE (Gate 2, 29 Desember 2026); merge/push/PR tetap tindakan manusia (no auto-merge/deploy)

> **Status akhir: GATE 2 READY** — disetujui manusia untuk merge; S-6 follow-up wajib sebelum backup terenkripsi/klaim FR-102 AC-1/AC-5.
