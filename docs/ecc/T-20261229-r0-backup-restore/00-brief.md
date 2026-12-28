# Task Brief — T-20261229-r0-backup-restore

| Field | Nilai |
|---|---|
| Task ID | T-20261229-r0-backup-restore |
| Tanggal | 29 Desember 2026 |
| Sumber request | User/PLANNER — lanjutan R0 Foundation: Backup & Restore (FR-102, P0) sesuai roadmap `docs/08` §6.L (`SCR-BACKUP-01`, R0) dan Wave 1 |
| Stage | PREP |
| Status | READY untuk `/ecc-plan` dengan syarat keputusan PO/ADR untuk enkripsi + key recovery, OD-08, OD-20, OD-23, Q9; bagian terkait ditandai `TODO-DECISION` — lihat §4, §8, §9 |

## 1. Ringkasan tugas

Implementasi **Backup & Restore baseline R0** (FR-102, P0; US-072): backup PostgreSQL + storage dokumen (dan seam config registry) ke arsip terenkripsi, pencatatan `BackupRun` (waktu terakhir, status, hasil verifikasi — FR-102 AC-2/AC-6), verifikasi backup (checksum/integritas/decrypt) sebelum dianggap berhasil, restore drill di environment terisolasi yang mencatat durasi + hasil aktual (FR-102 AC-3/AC-4), serta rencana cakupan dokumen/database/config registry/key recovery (FR-102 AC-5). Halaman admin `SCR-BACKUP-01` menampilkan waktu backup terakhir, status, riwayat run, dan hasil restore drill (read-only + aksi terotorisasi). **RPO/RTO target dan jadwal drill (OD-08), retensi/lokasi backup/offsite (OD-20), runtime job queue/penjadwalan (OD-23), taksonomi role IT Admin (Q9), serta algoritma enkripsi/key management/key recovery (TIDAK DITEMUKAN di dokumen)** tidak diputuskan agent — dicatat sebagai `TODO-DECISION`/OPEN QUESTION. Stage ini hanya PREP — tidak menulis kode/migration/test.

## 2. Requirement & sitasi

| Ref | Sumber | Relevansi |
|---|---|---|
| FR-102 AC-1..6 | `docs/prd/KERJAI_PRD_User_Stories_v2.0.md` §4.11 (baris 721–731) | AC-1 backup terjadwal & dienkripsi; AC-2 admin melihat waktu backup terakhir & status; AC-3 restore diuji pada environment terisolasi; AC-4 restore drill mencatat durasi & hasil; AC-5 dokumen, database, config registry, encryption key recovery direncanakan; AC-6 backup tidak dianggap berhasil sampai verification lulus |
| US-072 | `docs/prd` §5 Epic E08 (baris 1101–1111) | Restore di environment terisolasi; integrity checks lulus; RPO/RTO aktual dicatat; key recovery procedure diuji; hasil restore drill tersimpan |
| FR-101 AC-1 | `docs/prd` §4.11 (baris 712–720) | Health page menampilkan komponen **backup** — saat ini `NOT_CONFIGURED` di `system_health` (`TODO-DECISION(OD-08)`); task ini menjadi sumber status nyata |
| FR-090 AC-1..2, AC-5 | `docs/prd` §4.10 (baris 667–676) | Storage dokumen (`KERJAI_DOCUMENT_STORAGE_ROOT`) adalah bagian yang harus ikut dibackup; retention/delete mengikuti OD-20 |
| FR-070 | `docs/prd` §4.8; `docs/08` §7 Wave 1 | Configuration registry R0 **belum diimplementasikan** (task terpisah) → backup config registry baru berupa seam manifest (`TODO`/dependensi) |
| FR-100 AC-1; ARD §10.4 | `docs/prd` §4.11; `docs/ard` (baris 484–488) | Audit events mencakup "backup/restore and system administration" → aksi backup/verifikasi/restore drill wajib dicatat |
| INV-27 | `docs/03-invariants-guardrails.md` §D | Audit append-oriented: actor, action, entity, entity ID, timestamp, before/after, reason, request ID, source; tidak bisa dihapus user biasa |
| INV-28 | `docs/03` §D | Secrets tidak masuk repo/log; backup wajib terenkripsi (ARD §10.3); key/secret tidak boleh muncul di log/diagnostik/audit |
| INV-16 | `docs/03` §B | Zona terkunci (schema inti/auth model/audit retention) tidak diubah; tabel backup baru hanya via Alembic |
| INV-25/26 | `docs/03` §D | Endpoint backup terautentikasi + permission server-side (bukan publik); scope dari session |
| INV-32 | `docs/03` §E | Dependency encryption/tool baru hanya dengan versi pinned + cek lisensi; tanpa `latest` |
| INV-33 | `docs/03` §E | Dilarang klaim RPO/RTO, performa, atau "backup aman 100%" tanpa keputusan PO/benchmark — durasi drill aktual boleh dicatat sebagai hasil pengukuran |
| INV-35 | `docs/03` §E | Pekerjaan via ECC; commit atomik menyebut Task ID + FR/INV |
| OD-08 (OPEN) | `docs/04-open-decisions-register.md` | "Backup RPO/RTO per paket: target per service tier + drill schedule" — memblokir klaim RPO/RTO & jadwal drill → `TODO-DECISION(OD-08)` |
| OD-20 (OPEN) | `docs/04` | "Retensi/deletion data & lokasi backup: retention schedule; legal hold; offsite policy" — memblokir retensi/purge/offsite → `TODO-DECISION(OD-20)` |
| OD-23 (OPEN) | `docs/04`; ADR-013 | Runtime job queue (PostgreSQL-backed dulu vs Valkey/Redis) — menyentuh penjadwalan backup asinkron → `TODO-DECISION(OD-23)`; tidak menambah Valkey/Redis |
| OD-24 (OPEN) | `docs/04` | Versi Python target (image 3.14.11, runner lokal 3.12) — informasional untuk backup/restore |
| Q9 (CONFLICT terbuka) | `docs/ecc/T-20261228-r0-foundation-workspace-auth/00-brief.md` §7; Sitemap §3 | Role **IT Admin** terpisah dari Company Admin/Admin belum diputuskan → permission backup sementara Owner/Admin (skeleton) |
| ARD §12.4 | `docs/ard/KERJAI_ARD_Tech_Stack_v1.1.md` (baris 574–576) | "Daily PostgreSQL and document backups, encrypted off-device copy where permitted, success monitoring, periodic restore drills, documented RPO/RTO per service tier (OD-08), backup before upgrades. A backup never restored is not a proven recovery plan." |
| ARD §9.1 | `docs/ard` (baris 426–428) | Dokumen disimpan di persistent local volume; metadata di PostgreSQL — keduanya cakupan backup |
| ARD §9.2, §9.3 | `docs/ard` (baris 430–446) | PostgreSQL-backed job table first; Valkey/Redis opsional (OD-23) — relevan untuk penjadwalan backup |
| ARD §10.3 | `docs/ard` (baris 470–482) | "Encrypted backups and sensitive document storage"; secrets tidak di repo/log; parameterized SQL |
| ARD §12.2, §15, §18, §19 | `docs/ard` (baris 562, 642–650, 731–747, 751–769) | Checklist "backup before migration"; Phase 0 "backup/restore baseline" & exit "restore tests pass"; keputusan yang harus disetujui PO: (5) data retention, deletion & backup location, (10) RPO/RTO per service tier; Architecture Acceptance "Backup/restore drill passes" |
| PRD §7.1, §7.3, §7.6 | `docs/prd` (baris 1168–1177, 1189–1195, 1210–1215) | Encryption at rest sesuai deployment; backup verification & restore drill; structured logs/metrics (backup) + redaction secrets |
| PRD §8 | `docs/prd` (baris 1235) | Logical entity Platform: **BackupRun** |
| docs/05 §2/§5/§7/§9 | `docs/05-api-conventions.md` | Endpoint `/api/v1`, error envelope, `X-Correlation-ID`, audit untuk aksi sensitif; checklist endpoint baru |
| docs/06 §2 TS-13, §4, §5 | `docs/06-testing-strategy.md` | **TS-13 Backup restore & re-provisioning** (R0 gate): restore terisolasi, integrity, RPO/RTO aktual tercatat; release gate "TS-13 restore teruji"; test negatif permission/tenant |
| Sitemap §2.2, §2.3, §3 | `docs/ux/KERJAI_Sitemap_User_Flow_v1.0.md` (baris 326–329, 346, 364) | Administration → **Backup & Restore**; role **IT Admin** melihat Backup (akses infrastruktur ≠ akses transaksi bisnis) |
| Sitemap §10.2, §10.3 | `docs/ux` (baris 966–998) | Exception "backup failed" masuk exception center (R1); state empty/loading/error/permission wajib |
| docs/08 §6.L, §7 Wave 0–1 | `docs/08-execution-roadmap.md` (baris 273, 289, 293) | `SCR-BACKUP-01` (FR-102; US-072; OD-08; OD-20; R0; catatan "Restore drill (ARD §12.4)"); Wave 0 `phase0-platform` mencakup backup skeleton; urutan Wave 1: … SCR-HEALTH-01 → **SCR-BACKUP-01** → SCR-DASH-01 (skeleton) |
| Repo saat ini | `backend/app/modules/system_health/service.py` (komponen backup `NOT_CONFIGURED`), `backend/app/core/config.py` (`document_storage_root`, tanpa config backup), `infra/compose/docker-compose.dev.yml` (volume `kerjai_pgdata`, `kerjai_documents`), `backend/migrations/versions/0001`–`0008`, `docs/api/openapi-r0.json` 56 path | Titik integrasi & file terdampak |

## 3. Scope

- **In scope (untuk `/ecc-plan` dan implementasi berikutnya):**
  - **Backend modul backup** (`backend/app/modules/backup/`): service use-case backup (buat arsip berisi dump database + direktori dokumen + manifest metadata/checksum; status `BackupRun`), verifikasi backup (checksum/integritas/decrypt) — backup tidak `VERIFIED` sebelum verifikasi lulus (FR-102 AC-6), restore drill ke **environment terisolasi** (direktori/database sementara, bukan menimpa data produksi) yang mencatat durasi aktual + hasil (FR-102 AC-3/AC-4), pembacaan riwayat/last-backup (FR-102 AC-2).
  - **Migration `0009_backup_run`** (Alembic): tabel `backup_run` (logical entity Platform `BackupRun` — PRD §8): id UUID, jenis `BACKUP`/`RESTORE_DRILL`, status (`RUNNING`/`VERIFIED`/`FAILED` — final), started_at/finished_at/duration_ms, size_bytes?, checksum_sha256?, encryption seam (`encryption_status`/`encryption_algorithm` placeholder tanpa nilai rahasia), storage_location/key reference (tanpa secret), verification status/result, error_summary (tanpa secret), result summary JSON ter-masking, actor, request_id, source. Deployment-level (bukan tenant data) → desain scope final di `/ecc-plan` (open question §8).
  - **Encryption seam** (FR-102 AC-1; ARD §10.3): backup wajib terenkripsi sebelum dianggap siap; **algoritma/key management/key recovery TIDAK DITEMUKAN** → config placeholder (`backup_encryption_key`/key file path, `backup_root`) + `TODO-DECISION` sampai PO/ADR memutuskan; tanpa hardcode kunci/secret di repo (INV-28); tanpa dependency baru sebelum pin + cek lisensi (INV-32).
  - **API** (`/api/v1/backup`, docs/05): `GET /backup/runs` (riwayat + status, envelope `{data,meta}`; permission `backup.view`), `GET /backup/status` (last backup + last drill + komponen backup), `POST /backup/runs` (trigger backup dengan `Idempotency-Key`? — command; permission `backup.run`), `POST /backup/restore-drill` (jalankan drill terisolasi; permission `backup.run`/`backup.verify` — final di plan), audit event untuk setiap aksi (INV-27; ARD §10.4).
  - **Scheduler/CLI**: mekanisme penjadwalan backup (FR-102 AC-1 "terjadwal") **TIDAK DITEMUKAN** di stack; OD-23 OPEN → opsi dicatat di §8 (mis. CLI/script + cron/host timer, atau PostgreSQL-backed job table sesuai ARD §9.2); jangan menambah Valkey/Redis.
  - **Integrasi System Health**: komponen `backup` di `modules/system_health/service.py` diubah dari `NOT_CONFIGURED` menjadi status faktual berdasarkan `BackupRun` terakhir (tanpa ambang RPO/RTO karena OD-08 OPEN — definisi status di plan/§8).
  - **UI `SCR-BACKUP-01`** (Administration → Backup & Restore): waktu backup terakhir + status, daftar run (backup & restore drill) dengan durasi/hasil aktual, tombol aksi terotorisasi (jalankan backup/drill), permission-aware, i18n Indonesia, state loading/empty/error/permission (Sitemap §10.3); registry `TANPA MOCKUP`.
  - **Permission**: resource `backup` (`backup.view`, `backup.run`) di registry + seed skeleton Owner/Admin (Q9 IT Admin menunggu PO).
  - **Tests**: unit (arsip/manifest/checksum/verifikasi, enkripsi seam/fail-closed, restore drill terisolasi, redaksi secret), integration (endpoint 401/403, trigger backup idempoten?, status/last run, audit, cross-tenant/scope), TS-13 restore drill (SQLite + temp dir lokal; PostgreSQL via CI bila memungkinkan), Vitest komponen, e2e admin melihat status & menjalankan drill (sesuai izin), docs (OpenAPI, data dictionary, mockups registry, runbook restore/drill di `docs/runbooks/`).
- **Out of scope:**
  - Klaim/penetapan angka RPO/RTO per service tier & jadwal drill (OD-08 OPEN) — hanya mencatat durasi aktual pengukuran.
  - Retensi/purge backup, legal hold, offsite copy policy (OD-20 OPEN) — backup lokal configurable; tanpa purge/offsite.
  - Penjadwalan worker produksi dengan Valkey/Redis (OD-23/ADR-013) dan queue worker R1.
  - Restore in-place produksi yang menimpa data live via API (restore produksi = runbook operator; API/UI hanya status + drill terisolasi).
  - Config registry (FR-070) belum ada — hanya seam manifest; request/approval workflow backup (FR-080/082, R1).
  - Key management service (KMS) — tidak ada di stack; key recovery procedure menunggu keputusan (FR-102 AC-5/TIDAK DITEMUKAN).
  - Notifikasi/exception center backup failed (FR-082 R1; hanya audit/security event/status).
  - Enkripsi storage dokumen (FR-090) — hanya ikut dibackup.
- **Release target:** **R0 Foundation** (`docs/01-context-brief.md` §4; `docs/08` §7 Wave 1; exit R0: restore test).

## 4. Open decisions terdampak

| OD / Topik | Status | Dampak jika OPEN | Default aman sementara |
|---|---|---|---|
| OD-08 RPO/RTO per paket & drill schedule | OPEN | FR-102 AC-1 terjadwal, AC-4, US-072 "RPO/RTO aktual dicatat"; klaim target & jadwal drill | Tanpa angka target/jadwal klaim; catat durasi aktual + timestamp; `TODO-DECISION(OD-08)`; config interval placeholder (tidak diklaim sebagai SLA) |
| OD-20 retensi/deletion & lokasi backup | OPEN | Retensi arsip, purge, legal hold, offsite | Simpan backup lokal di `KERJAI_BACKUP_ROOT` (config); tanpa purge otomatis/offsite; tanpa DELETE; `TODO-DECISION(OD-20)` |
| OD-23 runtime job queue | OPEN | Penjadwalan backup asinkron/worker | Tidak menambah Valkey/Redis; opsi CLI+host timer atau PostgreSQL-backed job (ARD §9.2) — keputusan di §8; `TODO-DECISION(OD-23)` |
| OD-24 Python minor | OPEN | Runner lokal 3.12 vs image 3.14.11 | Kompatibel 3.12+; image tetap 3.14.11 |
| Q9 role IT Admin | OPEN/CONFLICT | Siapa berhak `backup.view/run` | Skeleton Owner/Admin; pemetaan IT Admin menunggu PO |
| Enkripsi backup (algoritma, key storage, key recovery) | **TIDAK DITEMUKAN** | FR-102 AC-1 (dienkripsi), AC-5 (encryption key recovery), US-072 "key recovery procedure diuji", INV-28/ARD §10.3 | Wajib keputusan PO/ADR sebelum implementasi enkripsi; sementara: config placeholder + fail-closed (`backup` tidak boleh dianggap sukses tanpa enkripsi bila key belum dikonfigurasi) — `TODO-DECISION`/Open Question §8 |
| Tooling backup DB (pg_dump vs logical dump/SQLAlchemy) | **TIDAK DITEMUKAN** | Implementasi dump PostgreSQL 18 vs SQLite test; image backend tidak memuat pg_dump | Kandidat opsi di §8; test lokal dapat memakai dump portable SQLite/file + adapter; keputusan di Gate 1/ADR |
| Penjadwalan (scheduler) | **TIDAK DITEMUKAN** | "Backup terjadwal" (FR-102 AC-1) tanpa scheduler di stack | §8 opsi: CLI/script + cron/systemd timer host, atau PostgreSQL job table (ARD §9.2), atau dipanggil manual dulu — tanpa klaim terjadwal sampai diputuskan |
| Scope tenant BackupRun | **TIDAK DITEMUKAN** | Backup bersifat deployment-level; tabel `backup_run` ber-tenant atau platform-level? | §8 opsi; default usulan platform-level (tanpa tenant) + audit menyertakan workspace pemanggil |
| Integrasi status backup ke System Health | — | FR-101 AC-1 komponen backup; tanpa RPO threshold | Status berdasarkan hasil verifikasi run terakhir (VERIFIED/FAILED/NOT_CONFIGURED) tanpa ambang umur/RPO (OD-08); detail di plan |

Catatan: OD-20/OD-21/Q10 dari task Documents tidak diubah perilakunya; backup hanya membaca storage root dokumen. OD-09/OD-11 tidak relevan.

## 5. File/struktur terdampak

Repo saat ini: modul `workspace`, `identity`, `master_data`, `audit`, `documents`, `system_health`; migration `0001`–`0008`; `infra/compose/docker-compose.dev.yml` punya volume `kerjai_pgdata` + `kerjai_documents`; `docs/api/openapi-r0.json` 56 path. Modul backup **belum ada**.

```text
backend/
├── app/modules/backup/
│   ├── __init__.py
│   ├── schemas.py          # BackupRunRead, BackupStatus, RestoreDrillResult, enums status/type
│   ├── models.py           # BackupRun (atau di module lain bila diputuskan platform)
│   ├── repository.py       # list/latest/insert run (scope sesuai keputusan §8)
│   ├── service.py          # create backup, verify, restore drill (isolated), status/last
│   ├── storage.py?         # arsip/checksum/encryption adapter (seam; key/alg TBD)
│   ├── runner.py?          # CLI/entrypoint backup & restore drill (opsional, sesuai tooling)
│   ├── router.py           # /api/v1/backup/*
│   └── permissions.py      # guard backup.view / backup.run
├── app/core/config.py      # backup_root, encryption/key placeholder, schedule placeholder (TODO-DECISION)
├── app/modules/identity/permission_registry.py  # resource "backup" + seed skeleton (Q9)
├── app/modules/system_health/service.py         # komponen backup → status faktual
├── app/main.py
├── migrations/versions/0009_backup_run.py       # tabel backup_run (via Alembic)
├── tests/unit/test_backup_*.py
├── tests/integration/test_backup.py
frontend/
├── app/(workspace)/settings/backup/page.tsx     # SCR-BACKUP-01
├── features/backup/BackupView.tsx
├── lib/{types,i18n,permissions,mocks/handlers}.ts
├── tests/components/BackupView.test.tsx
├── tests/e2e/r0-backup-restore.spec.ts
docs/
├── api/{openapi-r0.json,README.md}
├── data-dictionary/README.md                    # tabel backup_run + status
├── ux/mockups/README.md                         # SCR-BACKUP-01 = TANPA MOCKUP
├── runbooks/…                                   # restore/backup drill runbook (dokumen prosedur)
├── adr/…                                        # ADR bila PO memutuskan enkripsi/key/tooling (wajib bila keputusan teknis material)
infra/
├── compose/docker-compose.dev.yml               # volume backup root (tanpa offsite)
└── backup/ (scripts?)                           # ARD §14 struktur repo (scripts/backup/)
```

Tanpa dependency baru sampai keputusan enkripsi/tooling (INV-32). Registry screen: `SCR-BACKUP-01` (FR-102; US-072; OD-08/OD-20; R0; "Restore drill (ARD §12.4)") — `docs/08` §6.L.

## 6. Acceptance criteria (dari PRD, diringkas + ID)

**FR-102 — Backup and restore** (`docs/prd` §4.11)
1. Backup terjadwal dan dienkripsi (FR-102 AC-1; ARD §12.4/§10.3) → penjadwalan mengikuti keputusan §8 (TODO-DECISION OD-23/OD-08); enkripsi wajib + seam sampai keputusan key/algorithm; backup tanpa enkripsi tidak boleh ditandai berhasil.
2. Admin dapat melihat waktu backup terakhir dan status (FR-102 AC-2) → API + UI `SCR-BACKUP-01`: `last_backup_at`, status (`VERIFIED`/`FAILED`/`NOT_CONFIGURED`/`RUNNING`), daftar run.
3. Restore diuji pada environment terisolasi (FR-102 AC-3; US-072; TS-13) → restore drill ke direktori/database sementara (bukan data live), tidak mengubah data produksi; test/run.
4. Restore drill mencatat durasi dan hasil (FR-102 AC-4; US-072) → `backup_run` tipe `RESTORE_DRILL` merekam `started_at`, `finished_at`, `duration_ms` aktual, `status`/hasil; ditampilkan di UI/API.
5. Dokumen, database, config registry, dan encryption key recovery direncanakan (FR-102 AC-5) → arsip backup mencakup DB + direktori dokumen + manifest (seam entri config registry — FR-070 belum ada); **key recovery procedure** didokumentasikan/diuji setelah keputusan enkripsi (TODO/TIDAK DITEMUKAN).
6. Backup tidak dianggap berhasil sampai verification lulus (FR-102 AC-6) → status `RUNNING`→`VERIFIED` hanya setelah verifikasi checksum/integritas/decrypt lulus; gagal → `FAILED` + error ter-redaksi; test negatif verifikasi gagal.

**Kriteria proses/fondasi (AGENTS §6; docs/06 §4):**
7. Permission/tenant test endpoint backup: 401 tanpa sesi; 403 tanpa `backup.view`/`backup.run` (INV-25/26; TS-01); tambah test negatif.
8. Audit event untuk backup/verify/restore drill (FR-100 AC-1; INV-27; ARD §10.4) + mask secret di log/error.
9. Test TS-13 (R0 gate): backup → verifikasi → restore drill terisolasi → integrity checks lulus → durasi & hasil tercatat; tanpa klaim RPO/RTO target.
10. Migration `0009_backup_run` naik/turun bersih; tanpa tabel di luar migration (AGENTS §7; INV-16 aman).
11. OpenAPI + data dictionary + runbook + mockups registry diperbarui; business rule menyitir ID sumber.
12. `/ecc-review` APPROVE; `/ecc-laporan` selesai + lessons (INV-35).

## 7. Risiko & ketergantungan

- **Enkripsi & key recovery TIDAK DITEMUKAN:** AC-1 & AC-5 wajib; tanpa keputusan algoritma/key storage/recovery, implementasi tidak boleh mengarang skema kripto (AGENTS §4; INV-28; kemungkinan perlu ADR). Ini risiko utama/blocker bagian backup terenkripsi.
- **Tooling PostgreSQL:** produksi PostgreSQL 18.7; image backend saat ini `python:3.14.11-slim-trixie` tanpa `pg_dump`; test lokal SQLite. Butuh keputusan tooling/adapter dan CI PG.
- **Penjadwalan:** tidak ada scheduler di stack; OD-23 OPEN; ARD §9.2 menyarankan PostgreSQL-backed job table dulu; jangan tambah Valkey/Redis.
- **OD-08/OD-20 OPEN:** tanpa angka RPO/RTO, retensi/purge, offsite — jangan buat klaim; config placeholder.
- **Restore drill di environment terisolasi:** Docker daemon lokal tidak aktif (task sebelumnya) → verifikasi lokal kemungkinan SQLite + direktori temp; PostgreSQL drill nyata di CI/ops; risiko bukti TS-13 parsial seperti task sebelumnya → catat deviasi.
- **Ketergantungan FR-070 config registry:** belum ada; backup config registry hanya seam/dependensi task R0 lain.
- **Integrasi System Health:** ubah komponen `backup` dari `NOT_CONFIGURED` → status faktual; pastikan tidak melanggar kontrak health (test update) dan tanpa ambang RPO.
- **Keamanan arsip:** arsip berisi DB (kredensial/hash) + dokumen sensitif; path akses harus non-publik, nama file/URL tidak membocorkan, permission ketat, log ter-redaksi (INV-28; INV-29 semangat).
- **Q9:** role IT Admin belum ada; skeleton Owner/Admin; jangan menambah role baru tanpa PO.
- **Ukuran task cukup besar:** backup + enkripsi + restore drill + UI + health + docs; `/ecc-plan` disarankan Lane Suci (migration/backup core/drill/API) lalu Lane Aman (UI/e2e/docs).

## 8. Open questions

| Pertanyaan | Opsi | Rekomendasi | Dampak |
|---|---|---|---|
| Enkripsi backup: algoritma, manajemen kunci, dan prosedur key recovery (FR-102 AC-1/AC-5; ARD §10.3; TIDAK DITEMUKAN) | (a) AEAD std/`cryptography` (mis. AES-256-GCM via library pinned, lisensi dicek) + key file di luar backup dir, key recovery = salinan key terpisah terdokumentasi/teruji; (b) enkripsi via CLI (openssl/gpg/age) + key offline; (c) tunda enkripsi (backup plaintext) → **melanggar AC-1** | **(a) atau (b) perlu keputusan PO/ADR**; jangan implementasi tanpa keputusan; bila PO belum memutuskan → tandai bagian enkripsi/key recovery `BLOCKED`/`TODO-DECISION`; R0 hanya seam + fail-closed | Menentukan dependency (INV-32), config key, format `backup_run`, prosedur recovery + test key recovery (US-072) |
| Tooling backup database: `pg_dump` (client PG 18) vs logical dump SQLAlchemy vs snapshot file (dev SQLite) | (a) `pg_dump` untuk PG + adapter dump portable untuk SQLite test (image backend perlu pg_dump pinned / container backup); (b) dump logical via SQLAlchemy/JSON; (c) copy file DB (tidak aman untuk PG live) | (a) — paling sesuai PostgreSQL 18 & ARD §12.4; perlu menambah tool/client ke image (cek versi/lisensi) atau service backup; test lokal SQLite pakai adapter | Format arsip, ukuran, kompatibilitas restore, image Docker/CI |
| Penjadwalan backup (AC-1 "terjadwal"; scheduler TIDAK DITEMUKAN; OD-23/OD-08) | (a) CLI/script + cron/systemd timer host (dokumentasi runbook); (b) PostgreSQL-backed job table + worker loop (ARD §9.2); (c) manual dulu via UI/CLI, jadwal ditunda | (b) selaras ARD §9.2/23; atau (a) untuk R0 bila watermark kecil; **jangan** tambah Valkey/Redis; jadwal/interval = config placeholder (`TODO-DECISION(OD-08/OD-23)`) | Endpoint trigger vs worker, audit, test, resources |
| Lokasi & retensi backup (OD-20 OPEN; off-device copy ARD §12.4 "where permitted") | (a) lokal `KERJAI_BACKUP_ROOT` config, tanpa purge/offsite di R0; (b) tambah retensi N terakhir; (c) offsite | (a) + `TODO-DECISION(OD-20)`; tanpa klaim offsite; config path divalidasi non-publik | Config, compose volume, privasi, disk |
| Scope data `backup_run`: deployment-level (tanpa tenant) vs workspace/company | (a) platform-level (col nullable/none) + audit memuat workspace pemanggil; (b) per workspace | (a) — backup DB/storage bersifat instance-level (seperti system health) | Schema, query, permission, test |
| Definisi status komponen `backup` di System Health tanpa RPO (OD-08) | (a) `OK` bila run terakhir `VERIFIED`, `DEGRADED` bila run terakhir `FAILED`/belum ada backup terverifikasi, `NOT_CONFIGURED` bila belum ada konfigurasi; (b) tetap `NOT_CONFIGURED` sampai OD-08 diputuskan | (a) tanpa ambang waktu/RPO; jangan klaim "stale" berbasis angka | Perubahan `system_health/service.py` + test |
| `backup` manifest & config registry (FR-102 AC-5; FR-070 belum ada) | (a) sertakan entri manifest `config_registry: not_present` + seam saat FR-070 hadir; (b) tunggu FR-070 | (a) — transparan, tidak mengklaim backup config yang belum ada | Isi manifest, test, dokumentasi |
| Aksi restore di UI/API: hanya drill atau juga restore in-place? | (a) UI/API hanya trigger backup + restore **drill terisolasi**; restore in-place produksi = runbook operator CLI (tidak diekspos API); (b) API restore in-place terotorisasi | (a) — mengurangi risiko destruktif; sesuai AC-3 "environment terisolasi" | Endpoint, permission, runbook, test |
| Permission & role: resource `backup` (`backup.view`, `backup.run`) | (a) Owner/Admin skeleton (Q9); (b) role baru IT Admin sekarang | (a) — Q9 belum diputuskan; jangan buat role baru | Registry, nav, test RBAC |

## 9. Status kesiapan

`READY untuk /ecc-plan` — dengan syarat eksplisit:

1. **Keputusan PO/ADR diperlukan sebelum `/ecc-execute`** untuk: enkripsi backup + manajemen kunci + prosedur key recovery (FR-102 AC-1/AC-5; TIDAK DITEMUKAN), tooling backup PostgreSQL, mekanisme penjadwalan (OD-23), lokasi/retensi/offsite (OD-20), RPO/RTO & jadwal drill (OD-08). Bagian terkait wajib dibahas di `/ecc-plan` sebagai opsi + rekomendasi; agent tidak mengarang keputusan (INV-31; AGENTS §4). Bila PO tidak memutuskan enkripsi/key recovery → bagian backup terenkripsi `BLOCKED`.
2. Default aman sementara: backup lokal via config path, tanpa purge/offsite; status `BackupRun` dan durasi aktual dicatat tanpa klaim RPO/RTO; `backup` health status faktual tanpa ambang RPO; permission `backup.*` Owner/Admin (Q9); seam manifest config registry; restore in-place = runbook (bukan API).
3. `/ecc-plan` disarankan memecah Lane Suci (migration `0009` → backup/verify core + enkripsi seam → restore drill terisolasi → API + health integration) lalu Lane Aman (UI `SCR-BACKUP-01`, e2e, runbook/OpenAPI/data dictionary).
4. Risiko deviasi lokal: Docker daemon tidak aktif; test restore drill lokal kemungkinan SQLite + temp dir, PostgreSQL drill nyata di CI/ops (dicatat seperti task sebelumnya).
