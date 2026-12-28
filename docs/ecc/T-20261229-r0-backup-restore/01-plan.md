# Implementation Plan — T-20261229-r0-backup-restore

| Field | Nilai |
|---|---|
| Task ID | T-20261229-r0-backup-restore |
| Tanggal | 29 Desember 2026 |
| Brief | docs/ecc/T-20261229-r0-backup-restore/00-brief.md |
| Stage | PLAN (Gate 1) |
| Status | DISETUJUI — Gate 1 ACC; Gate 2: SETUJU MERGE + OQ1 = Opsi (a) (29 Des 2026); **S-6 DONE** (lihat §16) |

## 1. Ringkasan pendekatan

Modul `backup` dibangun backend-first: migration `0009_backup_run` → core backup (arsip DB + direktori dokumen + manifest `config_registry` seam, checksum, **fail-closed encryption guard**) → verifikasi + restore drill **terisolasi** (direktori/database sementara, tidak menyentuh data live) → API `/api/v1/backup` + audit (FR-100/INV-27) → integrasi komponen `backup` di System Health. **Enkripsi backup wajib (FR-102 AC-1) tetapi algoritma/key management/key recovery TIDAK DITEMUKAN di dokumen** — implementasi enkripsi adalah step terpisah **S-6 (BLOCKED, `TODO-DECISION`)** yang hanya dieksekusi bila user/PO memilih opsi rekomendasi di Gate 1; tanpa keputusan itu, setiap run backup berakhir `FAILED` dengan alasan ter-redaksi (tidak ada backup plaintext yang ditandai berhasil — fail-closed, AC-6/AC-1). UI `SCR-BACKUP-01` di Lane Aman setelah SP-1. Tanpa dependency baru sampai S-6 disetujui (INV-32). Tanpa angka RPO/RTO/klaim (OD-08; INV-33). Tanpa Valkey/Redis (OD-23; ADR-013). Tanpa purge/offsite (OD-20). Restore in-place produksi = runbook operator (bukan API) — keputusan OQ8.

**Aturan lane:** Lane Suci serial (S-1..S-5 + S-6 kondisional/BLOCKED); Lane Aman paralel setelah SP-1 (A-1..A-3); 1 step = 1 commit (Task ID + FR/INV); step gagal test = tidak commit.

## 2. Step plan — Lane Suci (Serial)

| # | Step (task atomik) | File | Test/bukti | Perintah verifikasi | Status |
|---|---|---|---|---|---|
| S-1 | **Registry + config + migration 0009**: resource `backup` (`backup.view`, `backup.run`; skeleton Owner/Admin — **Q9**); config placeholder: `backup_root` (default `./data/backups`), `backup_encryption_key_path` (default kosong), `backup_encryption_algorithm` (default `none` → fail-closed), tanpa jadwal kode (runbook/cron — **OD-08/OD-23**); migration `0009_backup_run`: tabel `backup_run` — id, kind (`BACKUP`/`RESTORE_DRILL`), status (`RUNNING`/`VERIFIED`/`FAILED`), started_at/finished_at/duration_ms, size_bytes, checksum_sha256, encryption_status (`NONE`/`ENCRYPTED`), encryption_algorithm?, storage_location (path relatif `backup_root`, bukan secret), verification_status (`PENDING`/`PASSED`/`FAILED`), verification_detail (ter-redaksi), error_summary (ter-redaksi), result_summary JSON (ter-redaksi), workspace_id?/company_id? (**deployment-level direkomendasikan — OQ5, `TODO-DECISION`**), actor_user_id?, request_id?, source, timestamps (INV-01); compose volume `kerjai_backups` | `backend/app/modules/identity/permission_registry.py`, `backend/app/core/config.py`, `backend/migrations/versions/0009_backup_run.py`, `backend/tests/unit/test_permission_registry.py` (perluasan), `backend/tests/integration/test_migration_schema.py` (perluasan), `infra/compose/docker-compose.dev.yml` | `pytest tests/unit -q`; `alembic upgrade head → downgrade base → upgrade head`; migration smoke cek tabel `backup_run`; `docker compose config --quiet` | `pytest -o addopts="" -q`, `alembic upgrade head`, `alembic downgrade base` | READY · `TODO-DECISION(Q9, OD-08/OD-23 schedule, OQ5 scope)` |
| S-2 | **Backup core service**: `models.py`/`schemas.py`/`repository.py` (list/latest/insert, filter kind/status); `archive.py` — `BackupSource` protocol + `SqliteFileBackupSource` (file copy — dev/test) + `PostgresDumpBackupSource` (subprocess `pg_dump` custom format; gagal ter-redaksi bila binary/tidak didukung — **OQ2 tooling, keputusan Gate 1**); arsip = manifest JSON (`created_at`, `app_version`, `alembic_head`, daftar file dokumen + checksum, `config_registry: "not_present"` — **FR-070 seam**) + DB dump + file dokumen, checksum SHA-256 arsip; **fail-closed encryption guard**: bila `backup_encryption_algorithm` == `none` atau key path kosong → run `FAILED` + `error_summary` ter-redaksi "encryption not configured (TODO-DECISION)"; arsip mentah disimpan untuk inspeksi operator; **tanpa** status `VERIFIED` | `backend/app/modules/backup/{__init__,models,schemas,repository,archive,service}.py`, `backend/tests/unit/test_backup_archive.py`, `backend/tests/integration/test_backup_service.py` | Unit: manifest lengkap + checksum arsip; source sqlite menyalin file; postgres source gagal ter-redaksi bila `pg_dump` tidak ada (skip bila ada); **fail-closed: run `FAILED`, `encryption_status=NONE`, tidak pernah `VERIFIED`**; tidak ada secret di error/manifest | `pytest tests/unit -q`, `pytest tests/integration/test_backup_service.py -q`, `ruff check .`, `mypy app` | READY · `TODO-DECISION(OQ2 tooling)` |
| S-3 | **Verifikasi + restore drill service (terisolasi)**: `verify(archive)` — cek checksum arsip, manifest parse, daftar entry lengkap; status `VERIFIED` hanya setelah verifikasi lulus (FR-102 AC-6); `restore_drill(archive)` — ekstrak ke direktori **temp** + restore DB ke **database sementara terisolasi** (SQLite file temp; PostgreSQL bila tersedia di CI) + integrity checks (dokumen ter-restore & terbaca; jumlah/match manifest) + catat `duration_ms` aktual, status PASSED/FAILED + hasil (US-072; FR-102 AC-3/AC-4; TS-13); **prasyarat**: arsip harus berasal dari run `VERIFIED` + `ENCRYPTED` (R0: karena S-6 BLOCKED → drill mengembalikan `FAILED`/`NOT_CONFIGURED` dengan alasan ter-redaksi "no verified encrypted backup (encryption pending — TODO-DECISION)") | `backend/app/modules/backup/{verify,drill}.py` (atau extend service.py), `backend/tests/unit/test_backup_verify_drill.py`, `backend/tests/integration/test_backup_drill.py` | Unit: verify lulus/gagal (checksum/manifest rusak); drill happy path dengan arsip fixture terenkripsi-sintetis (unit) → PASSED + durasi tercatat; drill tanpa verified encrypted backup → `FAILED` ter-redaksi; tidak menulis ke data live. Integration: endpoint drill (S-4) mengembalikan hasil yang sama | `pytest tests/unit -q`, `pytest tests/integration/test_backup_drill.py -q` | READY · `BLOCKED` bagian drill produksi sampai S-6 |
| S-4 | **API `/api/v1/backup` + audit**: `GET /backup/status` (`backup.view`) → last backup (waktu/status/verification) + last drill + komponen status; `GET /backup/runs` (`backup.view`) → `{data,meta}` filter kind/status; `POST /backup/runs` (`backup.run`; header `Idempotency-Key` wajib — INV-06) → jalankan backup; `POST /backup/restore-drill` (`backup.run`; `Idempotency-Key`) → jalankan drill; audit event: `backup` (created/verified/failed), `restore_drill` (started/result) entity `backup_run` — FR-100 AC-1/INV-27/ARD §10.4; error ter-redaksi (INV-28) | `backend/app/modules/backup/router.py`, `backend/app/main.py`, `backend/tests/integration/test_backup_api.py` | Integration: 401 tanpa sesi; 403 tanpa `backup.view`/`backup.run`; 403 view-only untuk trigger; 422/409 tanpa/duplikat `Idempotency-Key`; trigger → run `FAILED` fail-closed (alasan ter-redaksi); status/runs konsisten; audit event tercatat; cross-workspace tidak bocor (scope sesuai OQ5) | `pytest tests/integration/test_backup_api.py -q`, `ruff check .`, `mypy app` | READY |
| S-5 | **System Health integration + docs**: komponen `backup` dari `NOT_CONFIGURED` → status faktual: `VERIFIED` terakhir → `OK`; `FAILED` terakhir → `DEGRADED`; belum ada run → `NOT_CONFIGURED` (tanpa ambang RPO — **OD-08**); OpenAPI snapshot regenerasi; `docs/api/README.md`; `docs/data-dictionary/README.md` (tabel `backup_run` + status); `docs/runbooks/backup-restore.md` (prosedur backup harian + restore drill + **contoh cron host** — dokumentasi, tanpa klaim RPO/RTO; **OD-08/OD-23**); `docs/ux/mockups/README.md` (`SCR-BACKUP-01` = TANPA MOCKUP); `docs/api/openapi-r0.json` | `backend/app/modules/system_health/service.py`, `backend/tests/{unit/integration}*` (perluasan), `docs/*` | System health unit/integration test diperbarui (backup OK/DEGRADED); OpenAPI berisi path backup; snapshot diregenerasi | `pytest -o addopts="" -q`, `ruff check .`, `mypy app` | READY |
| S-6 | **ENCRYPTED BACKUP + KEY RECOVERY — DONE (OQ1 Opsi (a); ADR-014; §16; riwayat Gate 1: `BLOCKED`)**: implementasi enkripsi arsip **AES-256-GCM** via `cryptography` (pinned exact; lisensi Apache-2.0/BSD-3 — verifikasi saat execute), key file di luar `backup_root` (env `KERJAI_BACKUP_ENCRYPTION_KEY_PATH`), `encryption_status=ENCRYPTED` + algorithm; arsip plaintext tidak pernah ditandai `VERIFIED`; **key recovery procedure** didokumentasikan di runbook + diuji (restore dengan key file terpisah; US-072; FR-102 AC-5); hanya dieksekusi bila Gate 1 menyetujui opsi (a); opsi (b) CLI openssl/gpg/age atau (c) tunda → tetap `BLOCKED` dan seluruh run backup tetap `FAILED` fail-closed | `backend/app/modules/backup/{crypto,service}.py`, `backend/app/core/config.py`, `requirements.txt`, `docs/runbooks/backup-restore.md`, tests | Conditional (bila disetujui): unit encrypt/decrypt roundtrip + key salah gagal; integration backup → `VERIFIED` + `ENCRYPTED`; drill → `PASSED`; recovery runbook test (restore dengan key file salinan) | `pytest -o addopts="" -q`, `pip-audit` | **DONE — OQ1 Opsi (a) diputuskan Gate 2; lihat §15–§16** |

**Sync point SP-1** setelah S-1..S-5 (S-6 kondisional). Lane Aman hanya setelah SP-1.

## 3. Step plan — Lane Aman (Paralel, setelah SP-1)

| # | Step (task atomik) | File | Test/bukti | Perintah verifikasi | Status |
|---|---|---|---|---|---|
| A-1 | **Kontrak frontend + MSW**: types `BackupRun`, `BackupStatus`; i18n `backup.*` + `nav.backup`; nav item `{href:"/settings/backup", labelKey:"nav.backup", permission:"backup.view"}`; MSW handlers status/runs/trigger/drill (payload sesuai kontrak, termasuk kasus FAILED fail-closed) | `frontend/lib/{types,i18n,permissions}.ts`, `frontend/lib/mocks/handlers.ts`, `frontend/tests/lib/{mocks-contract,i18n-permissions}.test.ts` (perluasan) | Vitest kontrak + nav; `eslint`/`tsc` | `npm run lint && npm run typecheck && npx vitest run` | READY |
| A-2 | **UI SCR-BACKUP-01**: `app/(workspace)/settings/backup/page.tsx` + `features/backup/BackupView.tsx` — kartu status (last backup/drill), tabel run (kind/status/started/duration/verification/encryption), tombol "Jalankan Backup" & "Jalankan Restore Drill" (`backup.run`, konfirmasi + `Idempotency-Key`), state loading/empty/error/permission (tanpa memanggil API bila tanpa `backup.view` — pola F#13); i18n penuh; tanpa logika backup di client | `frontend/app/(workspace)/settings/backup/page.tsx`, `frontend/features/backup/BackupView.tsx`, `frontend/tests/components/BackupView.test.tsx` | Vitest: owner perms → status + tabel + tombol; tanpa `backup.view` → state permission; error/empty; `next build` | `npm run lint && npm run typecheck && npx vitest run && npm run build` | READY |
| A-3 | **E2E**: `tests/e2e/r0-backup-restore.spec.ts` — bootstrap (toleran 409) → admin login → nav "Backup & Restore" → status page render → klik "Jalankan Backup" → run muncul dengan status **fail-closed sesuai konfigurasi e2e** (`FAILED` + alasan ter-redaksi "encryption not configured" bila S-6 belum disetujui; `VERIFIED`/`ENCRYPTED` bila S-6 disetujui) → drill sesuai prasyarat; role tanpa `backup.run` → 403 API + tombol tersembunyi | `frontend/tests/e2e/r0-backup-restore.spec.ts` | `npx playwright test` → lulus | `npx playwright test --reporter=line` | READY (assertion mengikuti hasil keputusan S-6 di Gate 1) |

## 4. Kontrak interface (draft; final via OpenAPI snapshot)

### 4.1 Endpoint (`/api/v1/backup`; docs/05)

```text
GET  /api/v1/backup/status               permission: backup.view   → last backup + last drill + komponen status
GET  /api/v1/backup/runs                 permission: backup.view   ?kind=&status=&page=&page_size= → {data,meta}
POST /api/v1/backup/runs                 permission: backup.run    header: Idempotency-Key (wajib — INV-06)
POST /api/v1/backup/restore-drill        permission: backup.run    header: Idempotency-Key (wajib)
```

Tanpa endpoint DELETE/restore in-place (OQ8 — runbook operator). Deployment-level (OQ5 — direkomendasikan; `TODO-DECISION`). Error: `401`, `403`, `409 IDEMPOTENCY_CONFLICT`, `422`, `413 PAYLOAD_TOO_LARGE` (middleware), `500` generik; tanpa bocor internal.

### 4.2 Skema (representatif)

```ts
type BackupKind = "BACKUP" | "RESTORE_DRILL";
type BackupRunStatus = "RUNNING" | "VERIFIED" | "FAILED";
type VerificationStatus = "PENDING" | "PASSED" | "FAILED";
type EncryptionStatus = "NONE" | "ENCRYPTED";   // NONE → run tidak pernah VERIFIED (fail-closed)

type BackupRun = {
  id: string;
  kind: BackupKind;
  status: BackupRunStatus;
  started_at: string;
  finished_at: string | null;
  duration_ms: number | null;          // durasi aktual (US-072; bukan target RPO/RTO)
  size_bytes: number | null;
  checksum_sha256: string | null;
  encryption_status: EncryptionStatus;
  encryption_algorithm: string | null;
  verification_status: VerificationStatus;
  verification_detail: string | null;  // ter-redaksi
  error_summary: string | null;        // ter-redaksi
  result_summary: Record<string, unknown> | null;  // ter-redaksi
  created_at: string; updated_at: string;
};

type BackupStatus = {
  last_backup: BackupRun | null;
  last_restore_drill: BackupRun | null;
  backup_component_status: "OK" | "DEGRADED" | "NOT_CONFIGURED";  // tanpa ambang RPO (OD-08)
};
```

### 4.3 Service signatures (representatif)

```python
# modules/backup/archive.py
class BackupSource(Protocol):
    def dump(self, out_dir: Path) -> Path: ...
class SqliteFileBackupSource: ...      # dev/test (file copy)
class PostgresDumpBackupSource: ...    # subprocess pg_dump (OQ2; gagal ter-redaksi bila tidak tersedia)

def build_archive(db, *, backup_root: Path, docs_root: Path) -> tuple[Path, str, int]
    # manifest + db dump + docs → tar archive; return (path, checksum, size)

# modules/backup/service.py
def run_backup(db, scope, *, idempotency_key: str) -> BackupRun      # fail-closed encryption guard
def run_restore_drill(db, scope, *, idempotency_key: str) -> BackupRun  # hanya arsip VERIFIED+ENCRYPTED
def get_status(db) -> BackupStatus
def list_runs(db, *, kind, status, page, page_size) -> tuple[list[BackupRun], int]

# modules/backup/crypto.py (S-6 — BLOCKED/TODO-DECISION)
def encrypt_file(src: Path, key_path: Path) -> Path
def decrypt_file(src: Path, key_path: Path, out_dir: Path) -> Path
```

## 5. API & data plan

- **Migration `0009_backup_run`**: satu tabel baru; naik/turun tervalidasi; `downgrade` drop table. Tidak menyentuh tabel inti (INV-16).
- **Kontrak berdampak:** +3–4 path (`/api/v1/backup/*`) → OpenAPI 56 → ±59–60 path.
- **Rollback:** git revert per commit + `alembic downgrade -1`.

## 6. Mapping test → TS-xx (docs/06)

| TS | Suite | Dipenuhi |
|---|---|---|
| TS-13 | Backup restore & re-provisioning (R0 **gate**) | S-2/S-3/S-4: arsip + verifikasi + restore drill terisolasi (SQLite/temp lokal; PostgreSQL via CI) + durasi/hasil aktual tercatat; **catatan**: penuh hanya setelah S-6 enkripsi disetujui — residual dicatat |
| TS-01 | Tenant isolation & RBAC | 401/403 per endpoint; permission `backup.*` |
| TS-02..TS-12 | R1/R2/R3 | Tidak berlaku |
| TS-14 | Benchmark | Tidak berlaku — tanpa klaim performa/kapasitas (INV-33) |

## 7. Invarian yang dijaga (docs/03)

| INV | Cara dijaga/test |
|---|---|
| INV-01 | `backup_run` membawa timestamps, actor, request_id, source, status |
| INV-06 | Trigger backup/drill wajib `Idempotency-Key` (header); duplikat → 409/replay |
| INV-11 | Status run hanya via service state machine (RUNNING→VERIFIED/FAILED); tanpa PATCH status generik |
| INV-25/26 | Endpoint terautentikasi + guard `backup.*`; test 401/403 |
| INV-27 | Audit `backup`/`restore_drill` (created/verified/failed/result) commit bersama; append-only |
| INV-28 | Tanpa secret di log/error/manifest; enkripsi wajib sebelum VERIFIED; error ter-redaksi |
| INV-32 | Tanpa dependency baru (S-1..S-5); `cryptography` hanya bila S-6 disetujui — pinned + lisensi diverifikasi saat execute |
| INV-33 | Tanpa klaim RPO/RTO/performa; durasi drill = hasil aktual terukur |
| INV-16 | Hanya tabel `backup_run` baru via migration; tanpa sentuh tabel inti/auth/audit retention |
| INV-35 | ECC penuh; commit atomik menyebut Task ID + FR/INV |

## 8. TODO-DECISION — yang sengaja TIDAK diimplementasikan / BLOCKED (OD/Q OPEN)

| OQ / OD | Default aman dipakai | Lokasi |
|---|---|---|
| **OQ1 enkripsi + key management + key recovery** (FR-102 AC-1/AC-5) | **DIPUTUSKAN Gate 2 = Opsi (a)** (ADR-014): AES-256-GCM `cryptography==51.0.1` + key file di luar `backup_root` + key recovery salinan key; S-6 DONE (§16); default `none`/key invalid tetap fail-closed | `crypto.py`, `service.py`, `config.py` |
| OQ2 tooling backup DB | `SqliteFileBackupSource` (dev/test) + `PostgresDumpBackupSource` (subprocess `pg_dump`, gagal ter-redaksi bila tidak tersedia) — finalisasi di Gate 1 | `archive.py` |
| OQ3 penjadwalan (FR-102 AC-1 "terjadwal") | Tanpa scheduler di kode; runbook cron host (`docs/runbooks/`) — `TODO-DECISION(OD-08/OD-23)`; trigger manual via API/UI | runbook; config placeholder |
| OQ4 lokasi & retensi backup (OD-20) | `backup_root` config; tanpa purge/offsite/legal-hold | `config.py` |
| OQ5 scope `backup_run` | Rekomendasi **deployment-level** (workspace/company nullable) — perlu persetujuan Gate 1 | migration 0009 |
| OQ6 status health backup tanpa RPO (OD-08) | VERIFIED+ENCRYPTED→OK; FAILED/other→DEGRADED; belum ada run→NOT_CONFIGURED (tanpa ambang waktu) | `system_health/service.py` |
| OQ7 manifest config registry (FR-070 belum ada) | `config_registry: "not_present"` di manifest | `archive.py` |
| OQ8 restore in-place | Tidak lewat API; runbook operator | runbook |
| OQ9 permission | `backup.view/run` Owner/Admin skeleton (Q9) | `permission_registry.py` |

## 9. Blast radius & rollback

- **Terdampak:** modul `backup` baru, `permission_registry`, `core/config`, migration `0009`, compose volume `kerjai_backups`, `system_health` (komponen backup), OpenAPI/docs, frontend nav+halaman. Modul lain tidak berubah (INV-16).
- **Skenario kegagalan:** (1) redaksi bocor di error/manifest → test gagal → tidak commit; (2) `pg_dump` gagal → run `FAILED` ter-redaksi (tidak crash); (3) race trigger idempotency → 409/replay; (4) backup_root tidak writable → run `FAILED`; (5) scope tumbuh (retensi/offsite/restore API) → kembali `/ecc-prep`.
- **Rollback:** git revert per commit + `alembic downgrade -1`; arsip di volume terpisah tidak dihapus oleh rollback kode.

## 10. Gate 1 checklist

- [x] Sitasi FR/US/INV/OD/ADR lengkap (brief §2; plan §2/§6/§7/§8)
- [x] OD ditandai TODO-DECISION, bukan diputuskan (§8; INV-31) — OQ1/OQ2/OQ3/OQ5/OQ6/OQ9 membutuhkan keputusan Gate 1
- [x] Dependency: **S-1..S-5 tanpa dependency baru** (stdlib + SQLAlchemy existing); **S-6 menambah `cryptography` (pinned) hanya bila disetujui** — lisensi Apache-2.0/BSD-3 akan diverifikasi saat execute (INV-32)
- [x] Tidak menyentuh zona terkunci (INV-16) — tabel `backup_run` baru saja
- [x] Mapping TS-xx lengkap (§6; TS-13 gate R0 — residual terdokumentasi)
- [x] Rollback terdefinisi (§9)
- [x] Tidak ada scope di luar brief (§2/§3 hanya brief §3 In scope)
- [x] **Persetujuan eksplisit user/PO atas plan ini + keputusan OQ1–OQ9 (Gate 1) — DISETUJUI** (riwayat Gate 1: S-6 BLOCKED menunggu OQ1; OQ1 diputuskan Gate 2 → Opsi (a), §15–§16)

## 11. Execution Log (diisi saat /ecc-execute)

| Step | Status | File berubah | Test + hasil | Catatan/deviasi |
|---|---|---|---|---|
| S-1 | DONE | `backend/app/modules/identity/permission_registry.py` (+resource `backup`, `backup.view/run` skeleton; EXTRA_RESOURCE_ACTIONS), `backend/app/core/config.py` (backup_root/encryption placeholders), `backend/migrations/versions/0009_backup_run.py`, `backend/tests/unit/test_permission_registry.py`, `backend/tests/integration/test_migration_schema.py`, `infra/compose/docker-compose.dev.yml` (volume `kerjai_backups`), `.env.example` | `pytest tests/unit/test_permission_registry.py tests/integration/test_migration_schema.py -o addopts="" -q` → 5 passed; `ruff` OK; `mypy` OK; `alembic upgrade head → downgrade base → upgrade head` OK (termasuk 0009); `docker compose config --quiet` OK | `TODO-DECISION(Q9)` skeleton Owner/Admin; config placeholder OQ1/OD-08/OD-20; migration deployment-level (workspace/company nullable — OQ5) |
| S-2 | DONE | `backend/app/modules/backup/{__init__,models,schemas,repository,archive,service}.py`, `backend/app/models_registry.py`, `backend/tests/unit/test_backup_archive.py`, `backend/tests/integration/test_backup_service.py` | `pytest tests/unit/test_backup_archive.py tests/integration/test_backup_service.py -o addopts="" -q` → 6 passed; `ruff` OK; `mypy` OK | Arsip tar.gz (manifest + DB dump + dokumen + checksum; `config_registry: not_present` seam); `SqliteFileBackupSource`/`PostgresDumpBackupSource` (fail-safe tanpa `pg_dump`); fail-closed encryption guard → run `FAILED` `NONE` + alasan ter-redaksi (tidak pernah `VERIFIED`); idempotency key replay; audit `backup`; tanpa dependency baru |
| S-3 | DONE | `backend/app/modules/backup/{verify,drill,service}.py`, `backend/tests/unit/test_backup_verify_drill.py`, `backend/tests/integration/test_backup_drill.py` | `pytest ...` → 5 passed (verify/drill unit+integration); `ruff` OK; `mypy` OK | Verifikasi checksum/manifest/dokumen (AC-6); restore drill terisolasi (temp dir, `filter="data"`, path traversal ditolak, data live tidak tersentuh) + durasi aktual; fail-closed bila belum ada backup `VERIFIED`+`ENCRYPTED` (OQ1); test sintetis drill happy path |
| S-4 | DONE | `backend/app/modules/backup/router.py`, `backend/app/main.py`, `backend/tests/integration/test_backup_api.py` | `pytest tests/integration/test_backup_api.py -o addopts="" -q` → 2 passed (8 test total? 2 fungsi dengan banyak assertion); `ruff` OK; `mypy` OK | Endpoint `/api/v1/backup/status`, `/runs` (GET/POST), `/restore-drill` (POST) + `Idempotency-Key` wajib; 401/403 matrix; replay 200; key lintas-kind 409; audit `backup`/`restore_drill`; fail-closed `FAILED` ter-redaksi |
| S-5 | DONE | `backend/app/modules/system_health/service.py`, `backend/tests/unit/test_system_health_service.py`, `docs/api/openapi-r0.json` (59 path), `docs/api/README.md`, `docs/data-dictionary/README.md`, `docs/runbooks/backup-restore.md`, `docs/ux/mockups/README.md` | test system health 14 passed (unit+integration); OpenAPI 59 path; `ruff`/`mypy` OK | Komponen `backup` health: `NOT_CONFIGURED` (belum ada run) / `DEGRADED` (gagal) / `OK` (VERIFIED+ENCRYPTED) tanpa ambang RPO (OD-08); runbook backup/restore + cron placeholder; registry `SCR-BACKUP-01` TANPA MOCKUP |
| S-6 | DONE | `backend/app/modules/backup/crypto.py`, `backend/app/modules/backup/service.py`, `backend/app/core/config.py`, `backend/requirements.txt` (`cryptography==51.0.1`), `backend/tests/unit/test_backup_crypto.py`, `backend/tests/integration/{test_backup_service,test_backup_drill,test_backup_api}.py`, `docs/adr/ADR-014-backup-encryption.md`, `docs/runbooks/backup-restore.md`, `.env.example`, `frontend/{playwright.config.ts,lib/i18n.ts,lib/mocks/handlers.ts,tests/components/BackupView.test.tsx,tests/e2e/r0-backup-restore.spec.ts,tests/lib/mocks-contract.test.ts}` | `pytest -o addopts="" -q` → **144 passed**; ruff OK; mypy OK; frontend vitest 37 passed; build OK; playwright **9 passed** (backup e2e verified+encrypted + drill) | AES-256-GCM (AEAD, streaming) + key file 64-hex di luar `backup_root`; format `MAGIC\|\|nonce\|\|ciphertext\|\|tag`; plaintext dihapus setelah enkripsi+verifikasi; backup sukses `VERIFIED`+`ENCRYPTED`; drill decrypt + validasi DB; audit `backup`/`restore_drill`/`decrypt`; key recovery salinan key teruji; lisensi/versi diverifikasi (lihat §16) |
| SP-1 | DONE | S-1..S-5 (S-6 BLOCKED) | Backend full suite + OpenAPI 59 path hijau | Lane Aman boleh dimulai; TS-13 belum penuh sampai S-6 disetujui (deviasi tercatat) |
| A-1 | DONE | `frontend/lib/{types,i18n,permissions,mocks/handlers}.ts`, `frontend/tests/lib/{mocks-contract,i18n-permissions}.test.ts` | Vitest total frontend → 36 passed; eslint/tsc OK | Kontrak BackupRun/BackupStatus; nav `Backup & Restore` (`backup.view`); MSW handlers status/runs/trigger/drill; mock owner+admin punya `backup.view/run`; contract test |
| A-2 | DONE | `frontend/features/backup/BackupView.tsx`, `frontend/app/(workspace)/settings/backup/page.tsx`, `frontend/tests/components/BackupView.test.tsx` | Vitest BackupView 6 test (owner aksi, view-only tanpa tombol, tanpa `backup.view` state permission tanpa API, empty, loading, error); `npm run build` OK (route `/settings/backup`) | Status last backup/drill, tabel run (FAILED fail-closed + alasan ter-redaksi), tombol aksi dengan konfirmasi + `Idempotency-Key`, i18n penuh |
| A-3 | DONE | `frontend/tests/e2e/r0-backup-restore.spec.ts` | `npx playwright test` → **9 passed** (backup page fail-closed + trigger backup/drill via UI; role operations state permission + API 403; 7 e2e sebelumnya tetap lulus) | E2E berbagi DB dengan bootstrap toleran 409 |

## 12. Catatan Eksekusi / Deviasi (Round 0)

- **S-6 BLOCKED (OQ1):** tidak ada implementasi enkripsi/key recovery; `cryptography` tidak ditambahkan. Guard fail-closed aktif: semua run backup berstatus `FAILED` (`encryption_status=NONE`, `verification_status=FAILED`) dengan alasan ter-redaksi memuat `TODO-DECISION(OQ1)`; arsip mentah tetap disimpan di `KERJAI_BACKUP_ROOT` untuk inspeksi operator. Restore drill berstatus `FAILED` sampai ada backup `VERIFIED`+`ENCRYPTED`.
- **TS-13 parsial:** mekanisme verifikasi checksum/manifest/dokumen dan restore drill terisolasi (temp dir, `filter="data"`, data live tidak tersentuh) diuji dengan arsip sintetis + baris `BackupRun` sintetis; backup terenkripsi nyata belum ada sampai OQ1 diputuskan.
- **DEVIATION (kecil, INFRA):** tabel `backup_run` mendapat kolom tambahan `idempotency_key` (unik) untuk replay INV-06 di luar daftar kolom awal plan.
- **OQ5 diimplementasikan sebagai deployment-level** (`workspace_id`/`company_id` nullable menyimpan konteks pemanggil, list run tidak difilter tenant) sesuai rekomendasi plan.
- **OQ2:** `SqliteFileBackupSource` dipakai untuk URL SQLite (dev/test); `PostgresDumpBackupSource` memanggil `pg_dump` via subprocess dan gagal ter-redaksi bila binary tidak tersedia (tidak tersedia di runner lokal; tidak ada dependency baru).
- **Lokal:** verifikasi memakai SQLite + temp dir; Docker daemon tidak aktif → restore drill PostgreSQL nyata tetap di CI/ops (residual risiko).
- **E2E:** 4 file e2e berbagi satu DB per run dengan bootstrap toleran 409; role operations (tanpa `backup.*`) menguji state permission + API 403; tombol aksi hanya tampil untuk `backup.run` (diuji di komponen).

## 13. Perbaikan Review Round 1 (Verdict BLOCK → diperbaiki)

- **F-01 (HIGH, blocking):** `backend/app/modules/backup/drill.py` kini memvalidasi dump database nyata sebelum melaporkan `database_restored`/`integrity=passed`: SQLite → buka hasil ekstrak read-only + `PRAGMA integrity_check`; PostgreSQL → `pg_restore --list` (fail-closed bila `pg_restore` tidak tersedia); manifest menyimpan `database.engine`, `size_bytes`, `checksum_sha256` dan checksum dump diverifikasi saat drill + verify (`archive.py`, `verify.py`). Test negatif ditambahkan: dump SQLite rusak → `BackupError`; checksum dump/tipe manifest salah → FAIL; `result_summary.database_validation` = `sqlite_integrity_ok`/`pg_restore_list_ok`.
- **F-02 (MEDIUM):** `PostgresDumpBackupSource` tidak lagi menaruh password di argv `pg_dump`; URL di-sanitize (tanpa password), kredensial via env `PGPASSWORD`, `--no-password`; unit test memastikan password tidak muncul di argv dan dikirim via env.
- **F-03 (LOW):** root backup `chmod 0700`, arsip `chmod 0600` (best-effort, diabaikan bila OS tidak mendukung); risiko arsip plaintext sampai OQ1/OD-20 tercatat di runbook.
- **F-04 (LOW):** `get_status` kini `OK` hanya bila `status == VERIFIED` **dan** `encryption_status == ENCRYPTED` (selaras `get_backup_health`); test ditambahkan.
- **F-05 (LOW):** replay `Idempotency-Key` terikat scope pemanggil (`workspace_id`/`company_id`) dan kind; lintas scope/kind → `409 IDEMPOTENCY_CONFLICT`; test lintas scope ditambahkan; didokumentasikan di data dictionary + runbook.
- **F-06 (LOW):** race unique key ditangani: `IntegrityError` saat insert → rollback + lookup → replay atau `IDEMPOTENCY_CONFLICT`; test race ditambahkan.
- **F-07 (LOW):** `verify_archive` memvalidasi tipe manifest defensif (dict/list/str) dan menangkap error apa pun menjadi FAIL aman; pemanggilan di service dibungkus `try/except` sehingga tidak 500.
- **F-08 (LOW):** `docs/data-dictionary/README.md` §6 tidak lagi memasukkan `backup` ke komponen `NOT_CONFIGURED` tetap.
- **F-09 (LOW):** mock frontend `demoHealth` backup = `DEGRADED`, `alembic_head = 0009_backup_run`; contract test memeriksa payload backup + health.
- **F-10 (LOW):** test 401 `POST /backup/restore-drill` ditambahkan; assertion e2e lebih spesifik (baris `BACKUP`/`RESTORE_DRILL` berisi `FAILED`/`NONE`).
- Validasi ulang penuh setelah perbaikan: backend `pytest` full, ruff, mypy, alembic up/down/up, compose config; frontend lint/typecheck/vitest/build/playwright.

## 14. Perbaikan Temuan Round 2 (Verdict APPROVE; R2-1..R2-7)

- **R2-1 (MEDIUM):** `PostgresDumpBackupSource` menormalkan scheme URL SQLAlchemy (`postgresql+psycopg://` → `postgresql://`) sebelum menjadi argumen `pg_dump`; test mengunci output `postgresql://...` dan menolak `postgresql+psycopg://`.
- **R2-2 (LOW):** `drill.py` + `verify.py` menolak nama relatif berbahaya (`..`, path absolut, backslash) untuk `database.file` dan `doc.path` dari manifest; test traversal manifest ditambahkan.
- **R2-3 (LOW):** unit test cabang PostgreSQL `pg_restore`: `which=None` → `BackupError`, returncode 1 → `BackupError`, returncode 0 → `pg_restore_list_ok`.
- **R2-4 (LOW):** hash arsip/dump/dokumen di `verify.py` dialirkan per chunk (tidak memuat dump penuh ke memori).
- **R2-5 (LOW):** `checksum_sha256` dump database wajib string non-kosong di manifest (verify + drill); test manifest tanpa checksum → FAIL.
- **R2-6 (LOW):** runbook §3/§5 disinkronkan dengan field manifest dan `result_summary` aktual.
- **R2-7 (LOW):** query filter `kind`/`status` divalidasi enum (`422` untuk nilai tidak dikenal); test ditambahkan; OpenAPI snapshot diregenerasi (59 path).
- Validasi ulang: backend `pytest` → 133 passed; ruff OK; mypy OK; OpenAPI 59 path; frontend vitest 37 passed; playwright 9 passed.

## 15. Gate 2 — Keputusan Manusia (29 Desember 2026)

- **SETUJU MERGE** untuk scope S-1..S-5 + A-1..A-3 (tree pada commit `ca49c25`; review APPROVE Round 2 + verifikasi `ca49c25`).
- **OQ1 = Opsi (a)** sesuai rekomendasi brief §8: AEAD `cryptography` (AES-256-GCM; versi pinned exact + verifikasi lisensi saat execute — INV-32), key file di luar `backup_root` (`KERJAI_BACKUP_ENCRYPTION_KEY_PATH`), key recovery = prosedur salinan key terpisah terdokumentasi + diuji (FR-102 AC-1/AC-5; US-072).
- **Konsekuensi:** S-6 belum dieksekusi pada rangkaian commit ini dan menjadi **follow-up execution**: tambah `cryptography` pinned, `crypto.py`, alur backup `VERIFIED` + `ENCRYPTED`, drill decrypt + validasi, runbook + test key recovery, ADR keputusan enkripsi/key recovery. Sampai S-6 selesai: FR-102 AC-1/AC-5 belum terpenuhi, TS-13 parsial, guard fail-closed tetap aktif; jangan jalankan backup produksi sebagai backup terenkripsi.
- **Gate 2:** READY — disetujui manusia; merge/push/PR dilakukan manusia (tidak ada auto-merge/deploy).

## 16. S-6 Execution Log — Enkripsi + Key Recovery (FR-102 AC-1/AC-5; OQ1 Opsi (a); ADR-014)

- **Dependency & lisensi (INV-32; diverifikasi 29 Des 2026):** `cryptography==51.0.1`; sumber resmi PyPI JSON API `https://pypi.org/pypi/cryptography/json` (`release_url https://pypi.org/project/cryptography/51.0.1/`): `license_expression = Apache-2.0 OR BSD-3-Clause`, `requires_python = !=3.9.0,!=3.9.1,>=3.9`, classifier Python 3.14 tersedia. Wheel dipakai (Windows cp39-abi3 win_amd64): sha256 `f2fba05f966c2b3e7f04b7978ffaf79c6c857d1535b8345968bd81958ff3f89b`; wheel Linux cp39-abi3 manylinux_2_28 x86_64: sha256 `a9ce87e3b7c2c61e1372b350b2456e8944704f816fb1d9c16e884e783bf013e3`. Pin exact di `backend/requirements.txt`; tidak ada `latest`.
- **Keputusan arsitektur:** `docs/adr/ADR-014-backup-encryption.md` (Accepted 29 Des 2026).
- **Implementasi:** `backend/app/modules/backup/crypto.py` — AES-256-GCM via `cryptography`, streaming chunk 1 MiB, format `MAGIC "KERJAI-BACKUP-ENC-V1\n" || nonce 12B || ciphertext || tag 16B` (MAGIC sebagai AAD), key file 32 byte hex (64 hex) di luar `backup_root`, `generate_key`/`write_key_file`/`load_key`/`encrypt_file`/`decrypt_file`, error ter-redaksi (tanpa key material) — INV-28.
- **Alur backup:** `run_backup` memvalidasi konfigurasi enkripsi lebih awal (algoritma didukung `aes-256-gcm`, key ada & di luar `backup_root`); bangun arsip → enkripsi → dekripsi uji ke temp + `verify_archive` (checksum arsip plaintext, manifest, dump DB, dokumen) → hapus plaintext → `VERIFIED` + `ENCRYPTED` + `encryption_algorithm=aes-256-gcm`; checksum/size = arsip `.enc`; `result_summary.archive_checksum_sha256` untuk verifikasi drill. Konfigurasi `none`/kosong tetap fail-closed (`FAILED`, arsip mentah untuk operator); konfigurasi tidak valid gagal sebelum dumping.
- **Restore drill:** verifikasi checksum arsip `.enc` → dekripsi ke temp dir dengan key terkonfigurasi → verifikasi arsip plaintext (checksum + manifest + dump + dokumen) → `restore_archive_isolated` (SQLite `PRAGMA integrity_check` / PostgreSQL `pg_restore --list`, data live tidak disentuh) → `result_summary.decrypted=true`; audit `decrypt` selain `restore_drill`.
- **Key recovery:** prosedur salinan key file terpisah didokumentasikan di runbook §6 dan diuji `test_restore_drill_decrypts_encrypted_backup_with_key_recovery_copy`; key salah diuji fail-closed tanpa membocorkan key (`test_restore_drill_with_wrong_key_fails_safely`).
- **Tests baru:** `tests/unit/test_backup_crypto.py` (roundtrip streaming >1 MiB, nonce unik, key recovery copy, key salah/tampered/magic invalid, key di dalam backup_root ditolak, format key); integrasi backup encrypted (plaintext terhapus, `.enc`, checksum, audit), drill decrypt sukses + audit decrypt, drill wrong key, konfigurasi invalid (key hilang/di dalam root/algoritma tak didukung), API flow encrypted; e2e Playwright mengonfigurasi key sementara di luar backup root dan memverifikasi backup `VERIFIED`+`ENCRYPTED` + drill `VERIFIED` + status komponen `OK`.
- **Deviasi kecil:** e2e backend kini berjalan dengan enkripsi aktif (key sementara dibuat `playwright.config.ts` di `backend/data/e2e-backup.key`, backup root `backend/data/e2e-backups`, dibersihkan setelah run); test fail-closed tak-terkonfigurasi tetap dipertahankan di unit/integrasi.
- **Validasi:** backend `pytest` 144 passed; `ruff check .` OK; `mypy app` OK; `alembic upgrade head → downgrade base → upgrade head` OK; `docker compose config --quiet` OK; frontend lint/typecheck/build OK; vitest 37 passed; playwright 9 passed.

## 17. Perbaikan Temuan Review Round 3 (Verdict APPROVE; R3-1..R3-8)

- **R3-1 (MEDIUM):** `backend/pyproject.toml` kini mencantumkan `cryptography==51.0.1` (sinkron dengan `requirements.txt`).
- **R3-2 (MEDIUM):** `.github/workflows/ci.yml` job e2e memasang `postgresql-client-18` (repo PGDG) agar `pg_dump` 18 tersedia untuk backup e2e pada PostgreSQL 18.7 CI.
- **R3-3 (LOW):** dokumen/komentar basi dibersihkan (`docs/ux/mockups/README.md`, komentar migrasi `0009_backup_run.py`, `schemas.py`); baris plan §2/§8/§10 diberi status/riwayat OQ1 Opsi (a); `04-laporan.md` diperbarui di stage laporan.
- **R3-4 (LOW):** `playwright.config.ts` hanya membersihkan path e2e (`data/e2e-backups`, `data/e2e-backup.key`), tidak menghapus seluruh `backend/data`; `frontend/tests/e2e/global-teardown.ts` membersihkan artefak e2e setelah run.
- **R3-5 (LOW):** mock `POST /backup/restore-drill` menyetel `encryption_status: "NONE"` + `encryption_algorithm: null` sesuai kontrak backend.
- **R3-6 (LOW):** restore drill mewajibkan `checksum_sha256` arsip terenkripsi dan `result_summary.archive_checksum_sha256` non-kosong (fail-closed); test negatif ditambahkan.
- **R3-7 (LOW):** `write_key_file` membuat file baru atomik `O_CREAT|O_EXCL` mode `0600` dan menolak overwrite; test ditambahkan.
- **R3-8 (LOW):** penghapusan plaintext setelah enkripsi dipindah ke dalam blok `try`; kegagalan unlink membatalkan run dan membersihkan arsip `.enc`/plaintext (best-effort) sebelum `FAILED`.
- Validasi ulang setelah perbaikan: backend `pytest` → **146 passed**; ruff OK; mypy OK; frontend lint/typecheck OK; vitest **37 passed**; build OK; playwright **9 passed** (backup artefacts e2e dibersihkan via global teardown; file SQLite e2e yang masih terkunci di Windows diabaikan karena `.gitignore`).
