# Laporan Task — T-20261229-r0-backup-restore

| Field | Nilai |
|---|---|
| Task ID | T-20261229-r0-backup-restore |
| Tanggal selesai | 29 Desember 2026 |
| Review | **APPROVE** — Round 1 (BLOCK→fix `0f57b28`), Round 2 + verifikasi `ca49c25`, **Round 3 S-6 APPROVE** (`1bc90c7`; fix R3-1..R3-8 `2870637` dikonfirmasi APPROVE) — lihat `03-review.md` |
| Stage | LAPORAN (Gate 2) |
| Keputusan manusia | **SETUJU MERGE** (scope S-1..S-5 + A-1..A-3); **OQ1 = Opsi (a)** (AEAD AES-256-GCM via `cryptography` pinned + key file di luar `backup_root` + key recovery salinan key terpisah) |
| Status | **GATE 2 READY** — seluruh scope termasuk **S-6 DONE**; siap merge/tag oleh manusia (no auto-deploy) |

## 1. Ringkasan

Task membangun **Backup & Restore R0** (FR-102; US-072; TS-13) end-to-end: migration `0009_backup_run`, modul backend `backup` (arsip tar.gz berisi manifest + dump database + dokumen + checksum; source SQLite/`pg_dump`; enkripsi AES-256-GCM; verifikasi checksum/manifest/dump/dokumen; restore drill terisolasi dengan validasi database nyata), API `/api/v1/backup` (`status`, `runs` GET/POST, `restore-drill` POST) dengan `Idempotency-Key` wajib, audit `backup`/`restore_drill`/`decrypt`, permission `backup.view`/`backup.run` (skeleton Owner/Admin — Q9), integrasi komponen `backup` di System Health (faktual, tanpa ambang RPO — OD-08), serta UI `SCR-BACKUP-01` permission-aware berbahasa Indonesia.

**S-6 (enkripsi + key recovery) DONE** sesuai keputusan PO OQ1 = Opsi (a) dan ADR-014: arsip dienkripsi AES-256-GCM (streaming; nonce 12 byte unik; tag 16 byte; AAD) menggunakan `cryptography==51.0.1` (versi/lisensi diverifikasi PyPI; pinned exact), key file 64-hex di luar `backup_root`, plaintext dihapus setelah verifikasi, backup sukses berstatus `VERIFIED`+`ENCRYPTED`, restore drill mendekripsi ke temp + memvalidasi database, prosedur key recovery salinan key terpisah terdokumentasi dan teruji. Konfigurasi default `none`/key invalid tetap fail-closed (`FAILED`, tidak pernah `VERIFIED`). Review Round 1 BLOCK (F-01 HIGH: drill belum memvalidasi database) diperbaiki; Round 2 APPROVE; S-6 Round 3 APPROVE + perbaikan R3-1..R3-8 dikonfirmasi. Seluruh validasi lokal hijau; merge/push/tag adalah tindakan manusia/rilis (tidak ada auto-deploy).

## 2. Requirement terpenuhi

| Ref | Acceptance criteria | Bukti (test/file) |
|---|---|---|
| FR-102 AC-1 | Backup dienkripsi sebelum dianggap berhasil | `crypto.py` AES-256-GCM + `service.py` (enkripsi → verifikasi → `VERIFIED`+`ENCRYPTED`); `test_backup_crypto.py`; `test_backup_service.py::test_run_backup_with_encryption_is_verified_encrypted_and_removes_plaintext`; ADR-014; e2e |
| FR-102 AC-2 | Admin melihat waktu backup terakhir & status | `GET /backup/status`, `/backup/runs`, `BackupView.tsx`; `test_backup_api.py`; e2e `r0-backup-restore.spec.ts` |
| FR-102 AC-3/AC-4 | Restore drill terisolasi + durasi/hasil aktual | `drill.py` (temp dir, `filter="data"`, SQLite `PRAGMA integrity_check` / PostgreSQL `pg_restore --list`), `service.py` (dekripsi + `duration_ms` + `result_summary.decrypted`); `test_backup_verify_drill.py`; `test_backup_drill.py`; `test_backup_service.py` (key recovery + wrong key) |
| FR-102 AC-5 | Cakupan dokumen/database/config registry/key recovery | Manifest `documents` + dump + `config_registry: "not_present"` seam; key recovery runbook §6 + test salinan key (`test_restore_drill_decrypts_encrypted_backup_with_key_recovery_copy`); ADR-014 |
| FR-102 AC-6 | Verifikasi lulus sebelum dianggap berhasil | `verify.py` (checksum arsip plaintext, manifest, checksum dump DB, checksum dokumen); verifikasi pasca-enkripsi (decrypt uji + verify); `test_backup_verify_drill.py`; fail-closed default `none` |
| US-072 | Restore drill + key recovery procedure diuji + hasil tersimpan | `test_backup_service.py` (drill encrypted, key recovery copy, wrong key), `test_backup_drill.py`; `result_summary` + audit `restore_drill`/`decrypt` |
| FR-100 AC-1; INV-27 | Audit aksi sensitif | Audit `backup`/`restore_drill`/`decrypt` entity `backup_run` dalam transaksi yang sama; `test_backup_service.py`, `test_backup_api.py`, `test_backup_drill.py` |
| INV-06 | Idempotency | `Idempotency-Key` wajib (422), replay 200, lintas kind/scope 409 `IDEMPOTENCY_CONFLICT`, race `IntegrityError` ditangani; `test_backup_api.py`, `test_backup_service.py` |
| INV-25/26 | Auth + permission server-side | 401 tanpa sesi, 403 tanpa `backup.view`/`backup.run` semua endpoint; `test_backup_api.py`; e2e role operations 403 |
| INV-28 | Tidak ada secret bocor | Error ter-redaksi (`BackupError.safe_message`), key file di luar `backup_root` + tidak di response/audit, password `pg_dump` via `PGPASSWORD` env (bukan argv); test anti-secret |
| INV-16/32 | Migration + dependency | `0009_backup_run.py` (naik/turun bersih); `cryptography==51.0.1` pinned di `requirements.txt` + `pyproject.toml`, lisensi Apache-2.0 OR BSD-3-Clause terverifikasi PyPI, sha256 wheel tercatat di ADR-014/plan §16 |
| INV-33; OD-08/OD-20 | Tanpa angka RPO/RTO/retensi/offsite | Tidak ada klaim angka; health faktual; runbook placeholder; OD-08/OD-20 tetap OPEN |
| TS-01 / TS-13 | Permission matrix + restore drill | 401/403 matrix + e2e; TS-13 penuh untuk jalur SQLite/CI PG (drill encrypted + validasi DB + duration); `test_backup_verify_drill.py`, `test_backup_drill.py`, `test_backup_service.py`, e2e |
| FR-101 AC-1 | Integrasi komponen health | `backup`: `NOT_CONFIGURED`/`DEGRADED`/`OK` (hanya `VERIFIED`+`ENCRYPTED`); `test_system_health_service.py`, `test_backup_service.py` |
| FR-090 AC-1..2 | Dokumen ikut dibackup | `archive.py` menyalin `KERJAI_DOCUMENT_STORAGE_ROOT` + checksum manifest; `test_backup_archive.py` |

## 3. Files changed

| Modul | File | Jenis |
|---|---|---|
| Config/permission | `backend/app/core/config.py`, `backend/app/modules/identity/permission_registry.py` | modify |
| Migration | `backend/migrations/versions/0009_backup_run.py` | new (migration) |
| Backup module | `backend/app/modules/backup/{__init__,models,schemas,repository,archive,crypto,verify,drill,service,router}.py` | new |
| Wiring | `backend/app/main.py`, `backend/app/models_registry.py`, `backend/app/modules/system_health/service.py` | modify |
| Dependency/CI | `backend/requirements.txt` (`cryptography==51.0.1`), `backend/pyproject.toml`, `.github/workflows/ci.yml` (e2e `postgresql-client-18`) | modify |
| Backend tests | `backend/tests/unit/{test_backup_archive,test_backup_crypto,test_backup_verify_drill,test_permission_registry,test_system_health_service}.py`, `backend/tests/integration/{test_backup_service,test_backup_drill,test_backup_api,test_system_health,test_migration_schema}.py` | new/modify |
| Infra | `infra/compose/docker-compose.dev.yml`, `.env.example` | modify |
| Docs | `docs/adr/ADR-014-backup-encryption.md`, `docs/api/{openapi-r0.json (59 path),README.md}`, `docs/data-dictionary/README.md`, `docs/runbooks/backup-restore.md`, `docs/ux/mockups/README.md` (`SCR-BACKUP-01` TANPA MOCKUP), `docs/ecc/T-20261229-r0-backup-restore/{00-brief,01-plan,03-review,04-laporan}.md`, `docs/ecc/lessons.md` | new/modify |
| Frontend | `frontend/lib/{types,i18n,permissions,mocks/handlers}.ts`, `frontend/features/backup/BackupView.tsx`, `frontend/app/(workspace)/settings/backup/page.tsx`, `frontend/playwright.config.ts` | new/modify |
| Frontend tests | `frontend/tests/components/BackupView.test.tsx`, `frontend/tests/e2e/{r0-backup-restore.spec.ts,global-teardown.ts}`, `frontend/tests/lib/{mocks-contract,i18n-permissions}.test.ts` | new/modify |

**Commit task (di atas `dab4370`):** `52d2d98` (S-1), `6267aca` (S-2), `b6b4b09` (S-3), `78b7318` (S-4), `e1be345` (S-5), `344ccd0` (A-1), `9d33d25` (A-2), `f60ff2a` (A-3), `d86f115` (deviasi), `0f57b28` (fix R1), `ca49c25` (fix R2), `5a82aab` (review+laporan awal), `d24e07b` (Gate 2/OQ1), `1bc90c7` (**S-6**), `2870637` (fix R3), plus commit laporan final ini.

**Migration:** `0009_backup_run` (tabel `backup_run`; `idempotency_key` unik; deployment-level nullable scope — OQ5). Tidak ada perubahan skema untuk S-6.

## 4. Bukti kualitas

| Item | Hasil |
|---|---|
| Unit test backend | Termasuk dalam **146 passed** total suite (crypto, archive, verify, drill, backup service, permission registry, system health) |
| Integration test | Termasuk dalam 146 passed — API 401/403 matrix, idempotency replay/conflict/race, encrypted backup + drill + key recovery + wrong key + missing checksum, audit, migration schema, health backup |
| Frontend test | **37 passed** (10 file; `BackupView` 6 test state/aksi/permission) |
| E2E | **9 passed** (Playwright: 2 backup termasuk encrypted `VERIFIED`+`ENCRYPTED` + drill `VERIFIED` + health `OK`; 2 docs; 2 system health; 3 foundation) |
| Lint/type check | Backend `ruff check .` OK, `mypy app` OK; Frontend `npm run lint` OK, `npm run typecheck` OK, `npm run build` OK |
| Dependency scan | `cryptography==51.0.1` pinned exact (requirements + pyproject); PyPI versi `51.0.1`, `license_expression = Apache-2.0 OR BSD-3-Clause`, wheel sha256 tercatat (ADR-014 §2.2; plan §16); tidak ada Valkey/Redis |
| Migration | `alembic upgrade head → downgrade base → upgrade head` OK (termasuk `0009_backup_run`); `docker compose config --quiet` OK |
| OpenAPI | `docs/api/openapi-r0.json` **59 path** (termasuk `/backup/*`, enum filter) |
| Review | **APPROVE** Round 3 + konfirmasi `2870637` (`03-review.md`) |

## 5. Deviasi dari plan

| Deviasi | Alasan | Dampak |
|---|---|---|
| Tabel `backup_run` mendapat kolom `idempotency_key` (unik) di luar daftar kolom awal plan | Replay idempotency INV-06 | Migration `0009`; tercatat plan §12 |
| OQ5 diimplementasikan deployment-level (`workspace_id`/`company_id` nullable menyimpan konteks pemanggil) | Rekomendasi plan disetujui Gate 1 | Replay `Idempotency-Key` terikat scope pemanggil; kind/scope berbeda → 409 |
| S-6 dieksekusi setelah Gate 2 (bukan saat `/ecc-execute` awal) | OQ1 belum diputuskan saat eksekusi awal; PO memilih Opsi (a) di Gate 2 | Dikerjakan di commit `1bc90c7` + fix `2870637`; review Round 3 APPROVE |
| Restore drill synthetic test memakai baris `BackupRun` sintetis + arsip terenkripsi asli | Prasyarat `VERIFIED`+`ENCRYPTED` butuh alur penuh; test production flow juga tersedia | Test integrasi + API + e2e menguji alur nyata |
| Komponen `backup` health faktual (bukan `NOT_CONFIGURED` tetap) | Lanjutan FR-101 setelah modul backup ada | `NOT_CONFIGURED`/`DEGRADED`/`OK` tanpa ambang RPO (OD-08) |
| `pg_dump`/`pg_restore` tetap tooling eksternal (OQ2) | Dipilih plan; CI e2e kini memasang `postgresql-client-18` | Jalur PG nyata di CI/ops; lokal SQLite |
| Review menemukan F-01 HIGH (drill belum validasi DB) + R2-1 MEDIUM (scheme URL pg_dump) + R3-1/R3-2 MEDIUM | Kekurangan implementasi awal | Diperbaiki di `0f57b28`, `ca49c25`, `2870637`; semua dikonfirmasi APPROVE |
| Mock/komponen UI menampilkan contoh `VERIFIED`+`ENCRYPTED`; test fail-closed tetap ada di backend/komponen | Menyesuaikan kontrak S-6 | `BackupView.test.tsx` tetap menguji state FAILED/DEGRADED; e2e menguji sukses terenkripsi |

## 6. TODO-DECISION & open decisions

| OD / Q | Status | Default aman di kode | Perlu keputusan sebelum |
|---|---|---|---|
| OQ1 enkripsi + key management + key recovery | **DECIDED — Opsi (a), DIIMPLEMENTASIKAN (S-6; ADR-014)** | AES-256-GCM + key file di luar `backup_root`; default `none`/key invalid → `FAILED` fail-closed | Rotasi key/HSM/KMS (backlog) |
| OQ2 tooling dump PostgreSQL | Disetujui plan (`pg_dump`) | `PostgresDumpBackupSource` fail-closed bila binary absen; CI pasang client 18 | Pilot PostgreSQL |
| OQ3 penjadwalan | OPEN (OD-08/OD-23) | Tanpa scheduler; runbook cron placeholder | Backup terjadwal otomatis |
| OQ4 lokasi & retensi backup | OPEN (OD-20) | `backup_root` lokal; tanpa purge/offsite | Operasi produksi |
| OQ5 scope backup_run | Diputuskan Gate 1 (deployment-level) | `workspace_id`/`company_id` nullable, replay terikat scope | — |
| OQ6 status health backup | Diputuskan Gate 1; kode: `OK` hanya `VERIFIED`+`ENCRYPTED`, `DEGRADED` lainnya, `NOT_CONFIGURED` belum ada run | `get_status`/`get_backup_health` | — |
| OQ7 manifest config registry | Seam `config_registry: "not_present"` | Menunggu FR-070 | Integrasi FR-070 |
| OQ8 restore in-place | Diputuskan Gate 1 (bukan API) | Runbook operator (dekripsi via ADR-014) | Otomatisasi restore |
| OQ9 permission backup | Skeleton Owner/Admin (Q9 OPEN) | `backup.view`/`backup.run` | Matriks role final/IT Admin |
| OD-08 RPO/RTO/jadwal drill | OPEN | Tanpa angka/ambang; durasi aktual dicatat | Penjadwalan/alert/SLA |
| OD-20 retensi/purge/offsite | OPEN | Backup lokal; tanpa purge/offsite | Operasi produksi |
| OD-23 job queue | OPEN | Tanpa scheduler/Redis/Valkey | Penjadwalan otomatis |

**Sisa `TODO-DECISION` di kode:** hanya OD-08/OD-20/OD-23/Q9/OQ5/OQ7 (seam/default aman); tidak ada lagi TODO-DECISION(OQ1) pada jalur backup.

## 7. Sisa risiko & tindak lanjut

- **Key management:** key file tunggal di luar `backup_root` + salinan recovery manual; belum ada KMS/HSM/rotasi key (ADR-014 §3 backlog). Kehilangan kedua salinan key = backup tidak dapat dipulihkan — operator wajib mengelola salinan recovery.
- **Jalur PostgreSQL nyata:** lokal diuji dengan SQLite + unit `pg_dump`/`pg_restore`; CI e2e (PostgreSQL 18.7 + `postgresql-client-18`) belum dijalankan/push pada sesi ini — verifikasi CI setelah push.
- **Restore drill PostgreSQL** memakai `pg_restore --list` (validasi arsip dump), bukan restore penuh ke DB sementara; restore penuh tetap prosedur operator (OQ8).
- **RPO/RTO (OD-08), retensi/offsite (OD-20), scheduler (OD-23), Q9 IT Admin** tetap OPEN; runbook hanya placeholder tanpa angka/klaim.
- **Arsip plaintext default unconfigured:** bila `KERJAI_BACKUP_ENCRYPTION_ALGORITHM=none`, run `FAILED` dengan arsip plaintext untuk inspeksi operator (bukan backup terverifikasi); operator production wajib mengonfigurasi enkripsi.
- **Nitpick non-blocking:** R3-8 belum punya test negatif khusus kegagalan `unlink`; file SQLite e2e yang masih terkunci di Windows diabaikan global teardown (gitignored).
- **CI remote:** belum dijalankan; verifikasi lokal lengkap.

## 8. Lessons (disalin ke `docs/ecc/lessons.md`)

- `2026-12-29 | T-20261229-r0-backup-restore | Restore drill tidak boleh mengklaim database_restored/integrity tanpa memvalidasi dump (SQLite PRAGMA integrity_check; PostgreSQL pg_restore --list) | Validasi DB nyata + test dump rusak; jangan set field sukses hanya dari keberadaan file`
- `2026-12-29 | T-20261229-r0-backup-restore | Kredensial pg_dump tidak boleh di argv; gunakan PGPASSWORD + URL tanpa password; libpq butuh skema postgresql:// (bukan postgresql+psycopg://) | Normalkan scheme + sanitasi kredensial; test argv tidak memuat password`
- `2026-12-29 | T-20261229-r0-backup-restore | Nilai path dari manifest arsip tetap input tidak tepercaya; validasi terhadap .. dan path absolut sebelum dipakai | Guard PurePosixPath untuk database.file/doc.path + test traversal`
- `2026-12-29 | T-20261229-r0-backup-restore | Replay Idempotency-Key pada resource deployment-level harus terikat scope pemanggil dan tahan race unique constraint | Bandingkan scope+kind; tangkap IntegrityError → replay/409 IDEMPOTENCY_CONFLICT`
- `2026-12-29 | T-20261229-r0-backup-restore | Fitur dengan TODO-DECISION blocking (enkripsi OQ1) harus fail-closed: status gagal jujur + alasan ter-redaksi, dan Gate 2 ditandai HOLD bukan selesai | Guard fail-closed + catat residual; jangan menandai VERIFIED sebelum syarat keamanan terpenuhi`
- `2026-12-29 | T-20261229-r0-backup-restore | Keputusan PO dapat diberikan saat Gate 2 dan mengubah status OQ dari OPEN menjadi DECIDED tanpa implementasi menyusul otomatis | Catat keputusan di plan/laporan + buka follow-up eksplisit; jangan klaim acceptance criteria yang belum diimplementasikan`
- `2026-12-29 | T-20261229-r0-backup-restore | Enkripsi arsip backup wajib AEAD dengan nonce unik, tag terautentikasi, dan pembersihan plaintext fail-closed; default tidak terkonfigurasi harus menolak VERIFIED | Format MAGIC+nonce+tag, streaming, unlink plaintext dalam try, wajib checksum saat drill; test negatif key salah/tampered/config invalid`
- `2026-12-29 | T-20261229-r0-backup-restore | Pin dependency kripto harus sinkron di seluruh manifest (requirements.txt + pyproject.toml) dan tool native (pg_dump) tersedia di CI | Verifikasi versi/lisensi/wheel digest dari sumber resmi; sinkronkan manifest + CI; reviewer memeriksa keduanya`

**Usulan rule berulang:** pelajaran "verifikasi dependency dari sumber resmi + sinkronkan seluruh manifest/CI" dan "fail-closed tanpa klaim sebelum verifikasi" berulang lintas task R0 — diusulkan menjadi checklist wajib di `docs/05-api-conventions.md`/guide dependency atau `AGENTS.md` §4/§6 (belum diubah tanpa persetujuan).

## 9. Gate 2 checklist

- [x] `/ecc-review` = **APPROVE** (Round 3 + konfirmasi `2870637`; `03-review.md`)
- [x] DoD `AGENTS.md` §6 lulus item per item:
  - [x] Kode sesuai plan; deviasi tercatat (§5 + plan §12–§17)
  - [x] Unit + integration + frontend + e2e lulus (**146 backend, 37 frontend, 9 e2e**)
  - [x] Permission/tenant-scope test untuk endpoint baru (TS-01: 401/403 matrix + e2e)
  - [x] Audit event aksi sensitif (`backup`, `restore_drill`, `decrypt`)
  - [x] Migration Alembic bersih (naik/turun/naik); `docker compose config --quiet` OK
  - [x] Lint + type check + scan dependensi lulus (`cryptography==51.0.1` pinned + lisensi terverifikasi)
  - [x] Business rule baru menyebut ID sumber (FR-102/FR-100/US-072/INV-xx/OD/OQ/Q9/ADR-014)
  - [x] Dokumen diperbarui (ADR-014, OpenAPI 59 path, data dictionary, runbook, mockups registry)
- [x] Audit event untuk aksi sensitif ada
- [x] Dokumen diperbarui bila contract berubah
- [x] Tidak ada blocking TODO-DECISION untuk merge — OQ1 diputuskan PO = Opsi (a) dan diimplementasikan (S-6); OD-08/OD-20/OD-23/Q9 tetap seam/default aman
- [x] **Persetujuan manusia diberikan:** SETUJU MERGE (Gate 2, 29 Desember 2026); merge/push/tag mengikuti instruksi rilis manusia (no auto-deploy)

**Status akhir: GATE 2 READY — S-6 DONE, seluruh acceptance criteria FR-102 AC-1..6 terpenuhi pada scope R0 (SQLite lokal / PG CI).**
