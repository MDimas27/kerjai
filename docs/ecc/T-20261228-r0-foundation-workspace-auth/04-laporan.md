# Laporan Task — T-20261228-r0-foundation-workspace-auth

| Field | Nilai |
|---|---|
| Task ID | T-20261228-r0-foundation-workspace-auth |
| Tanggal selesai | 28 Desember 2026 |
| Review | APPROVE (`03-review.md`, 28 Desember 2026) |
| Stage | LAPORAN (Gate 2) |
| Status | **GATE 2 READY** — menunggu persetujuan manusia untuk merge/PR |

## 1. Ringkasan

Task ini membangun fondasi **R0 Foundation** KERJAI: workspace & company setup (FR-001), user & role management (FR-002), authentication & session security (FR-003), master data dasar (FR-004), dan audit trail (FR-100), sesuai brief `00-brief.md` dan plan `01-plan.md` yang disetujui Gate 1. Implementasi mencakup backend modular monolith FastAPI + SQLAlchemy + Alembic (modul `workspace`, `identity`, `master_data`, `audit`, `core`, `shared`), frontend Next.js 16 (login, shell permission-aware, workspace, users, roles, master data + CSV import, audit), migrasi `0001`–`0007`, OpenAPI snapshot, data dictionary, serta CI (lint, type, test, dependency scan, PostgreSQL migration check, Playwright e2e). Tiga putaran review adversarial (BLOCK → fix) diselesaikan sampai verdict **APPROVE**; seluruh temuan blocking ditutup dengan test regresi. Seluruh pekerjaan berjalan melalui ECC dengan commit atomik per task; Gate 2 menunggu persetujuan manusia sebelum merge/PR (no silent approval).

## 2. Requirement terpenuhi

| Ref | Acceptance criteria | Bukti (test/file) |
|---|---|---|
| FR-001 AC-1..5 | Workspace ID unik + status; company legal/display/currency/timezone/address; scope tenant; non-member ditolak; deletion ikut retention (R0 deactivate-only) | `modules/workspace/*`; `test_workspace.py`; `0002_workspace_company_branch.py`; `test_auth_session.py` |
| FR-002 AC-1..6 | Undang/aktifkan/nonaktifkan/kunci user; 8 role standar; permission granular `view/create/update/submit/approve/post/export/admin`; audit role assignment; perubahan role berlaku request berikutnya; delegated-admin guard | `modules/identity/*`; `test_auth_session.py`; `test_rbac.py`; `0003_identity_auth.py`; `0004_rbac.py` |
| FR-003 AC-1..6 | Argon2id; session expiry/revocation/idle; MFA seam (OD-22); rate limit login; audit/security event login; tanpa credential default bersama | `core/security.py`; `modules/identity/service.py`; `test_auth_session.py`; `test_security.py`; `0007_mfa_seam.py` |
| FR-004 AC-1..6 | Kode unik dalam scope; data tidak dihapus (nonaktifkan); perubahan field penting tercatat; CSV import preview/validasi/error per baris/idempotency; duplicate candidates; unit conversion valid | `modules/master_data/*`; `test_master_data.py`; `test_master_import.py`; `0005_master_data.py`; `0006_master_import.py` |
| FR-100 AC-1..5 | Catat create/update/submit/approve/reject/post/reverse/export/config change/login/security; field record lengkap; user biasa tak bisa hapus; dapat dicari role berwenang; sensitive field dimasking | `modules/audit/*`; `shared/masking.py`; `0001_audit_events.py`; `test_audit_write.py`; `test_audit_query.py` |
| US-070, US-071 | Audit config/transaksi dapat ditelusuri; before/after; export dibatasi permission; masking | `audit/router.py` (`format=csv` butuh `audit.export`, menulis audit `export`); `test_audit_query.py` |
| INV-01, INV-02, INV-06, INV-07, INV-11 | Metadata record; decimal+currency; idempotency import; kode unik scope; command-only status | `core/models_base.py`; `shared/money.py`; `shared/numbering.py`; `test_shared.py`; `test_master_import.py` |
| INV-25, INV-26, INV-27, INV-28, INV-29 | Scope dari session; otorisasi server-side; audit append-oriented + masking; secrets/Argon2id/CSRF/MFA seam; validasi file import | `core/tenant_context.py`; `core/permissions.py`; `core/security.py`; `modules/audit/*`; `test_workspace.py`; `test_rbac.py` |
| INV-30..35 | Tanpa rule pajak/costing karangan; TODO-DECISION OD OPEN; dependency pinned; tanpa klaim berlebihan; via ECC | `master_data/models.py` (OD-02/OD-03); 31+ `TODO-DECISION`; `requirements.txt`/`package.json` pinned; plan §11–§14 |
| TS-01 | Tenant isolation & RBAC (gate R0) | `test_workspace.py`; `test_rbac.py`; `test_master_data.py`; `test_master_import.py`; `test_audit_query.py`; e2e `r0-foundation.spec.ts` |

## 3. Files changed (ringkas; detail per step di `01-plan.md` §11–§14)

| Modul | File | Jenis |
|---|---|---|
| Backend core | `backend/app/core/{config,database,errors,security,tenant_context,permissions,models_base,oidc}.py`, `main.py`, `models_registry.py` | new |
| Backend shared | `backend/app/shared/{money,numbering,pagination,events,masking}.py` | new |
| Workspace | `backend/app/modules/workspace/{models,schemas,repository,service,router}.py` | new |
| Identity/RBAC | `backend/app/modules/identity/{models,schemas,repository,service,deps,router,permission_registry,rbac}.py` | new |
| Master data | `backend/app/modules/master_data/{models,schemas,service,router,import_schemas,import_service}.py` | new |
| Audit | `backend/app/modules/audit/{models,schemas,repository,service,router,query_service}.py` | new |
| Migrations | `backend/migrations/versions/0001_audit_events.py` … `0007_mfa_seam.py`, `env.py`, `alembic.ini` | new |
| Backend tests | `backend/tests/{conftest.py, unit/*, integration/*}` (73 test) | new |
| Frontend | `frontend/app/**`, `components/**`, `features/**`, `lib/**`, `playwright.config.ts`, `vitest.config.ts` | new |
| Frontend tests | `frontend/tests/{components/*, lib/*, e2e/*}` (18 unit/component, 3 e2e) | new |
| CI/infra | `.github/workflows/ci.yml`, `infra/compose/docker-compose.dev.yml`, `backend/Dockerfile`, `.env.example`, `.gitignore` | new |
| Docs | `docs/api/{openapi-r0.json,README.md}`, `docs/data-dictionary/README.md`, `docs/ux/mockups/{README.md,SCR-SHELL-01,SCR-SHELL-02}`, `docs/ecc/.../{00-brief,01-plan,03-review,04-laporan}.md`, `docs/ecc/lessons.md` | new/modify |

## 4. Bukti kualitas

| Item | Hasil |
|---|---|
| Unit test backend | 11 test (bagian dari 73) — `pytest` lulus |
| Integration test backend | 62 test (termasuk migration smoke, tenancy/RBAC, idempotency, audit) — total **73 passed** |
| Frontend test | **18 passed** (7 file, Vitest + RTL) |
| E2E | **3 passed** (Playwright: happy path, invalid login + auditor nav, rate limit) |
| TS-xx mapping | TS-01 lulus (test integrasi + e2e); TS-02..TS-12 tidak berlaku (R1/R2/R3); TS-13 task backup terpisah; TS-14 tidak berlaku (tanpa klaim performa) |
| Lint / type check | Backend `ruff check .` OK, `mypy app` OK; Frontend `eslint` OK, `tsc --noEmit` OK, `next build` OK |
| Dependency scan | `pip-audit -r requirements.txt` → no known vulnerabilities; `npm audit --audit-level=high` → 0 vulnerabilities; semua dependency di-pin exact (INV-32) |
| Migration (naik/turun) | `alembic upgrade head → downgrade base → upgrade head` OK (SQLite lokal); CI dikonfigurasi untuk PostgreSQL 18.7 naik/turun + e2e |
| OpenAPI snapshot | `docs/api/openapi-r0.json` — 49 path |
| Review | `/ecc-review` **APPROVE** (`03-review.md`, 28 Des 2026) |

## 5. Deviasi dari plan

| Deviasi | Alasan | Dampak |
|---|---|---|
| Runner lokal Python 3.12.0 (target CI/image 3.14.11; OD-24 OPEN) | Hanya interpreter 3.12 tersedia di mesin eksekusi | `requires-python >=3.12` dengan `TODO-DECISION(OD-24)`; image/CI tetap 3.14.11 |
| Docker daemon tidak aktif → verifikasi DB lokal SQLite; PostgreSQL 18 hanya migration smoke + CI e2e | Lingkungan lokal tanpa daemon | Full integration suite di PostgreSQL tetap backlog sebelum release gate R0 produksi (N-5) |
| `Idempotency-Key` belum diterapkan pada invite user (retry = respons netral no-op); import commit sudah idempoten | Menjaga cakupan R0; retry undangan tidak menduplikasi karena email unique + respons netral | Perlu konfirmasi PO apakah wajib untuk R0 (N-9) |
| `If-Match` optimistic concurrency belum diimplementasikan; `meta.as_of` sudah ada | Tidak ada perubahan kontrak yang membutuhkan ETag di R0 | Backlog (N-9) |
| List `companies`, `branches`, `users`, `roles` mengembalikan array polos; master data & audit memakai `{data,meta}` | Kontrak awal R0; frontend mengikuti | **Perlu keputusan PO** diterima atau task konversi terpisah (N-8) |
| Role permission matrix masih skeleton FR-002 AC-2 (Q9) | Menunggu keputusan PO soal Company Admin/IT Admin terpisah | Tidak blocking; 8 role terdokumentasi di-seed |
| E2E cross-tenant deny tidak ditambahkan di Playwright | Dibuktikan test integrasi backend TS-01 | Backlog test e2e tambahan |
| Append-only audit dijaga di lapisan aplikasi/ORM | DB grant/trigger belum diimplementasikan | Backlog operasional (FR-100 AC-3; INV-27; N-7) |
| Rate limiter login in-memory per proses | Placeholder sampai Q5 diputuskan | Backlog shared store (DB/Redis via ADR; N-6) |
| `frontend/AGENTS.md` & `next-env.d.ts` generated Next.js ikut di-commit | Menjaga working tree bersih dari generator `next dev` | Tidak berdampak fungsional |

## 6. TODO-DECISION & open decisions

| OD / Pertanyaan | Status | Default aman di kode | Perlu keputusan sebelum |
|---|---|---|---|
| OD-04 multi-company/branch | OPEN | Struktur `workspace_id`/`company_id`/`branch_id` disiapkan; perilaku single company; company/branch/user/role di-scope ke company sesi | Aktivasi multi-company / switcher UI (R4) |
| OD-22 MFA & remote support | OPEN | `role.require_mfa` + `MeResponse.mfa_required`/`mfa_enforced=false`; login menulis `MFA_BYPASS`; tanpa mekanisme faktor | Implementasi MFA (TOTP/WebAuthn) sebelum pilot |
| OD-20 retensi/deletion | OPEN | Deactivate-only; tanpa hard-delete/export; reaktivasi via operator bootstrap token + audit | Proses retensi/export workspace |
| OD-03 aturan pajak/faktur | OPEN | `tax_code` referensi data saja; tanpa tarif/mesin pajak | Modul pajak/faktur R1 |
| OD-02 costing/negative stock | OPEN | Item tanpa field costing/valuation | Modul inventory/valuation R1 |
| OD-24 Python minor | OPEN | CI/image 3.14.11; dev runner 3.12 (`TODO-DECISION(OD-24)` di `pyproject.toml`) | Keputusan final versi Python |
| Q5 angka keamanan (session TTL, idle, rate limit, password policy) | OPEN | Config/env placeholder; production fail-closed wajib env eksplisit + `cookie_secure=true` | Nilai produksi sebelum pilot |
| Q6 mekanisme undangan | OPEN | Token/link one-time ditampilkan admin (tanpa email/SMTP) | Integrasi email bila dibutuhkan |
| Q7 scope uniqueness kode master | OPEN | Komposit `(workspace_id, company_id, code)` | Konfirmasi PO |
| Q9 taksonomi role (Company Admin/IT Admin) | OPEN | Seed 8 role FR-002 AC-2 sebagai skeleton | Matriks izin final |

## 7. Sisa risiko & tindak lanjut

- **Keputusan PO** diperlukan untuk N-8 (envelope list), N-9 (`Idempotency-Key` invite / `If-Match`), Q9 (role taxonomy), Q5 (angka keamanan), OD-04/OD-22.
- **Backlog teknis:** full integration suite di PostgreSQL 18 + RLS (N-5), rate limiter shared store (N-6), audit DB-level trigger/grant (N-7), e2e cross-tenant deny, `If-Match` optimistic concurrency.
- **CI remote belum dieksekusi** pada sesi ini (hanya verifikasi lokal + konfigurasi CI); job backend (PostgreSQL 18.7), frontend build, dan e2e sudah didefinisikan di `.github/workflows/ci.yml`.
- **OD OPEN** tetap tidak diputuskan agent; semua ditandai `TODO-DECISION` dan terdokumentasi.
- **TS-13** (backup restore) adalah exit gate R0 terpisah (task backup/deploy).
- Commit per step sudah ada di branch lokal `main` (34+ commit); **merge/PR menunggu persetujuan manusia**.

## 8. Lessons (disalin ke `docs/ecc/lessons.md`)

- `2026-12-28 | T-20261228-r0-foundation-workspace-auth | Validasi field (mis. ISO currency) wajib ada di skema update, bukan hanya create | Tambahkan test PATCH invalid untuk setiap resource master sebelum review`
- `2026-12-28 | T-20261228-r0-foundation-workspace-auth | Landing setelah login harus permission-aware; role non-admin tidak boleh diarahkan ke halaman yang butuh permission lain | Gunakan visibleNav/permission-based redirect + test e2e per role`
- `2026-12-28 | T-20261228-r0-foundation-workspace-auth | Status membership aktif harus diverifikasi di setiap request auth, bukan hanya saat login | Cek membership + tenant di dependency sesi; tambah test negatif`
- `2026-12-28 | T-20261228-r0-foundation-workspace-auth | Test yang meng-override dependency auth tidak membuktikan jalur HTTP nyata (kasus reaktivasi lolos palsu) | Tambah minimal satu test HTTP penuh tanpa override get_current_scope untuk alur kritis`
- `2026-12-28 | T-20261228-r0-foundation-workspace-auth | Migration drift tersembunyi saat test memakai create_all metadata | Tambah migration smoke test: alembic upgrade head lalu panggil endpoint nyata`
- `2026-12-28 | T-20261228-r0-foundation-workspace-auth | Scope company dalam satu workspace wajib difilter di semua query (company/branch/user/role), bukan hanya workspace_id | Terapkan filter company_id + test negatif lintas company`

## 9. Gate 2 checklist

- [x] `/ecc-review` = APPROVE (`03-review.md`, Round 3, 28 Desember 2026)
- [x] DoD AGENTS.md §6 lulus:
  - [x] Kode sesuai plan; deviasi tercatat (§5 + `01-plan.md` §11–§14)
  - [x] Unit + integration + frontend + e2e lulus (73 backend, 18 frontend, 3 e2e)
  - [x] Permission/tenant-scope test ada untuk endpoint baru (TS-01)
  - [x] Audit event untuk aksi sensitif (FR-100; termasuk export audit)
  - [x] Migration Alembic bersih naik/turun (`0001`–`0007`)
  - [x] Lint + type check + scan dependensi lulus (lokal; CI didefinisikan)
  - [x] Business rule menyebut ID sumber (FR/US/INV/OD/ADR)
  - [x] Dokumen diperbarui (data dictionary, API index, mockups registry, plan logs)
- [x] Audit event untuk aksi sensitif ada
- [x] Dokumen diperbarui bila contract berubah (`docs/api/openapi-r0.json`, data dictionary)
- [x] Tidak ada blocking TODO-DECISION untuk merge (semua OD OPEN berupa seam + default aman + `TODO-DECISION`)
- [ ] **Menunggu persetujuan manusia untuk merge/PR (no silent approval)** — GATE 2 READY, menunggu keputusan PO/owner
