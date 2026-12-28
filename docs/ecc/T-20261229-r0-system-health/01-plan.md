# Implementation Plan — T-20261229-r0-system-health

| Field | Nilai |
|---|---|
| Task ID | T-20261229-r0-system-health |
| Tanggal | 29 Desember 2026 |
| Brief | docs/ecc/T-20261229-r0-system-health/00-brief.md |
| Stage | PLAN (Gate 1) |
| Status | DISETUJUI — Gate 1 ACC (SETUJU) oleh user/PO, 29 Desember 2026 |

## 1. Ringkasan pendekatan

Modul backend kecil tanpa migration/tabel baru: evaluator status per komponen (database, storage dokumen, version faktual; queue/ai_runtime/cloud_connection/backup/license dilaporkan `NOT_CONFIGURED` — INV-33; `TODO-DECISION(OD-07/08/09/18/23)`), redaksi secrets untuk diagnostic export (INV-28; FR-101 AC-3), audit `export` pada endpoint diagnostik (FR-100 AC-1; INV-27), dan `security_event HEALTH_CRITICAL` bila komponen inti `DOWN` (FR-101 AC-4; pengiriman notifikasi defer ke FR-082 — R1). UI `SCR-HEALTH-01` di Lane Aman setelah sync point SP-1, permission-aware (`system.view`/`system.export`), i18n Indonesia, state lengkap (Sitemap §10.3). Tanpa dependency baru (INV-32); tanpa ambang latensi/angka yang tidak ada di dokumen (AGENTS §4; INV-33).

**Aturan eksekusi lane (wajib):**
- **Lane Suci = serial** S-1 → S-3; satu task = satu commit (Task ID + FR/INV di pesan).
- **Lane Aman = paralel setelah SP-1** (S-1..S-3 DONE + CI lokal hijau).
- Step gagal test = tidak commit (fail-closed; docs/07 §3).

## 2. Step plan — Lane Suci (Serial)

| # | Step (task atomik) | File | Test/bukti | Perintah verifikasi | Status |
|---|---|---|---|---|---|
| S-1 | **Permission + version config**: `permission_registry.py` tambah resource `"system"`; seed skeleton: Owner/Admin → `system.view`, `system.export` (**Q9** — IT Admin menunggu PO; role lain tidak mendapat); `core/config.py` tambah `app_version` (default `"0.1.0"`, sinkron manual dengan `pyproject.toml`; OD-24 hanya informasional) | `backend/app/modules/identity/permission_registry.py`, `backend/app/core/config.py`, `backend/tests/unit/test_permission_registry.py` (perluasan) | Unit: `system.view/export` ada di `all_permissions()`; owner/admin skeleton; role lain tanpa `system.*` | `pytest tests/unit -q`, `ruff check .`, `mypy app` | DONE |
| S-2 | **Modul system_health + API**: `schemas.py` (`HealthStatus` enum OK/DEGRADED/DOWN/NOT_CONFIGURED; `ComponentHealth{name,status,detail?}`; `HealthReport{overall_status, generated_at, components[], versions{app,python,alembic_head}}`; `DiagnosticSnapshot` = HealthReport + `environment`, `config` ter-redaksi); `service.py`: evaluator `database` (`SELECT 1` → OK/DOWN), `storage` (root ada & writable → OK; root ada tapi tak writable → DEGRADED; tak diset → NOT_CONFIGURED), `version` (OK), komponen statis `NOT_CONFIGURED` (queue/ai_runtime/cloud_connection/backup/license dengan `detail` OD terkait — **TODO-DECISION(OD-07/08/09/18/23)**); agregasi overall (DOWN > DEGRADED > OK, NOT_CONFIGURED diabaikan); **redaksi secrets** (denylist password/secret/token/key/cookie/authorization/credential + mask credential pada URL DB — INV-28; FR-101 AC-3); **alert critical**: tiap komponen `DOWN` saat evaluasi → `security_event HEALTH_CRITICAL` (FR-101 AC-4; tanpa mekanisme kirim — defer FR-082); `router.py`: `GET /api/v1/system/health` (guard `system.view`), `GET /api/v1/system/health/diagnostics` (guard `system.export`; **audit `export`** via `AuditService` — FR-100 AC-1/INV-27); `main.py` include router | `backend/app/modules/system_health/{__init__,schemas,service,router}.py`, `backend/app/main.py`, `backend/tests/unit/test_system_health_service.py`, `backend/tests/integration/test_system_health.py` | Unit: evaluator DB OK/DOWN (session error), storage OK/DEGRADED/NOT_CONFIGURED (tmp_path), agregasi overall, redaksi URL DB + denylist, alert `HEALTH_CRITICAL` saat DOWN. Integration: 200 + komponen lengkap (8) dengan permission `system.view`; 403 tanpa `system.view`/`system.export`; 401 tanpa session (auth_client); diagnostics 200 + teraudit (event `export` entity `system_health`) + **bebas secret** (assert `BootstrapPassw0rd!`/password/token tidak muncul; `database_url` ter-mask) | `pytest tests/unit -q`, `pytest tests/integration/test_system_health.py -q`, `ruff check .`, `mypy app` | DONE |
| S-3 | **Docs**: OpenAPI snapshot regenerasi (2 path baru), `docs/api/README.md` (cakupan + jumlah path), `docs/data-dictionary/README.md` (catatan: health tanpa tabel baru; status runtime), `docs/ux/mockups/README.md` (+ `SCR-HEALTH-01` = TANPA MOCKUP — docs/08 §5.1) | `docs/api/{openapi-r0.json,README.md}`, `docs/data-dictionary/README.md`, `docs/ux/mockups/README.md` | Snapshot berisi 2 path system; `pip-audit` tetap bersih (tanpa dependency baru) | `docker compose config --quiet` (tidak berubah), regenerasi + review diff | DONE |

**Sync point SP-1:** S-1..S-3 DONE + CI lokal hijau → Lane Aman boleh dimulai.

## 3. Step plan — Lane Aman (Paralel, setelah SP-1)

| # | Step (task atomik) | File | Test/bukti | Perintah verifikasi | Status |
|---|---|---|---|---|---|
| A-1 | **Kontrak frontend + MSW**: types `HealthComponent`, `HealthReport`; i18n `systemHealth.*` + `nav.systemHealth`; `lib/permissions.ts` nav item `{href:"/settings/system-health", labelKey:"nav.systemHealth", permission:"system.view"}`; MSW handlers `GET /api/v1/system/health` + `/diagnostics` (payload sesuai kontrak) | `frontend/lib/{types,i18n,permissions}.ts`, `frontend/lib/mocks/handlers.ts`, `frontend/tests/lib/{mocks-contract,i18n-permissions}.test.ts` (perluasan) | Vitest kontrak + nav permission-aware; `eslint`/`tsc` | `npm run lint && npm run typecheck && npx vitest run` | DONE |
| A-2 | **UI SCR-HEALTH-01**: `app/(workspace)/settings/system-health/page.tsx` + `features/system-health/SystemHealthView.tsx` — daftar 8 komponen + badge status (warna per status: OK hijau, DEGRADED kuning, DOWN merah, NOT_CONFIGURED abu — Sitemap §10.1 pola status konsisten), detail versi, tombol **Unduh Diagnostik** (permission `system.export`; `window.location.href` ke endpoint atau fetch blob), state permission (`common.noPermission` tanpa memanggil list bila tanpa `system.view` — pola F#13 documents), loading/error/empty; i18n penuh; tanpa logika evaluasi di client (INV-02/19) | `frontend/app/(workspace)/settings/system-health/page.tsx`, `frontend/features/system-health/SystemHealthView.tsx`, `frontend/tests/components/SystemHealthView.test.tsx` | Vitest: owner perms → 8 komponen + tombol diagnostik; tanpa `system.view` → state permission + tidak memanggil `/system/health`; error state; `next build` | `npm run lint && npm run typecheck && npx vitest run && npm run build` | DONE |
| A-3 | **E2E**: `tests/e2e/r0-system-health.spec.ts` — bootstrap (toleran 409, DB e2e bersama) → admin login → nav "System Health" → 8 komponen tampil (database OK; backup/license/queue/ai_runtime/cloud `NOT_CONFIGURED`) → Unduh Diagnostik (isi JSON bebas secret, ter-redaksi) → role tanpa `system.view` (mis. operations) → nav tidak tampil + `page.goto` state permission + API 403 via `page.evaluate` | `frontend/tests/e2e/r0-system-health.spec.ts` | `npx playwright test` → lulus (backend uvicorn + Next dev) | `npx playwright test --reporter=line` | DONE |

## 4. Kontrak interface (draft; final via OpenAPI snapshot)

### 4.1 Endpoint (`/api/v1/system`; docs/05)

```text
GET /api/v1/system/health               permission: system.view
GET /api/v1/system/health/diagnostics   permission: system.export   (audit: export)
```

Catatan: health bersifat **deployment-level** (tidak per-tenant) — endpoint tetap terautentikasi + permission server-side (INV-25/26); keputusan ini dari brief §8.

### 4.2 Skema (representatif)

```ts
type HealthStatus = "OK" | "DEGRADED" | "DOWN" | "NOT_CONFIGURED";
type HealthComponent = { name: string; status: HealthStatus; detail?: string };
type HealthReport = {
  overall_status: HealthStatus;
  generated_at: string;           // ISO 8601 UTC
  components: HealthComponent[];  // 8 komponen FR-101 AC-1
  versions: { app: string; python: string; alembic_head: string | null };
};
type DiagnosticSnapshot = HealthReport & {
  environment: string;
  config: Record<string, string | boolean | number>;  // ter-redaksi (denylist + mask URL)
};
```

### 4.3 Service signatures (representatif)

```python
# modules/system_health/service.py
def evaluate_health(db: Session) -> HealthReport            # evaluasi 8 komponen + alert DOWN
def build_diagnostics(db: Session) -> dict                   # report + environment + config ter-redaksi
def _evaluate_database(db: Session) -> ComponentHealth       # SELECT 1
def _evaluate_storage() -> ComponentHealth                   # root dokumen writable
def _redact(value: Any) -> Any                               # denylist + mask URL credential (INV-28)
def _alert_critical(db: Session, component: ComponentHealth) -> None  # security_event HEALTH_CRITICAL

# modules/system_health/router.py
GET /health            -> HealthReport              (guard system.view)
GET /health/diagnostics-> dict (DiagnosticSnapshot) (guard system.export; audit export)
```

## 5. API & data plan

- **Tanpa migration/tabel baru** (status dihitung runtime; riwayat/alert memakai `audit_event`/`security_event` yang ada — INV-27). Tidak ada perubahan schema (INV-16 aman).
- **Kontrak berdampak:** +2 path (`/api/v1/system/health`, `/api/v1/system/health/diagnostics`) → OpenAPI snapshot 54 → 56 path.
- **Rollback:** git revert per commit; tidak ada perubahan DB.

## 6. Mapping test → TS-xx (docs/06)

| TS | Suite | Dipenuhi |
|---|---|---|
| TS-01 | Tenant isolation & RBAC | 403 tanpa `system.view`/`system.export`; 401 tanpa session; guard di semua route; e2e role terbatas |
| TS-02..TS-12 | R1/R2/appliance | Tidak berlaku (queue/AI/cloud/backup/license = `NOT_CONFIGURED`) |
| TS-13 | Backup restore | Out of scope — task FR-102 terpisah |
| TS-14 | Benchmark | Tidak berlaku — tanpa klaim performa (INV-33) |

Aturan docs/06 §4: test negatif per endpoint (permission), test redaksi secret (INV-28), audit event test (FR-100).

## 7. Invarian yang dijaga (docs/03)

| INV | Cara dijaga/test |
|---|---|
| INV-25/26 | Endpoint terautentikasi + guard `system.view/export`; test 401/403 |
| INV-27 | Diagnostic export teraudit (`export`, entity `system_health`); commit bersama; test |
| INV-28 | Redaksi denylist + mask URL credential; test bebas secret |
| INV-33 | Komponen belum ada = `NOT_CONFIGURED` (bukan OK); tanpa angka latensi/klaim; test status |
| INV-16 | Hanya membaca status; tidak mengubah schema inti/auth model/audit retention |
| INV-32 | Tanpa dependency baru (stdlib `platform`, `sqlalchemy` existing) |
| INV-35 | ECC penuh; commit atomik menyebut Task ID + FR/INV |

## 8. TODO-DECISION — yang sengaja TIDAK diimplementasikan (OD/Q masih OPEN)

| OD / Q | Default aman dipakai | Lokasi kode |
|---|---|---|
| OD-07 ai_runtime (BLOCKED-by-benchmark) | `NOT_CONFIGURED` + detail "menunggu benchmark/keputusan" | `service.py` |
| OD-08 backup (RPO/RTO) | `NOT_CONFIGURED` + detail "menunggu task FR-102/keputusan" | `service.py` |
| OD-09 license (entitlement) | `NOT_CONFIGURED` + detail "menunggu FR-103" | `service.py` |
| OD-18 cloud_connection (offline scope) | `NOT_CONFIGURED` + detail "menunggu keputusan offline/cloud" | `service.py` |
| OD-23 queue (runtime) | `NOT_CONFIGURED` + detail "menunggu ADR-013/keputusan runtime" | `service.py` |
| Q9 taksonomi role (IT Admin) | `system.view/export` hanya Owner/Admin (skeleton) | `permission_registry.py` |
| FR-082 alert delivery | Hanya `security_event HEALTH_CRITICAL` + halaman; tanpa email/webhook | `service.py` |
| Ambang latensi DEGRADED | Tidak ada ambang; status berbasis keterjangkauan | `service.py` |

**Tidak ada task BLOCKED**: semua area OD OPEN dijalankan sebagai seam + default aman terdokumentasi; berubah BLOCKED hanya bila PO menolak default aman saat Gate 1.

## 9. Blast radius & rollback

- **Terdampak:** modul `system_health` baru, `permission_registry.py` (resource baru), `core/config.py` (`app_version`), OpenAPI/docs, frontend nav + halaman baru. Modul lain tidak berubah (INV-16 aman).
- **Skenario kegagalan:** (1) redaksi bocor → test gagal → step tidak commit; (2) evaluator DB melempar → `DOWN` + `security_event`, bukan 500; (3) permission salah → TS-01 test gagal; (4) scope tumbuh (persist riwayat health) → kembali `/ecc-prep`.
- **Risiko tercatat:** setiap `GET /health` dengan komponen `DOWN` menulis `security_event` (R0 sederhana; dedupe/backoff = backlog). Rollback: git revert + tidak ada migration.

## 10. Gate 1 checklist

- [x] Sitasi FR/INV/OD/ADR lengkap (brief §2; plan §2/§6/§7/§8)
- [x] OD ditandai TODO-DECISION, bukan diputuskan (§8; INV-31)
- [x] Dependency: **tidak ada dependency baru** (stdlib `platform`; INV-32); pin existing tetap
- [x] Tidak menyentuh zona terkunci (INV-16) — read-only status, tanpa perubahan schema/auth/audit retention
- [x] Mapping TS-xx lengkap (§6; TS-01)
- [x] Rollback terdefinisi (§9)
- [x] Tidak ada scope di luar brief (§2/§3 hanya brief §3 In scope)
- [x] **Persetujuan eksplisit user/PO atas plan ini (Gate 1) — DISETUJUI 29 Desember 2026 (verdict ACC "SETUJU")**

## 11. Execution Log (diisi saat /ecc-execute)

| Step | Status | File berubah | Test + hasil | Catatan/deviasi |
|---|---|---|---|---|
| S-1 | DONE | `backend/app/modules/identity/permission_registry.py`, `backend/app/core/config.py`, `backend/tests/unit/test_permission_registry.py` | `pytest tests/unit/test_permission_registry.py` → 3 passed; `ruff` OK; `mypy` OK | Resource `system` + seed skeleton Owner/Admin (`TODO-DECISION(Q9)`); config `app_version` (FR-101 AC-1; OD-24 informasional) |
| S-2 | DONE | `backend/app/modules/system_health/{__init__,schemas,service,router}.py`, `backend/app/main.py`, `backend/tests/unit/test_system_health_service.py`, `backend/tests/integration/test_system_health.py` | `pytest -o addopts="" -q` → 106 passed (8 unit + 5 integration baru setelah fix-cycle); `ruff` OK; `mypy` OK | 8 komponen (database/storage/version faktual; queue/ai_runtime/cloud_connection/backup/license `NOT_CONFIGURED` + `TODO-DECISION(OD-07/08/09/18/23)`); redaksi secrets + mask URL DB; audit `export`; `HEALTH_CRITICAL` security event untuk DOWN; tanpa dependency/migration baru |
| S-3 | DONE | `docs/api/openapi-r0.json` (56 path), `docs/api/README.md`, `docs/data-dictionary/README.md`, `docs/ux/mockups/README.md` | OpenAPI 56 path berisi `/api/v1/system/health` + `/diagnostics`; snapshot diregenerasi | Tanpa dependency baru; registry `SCR-HEALTH-01` = TANPA MOCKUP |
| SP-1 | DONE | S-1..S-3 | Backend 106 tests, ruff, mypy, OpenAPI 56 path | Lane Aman boleh dimulai |
| A-1 | DONE | `frontend/lib/{types,i18n,permissions}.ts`, `frontend/lib/mocks/handlers.ts`, `frontend/tests/lib/{mocks-contract,i18n-permissions}.test.ts` | Vitest total → 28 passed; eslint/tsc OK | Kontrak `HealthReport`/`DiagnosticSnapshot`, nav `System Health` (`system.view`), MSW handlers + system perms owner/admin, contract test |
| A-2 | DONE | `frontend/features/system-health/SystemHealthView.tsx`, `frontend/app/(workspace)/settings/system-health/page.tsx`, `frontend/tests/components/SystemHealthView.test.tsx` | Vitest SystemHealthView 4 test (owner semua komponen + link diagnostik; viewer tanpa export; tanpa system.view → state permission tanpa panggil API; error state); `npm run build` OK | Badge status per status; versi faktual; tanpa evaluasi di client; state loading/error/permission (Sitemap §10.3) |
| A-3 | DONE | `frontend/tests/e2e/r0-system-health.spec.ts` | `npx playwright test` → 7 passed (health page 8 komponen, diagnostik tanpa secret, role operations state permission + API 403; 5 e2e sebelumnya tetap lulus) | E2E berbagi DB dengan bootstrap toleran 409 |

## 12. Review Round 1 — Fix Log (verdict BLOCK → perbaikan)

| Finding | Severity | Status | Perbaikan | Bukti |
|---|---|---|---|---|
| F#1 jalur DB gagal berujung 500 (alert write gagal di session rusak) | HIGH (blocking) | FIXED | `_evaluate_database` rollback aman saat probe gagal; `evaluate_health` menangkap exception evaluator → `database=DOWN`; penulisan alert `HEALTH_CRITICAL` dibungkus `try/except` + `_safe_rollback` (best-effort) sehingga kegagalan DB/audit tidak menggagalkan laporan; `_alembic_head` rollback aman. Test unit session rusak (execute/flush/commit raise) → `overall_status=DOWN` tanpa exception; test integrasi evaluator raise → HTTP 200 + `DOWN` + alert | `service.py`; `test_system_health_service.py::test_evaluate_health_survives_broken_db_session`; `test_system_health.py::test_evaluate_health_returns_down_when_db_probe_raises` |
| F#2 state empty/loading UI tidak ada | MEDIUM | FIXED | `SystemHealthView` menampilkan `common.empty` bila `components.length === 0`; test loading (fetch pending → "Memuat...") + empty; total Vitest 30 | `SystemHealthView.tsx`; `SystemHealthView.test.tsx` |
| F#3 kredensial query string URL DB tidak diredaksi | LOW | FIXED | `_mask_database_url` mem-parse query (`parse_qsl`/`urlencode`) dan mask nilai key sensitif (`password/passwd/pwd/secret/token/key/credential`) meski tanpa userinfo; test query `?password=querysecret` | `service.py`; `test_system_health_service.py::test_mask_database_url` |
| F#4 data dictionary security_event tidak memuat HEALTH_CRITICAL | LOW | FIXED | Daftar tipe event `security_event` ditambah `TENANT_REACTIVATED` dan `HEALTH_CRITICAL` (FR-101 AC-4) | `docs/data-dictionary/README.md` |
| F#5 angka log/status step tidak sinkron | LOW | FIXED | S-2 log direkonsiliasi (8 unit + 5 integration; total 106); kolom Status step §2/§3 diubah `READY` → `DONE` | `01-plan.md` |
| F#6 e2e assertion sempit | LOW | FIXED | E2E memverifikasi 8 cell komponen; diagnostik dicek bebas password admin & token bootstrap, `config.database_url` ada, key bootstrap tidak ada di config. Catatan: URL DB lokal e2e adalah SQLite tanpa kredensial (tidak ada `***`), masking `***` dibuktikan test integrasi backend | `r0-system-health.spec.ts` |

### Verifikasi akhir fix-cycle (lokal)

- Backend: `pytest -o addopts="" -q` → **106 passed**; `ruff check .` OK; `mypy app` OK.
- Frontend: `npm run lint` OK; `npm run typecheck` OK; `npx vitest run` → **30 passed**; `npm run build` OK; `npx playwright test` → **7 passed**.
- OpenAPI snapshot tidak berubah (56 path; perubahan hanya internal service + test).

### Catatan DEVIATION/residual tetap

1. Health deployment-level (tanpa filter tenant) — keputusan brief §8, disetujui Gate 1.
2. Satu `security_event HEALTH_CRITICAL` per komponen DOWN per request — tanpa dedupe/backoff (backlog).
3. Pengiriman notifikasi alert didefer ke FR-082 (R1); R0 hanya security event + halaman.
4. Komponen queue/ai_runtime/cloud_connection/backup/license = `NOT_CONFIGURED` sampai keputusan OD-07/OD-08/OD-09/OD-18/OD-23.
5. E2E lokal memakai SQLite tanpa kredensial sehingga `***` pada `database_url` hanya dibuktikan di test backend.
