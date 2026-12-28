# Laporan Task — T-20261229-r0-system-health

| Field | Nilai |
|---|---|
| Task ID | T-20261229-r0-system-health |
| Tanggal selesai | 29 Desember 2026 |
| Review | APPROVE (`03-review.md`, Round 2, 29 Desember 2026) |
| Stage | LAPORAN (Gate 2) |
| Status | **GATE 2 READY** — menunggu persetujuan manusia untuk merge/PR |

## 1. Ringkasan

Task ini membangun **System Health R0** (FR-101) sesuai brief `00-brief.md` dan plan `01-plan.md` yang disetujui Gate 1: modul backend `system_health` tanpa migration/tabel baru yang mengevaluasi 8 komponen (database `SELECT 1`, storage dokumen writable, version faktual; queue/ai_runtime/cloud_connection/backup/license = `NOT_CONFIGURED` + `TODO-DECISION(OD-07/08/09/18/23)`, INV-33), agregasi status `DOWN > DEGRADED > OK`, redaksi secrets pada diagnostic export (INV-28), audit `export` entity `system_health` (FR-100/INV-27), `security_event HEALTH_CRITICAL` saat komponen DOWN (FR-101 AC-4; pengiriman notifikasi defer FR-082/R1), permission `system.view`/`system.export` (skeleton Owner/Admin — Q9), serta UI `SCR-HEALTH-01` permission-aware + i18n Indonesia dengan state loading/empty/error/permission. Satu putaran fix-cycle review (BLOCK → fix F#1 HIGH + F#2–F#6) diselesaikan sampai verdict **APPROVE**. Seluruh pekerjaan via ECC dengan commit atomik; Gate 2 menunggu persetujuan manusia sebelum merge/PR (no silent approval).

## 2. Requirement terpenuhi

| Ref | Acceptance criteria | Bukti (test/file) |
|---|---|---|
| FR-101 AC-1 | Health page menampilkan database, storage, queue, AI runtime, cloud connection, backup, license, version status | 8 komponen (`service.py`); `test_system_health.py`; `SystemHealthView.tsx`; `GET /api/v1/system/health` |
| FR-101 AC-2 | Membedakan degraded dari down | Enum `OK/DEGRADED/DOWN/NOT_CONFIGURED`; `_aggregate`; storage DEGRADED/DOWN test; badge warna di UI |
| FR-101 AC-3 | Diagnostic export tidak menyertakan secrets | `_redacted_config` allowlist + `_mask_database_url` (userinfo & query) + `mask_sensitive`; test `test_diagnostics_redacts_secrets`, `test_mask_database_url`, `test_diagnostics_audited_and_redacted` |
| FR-101 AC-4 | Alert critical diteruskan ke admin | `security_event HEALTH_CRITICAL` saat DOWN (best-effort, tidak menggagalkan laporan); tampil di halaman; pengiriman notifikasi defer FR-082 (R1) — dicatat |
| FR-100 AC-1; INV-27 | Diagnostic export = aksi `export` teraudit | `router.py` menulis `AuditEvent(action="export", entity="system_health")`; test integrasi + e2e |
| INV-28 | Secrets tidak bocor di diagnostik | Test negatif (tidak ada password/token/secret), masking URL DB |
| INV-33 | Status faktual, tanpa klaim | Komponen belum ada = `NOT_CONFIGURED`; tanpa ambang latensi/klaim performa |
| INV-25/26 | Endpoint terautentikasi + permission server-side | 401 tanpa sesi, 403 tanpa `system.view`/`system.export`; guard dependency |
| INV-16/32/35 | Tanpa migration/tabel/dependency baru; via ECC | Tidak ada file migration baru; hanya stdlib; artefak ECC lengkap |
| TS-01 | Tenant isolation & RBAC | Test permission 401/403 kedua endpoint + e2e role terbatas 403 |

## 3. Files changed (9 commit eksekusi + fix-cycle)

| Modul | File | Jenis |
|---|---|---|
| Backend core | `backend/app/core/config.py` (`app_version`), `backend/app/main.py` | modify |
| Permission | `backend/app/modules/identity/permission_registry.py` (resource `system` + seed skeleton) | modify |
| System health | `backend/app/modules/system_health/{__init__,schemas,service,router}.py` | new |
| Backend tests | `backend/tests/unit/{test_system_health_service,test_permission_registry}.py`, `backend/tests/integration/test_system_health.py` | new/modify |
| Frontend | `frontend/lib/{types,i18n,permissions,mocks/handlers}.ts`, `frontend/features/system-health/SystemHealthView.tsx`, `frontend/app/(workspace)/settings/system-health/page.tsx` | new/modify |
| Frontend tests | `frontend/tests/components/SystemHealthView.test.tsx`, `frontend/tests/e2e/r0-system-health.spec.ts`, `frontend/tests/lib/{mocks-contract,i18n-permissions}.test.ts` | new/modify |
| Docs | `docs/api/{openapi-r0.json,README.md}` (56 path), `docs/data-dictionary/README.md`, `docs/ux/mockups/README.md` (`SCR-HEALTH-01` TANPA MOCKUP), `docs/ecc/T-20261229-r0-system-health/{00-brief,01-plan,03-review,04-laporan}.md`, `docs/ecc/lessons.md` | new/modify |

## 4. Bukti kualitas

| Item | Hasil |
|---|---|
| Unit test backend | **106 passed** total suite (8 unit + 5 integrasi system health, termasuk jalur DB gagal/rusak, redaksi query URL, storage variants, agregasi, alert) |
| Integration test | Termasuk dalam 106 — 401/403 matrix, diagnostik teraudit & ter-redaksi, evaluator raise → 200 DOWN |
| Frontend test | **30 passed** (9 file; Vitest + RTL) — 6 test SystemHealthView (owner/viewer/permission/loading/empty/error) |
| E2E | **7 passed** (Playwright: 2 system health + 2 documents + 3 foundation) |
| Lint/type check | Backend `ruff check .` OK, `mypy app` OK; Frontend `eslint` OK, `tsc --noEmit` OK, `next build` OK |
| Dependency scan | Tidak ada dependency baru (stdlib saja); pin existing tetap |
| Migration | Tidak ada migration baru (sesuai plan; tanpa tabel baru) |
| OpenAPI | `docs/api/openapi-r0.json` 56 path (+2 endpoint system health) |
| Review | `/ecc-review` **APPROVE** Round 2 (`03-review.md`) |

## 5. Deviasi dari plan

| Deviasi | Alasan | Dampak |
|---|---|---|
| Health deployment-level tanpa filter tenant | Brief §8 disetujui Gate 1; health infrastruktur bersama | Kontrak endpoint tetap terautentikasi + permission |
| `NOT_CONFIGURED` ditambahkan ke model status di luar literal AC-2 | Kejujuran status R0 (INV-33) | Disetujui Gate 1; ditampilkan di UI |
| Alert critical hanya `security_event` + halaman | FR-082 notification center R1 | Tidak ada notifikasi proaktif di R0 — deferral tercatat |
| Satu `security_event HEALTH_CRITICAL` per komponen DOWN per request | Implementasi sederhana R0 | Tanpa dedupe/backoff — backlog |
| Diagnostik saat DB DOWN gagal 500 (audit export fail-closed) | Audit diwajibkan untuk export (FR-100/INV-27) | Belum ada test pengunci/dokumentasi — backlog R2-7 |
| Tanpa ambang latensi/angka performa | TIDAK DITEMUKAN di dokumen (INV-33; AGENTS §4) | Status berbasis keterjangkauan |

## 6. TODO-DECISION & open decisions

| OD / Q | Status | Default aman di kode | Perlu keputusan sebelum |
|---|---|---|---|
| OD-07 ai_runtime | BLOCKED-by-benchmark | `NOT_CONFIGURED` + detail OD | Aktivasi AI lokal / klaim performa |
| OD-08 backup | OPEN | `NOT_CONFIGURED` + detail OD | Task FR-102 / RPO-RTO |
| OD-09 license | OPEN | `NOT_CONFIGURED` + detail OD | FR-103 entitlement |
| OD-18 cloud_connection | OPEN | `NOT_CONFIGURED` + detail OD | Scope offline/cloud |
| OD-23 queue | OPEN | `NOT_CONFIGURED` + detail OD | Runtime job queue/ADR-013 |
| Q9 IT Admin role | OPEN | `system.view/export` Owner/Admin hanya (skeleton) | Matriks role final / akses health IT Admin |
| OD-24 versi Python | OPEN | Ditampilkan faktual (informasional) | Keputusan pin Python |

## 7. Sisa risiko & tindak lanjut

- **Backlog LOW review Round 2 (R2-1..R2-7):** 401 diagnostics test (R2-2), hardening `_mask_database_url` untuk URL port invalid (R2-3), sertakan aktor/workspace pada `HEALTH_CRITICAL` (R2-4), konfirmasi minimisasi `document_storage_root`/host DB saat Q9 (R2-5), rekonsiliasi angka log A-2 (R2-6), dokumentasi/test perilaku diagnostics saat DB down (R2-7).
- **Residual:** dedupe/backoff alert belum ada; pengiriman notifikasi defer FR-082; komponen NOT_CONFIGURED akan berubah saat task FR-102/FR-103/OD-23/OD-07/OD-18 selesai.
- **Integrasi PostgreSQL 18 + RLS penuh** tetap backlog lintas task (suite integrasi lokal SQLite; CI PG migration smoke + e2e).
- **CI remote belum dijalankan** pada sesi ini; verifikasi lokal lengkap.

## 8. Lessons (disalin ke `docs/ecc/lessons.md`)

- `2026-12-29 | T-20261229-r0-system-health | Health check harus tetap mengembalikan status DOWN saat DB/session gagal; penulisan audit/alert harus best-effort dengan rollback agar tidak menjadi 500 | Bungkus evaluator + penulisan alert dengan try/except + safe rollback; test session rusak`
- `2026-12-29 | T-20261229-r0-system-health | Redaksi kredensial URL DB harus mencakup query string dan seluruh parsing dibungkus fail-closed | Mask query keys sensitif + try/except seluruh masking; test URL query credentials`
- `2026-12-29 | T-20261229-r0-system-health | Komponen sistem yang belum ada di stack harus dilaporkan NOT_CONFIGURED, bukan OK (INV-33) | Gunakan enum status eksplisit + detail OD terkait`
- `2026-12-29 | T-20261229-r0-system-health | State UI (loading/empty/error/permission) wajib ada test-nya sesuai docs/06 §4.4 | Tambah test loading/empty/error/permission per view`
- `2026-12-29 | T-20261229-r0-system-health | E2E harus memverifikasi seluruh komponen/field yang dijanjikan step plan, bukan hanya sebagian | Loop seluruh komponen + assertion field redaksi`

## 9. Gate 2 checklist

- [x] `/ecc-review` = APPROVE (`03-review.md`, Round 2, 29 Desember 2026)
- [x] DoD AGENTS.md §6 lulus:
  - [x] Kode sesuai plan; deviasi tercatat (§5 + `01-plan.md` §12)
  - [x] Unit + integration + frontend + e2e lulus (106 backend, 30 frontend, 7 e2e)
  - [x] Permission/tenant-scope test untuk endpoint baru (TS-01)
  - [x] Audit event untuk aksi sensitif (diagnostic export `export`)
  - [x] Tanpa migration/tabel baru (sesuai plan)
  - [x] Lint + type check + scan dependensi lulus
  - [x] Business rule menyebut ID sumber (FR-101/INV-27/28/33/OD-07..23/Q9)
  - [x] Dokumen diperbarui (OpenAPI 56 path, data dictionary, mockups registry)
- [x] Audit event untuk aksi sensitif ada
- [x] Dokumen diperbarui bila contract berubah
- [x] Tidak ada blocking TODO-DECISION untuk merge (OD-07/08/09/18/23 + Q9 berupa seam + default aman + `TODO-DECISION`)
- [ ] **Menunggu persetujuan manusia untuk merge/PR (no silent approval)** — GATE 2 READY
