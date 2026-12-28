# Laporan Task — T-20261229-r0-documents-storage

| Field | Nilai |
|---|---|
| Task ID | T-20261229-r0-documents-storage |
| Tanggal selesai | 29 Desember 2026 |
| Review | APPROVE (`03-review.md`, Review Round 3, 29 Desember 2026) |
| Stage | LAPORAN (Gate 2) |
| Status | **GATE 2 READY** — menunggu persetujuan manusia untuk merge/PR |

## 1. Ringkasan

Task ini membangun **document storage R0** (FR-090) sesuai brief `00-brief.md` dan plan `01-plan.md` yang disetujui Gate 1: migration `0008_documents` (`document`, `document_version`, `document_link` seam R1), adapter storage `LocalDiskStorage` + protocol (ARD §9.1; key UUID server-side, traversal guard, SHA-256), API `/api/v1/documents` (upload multipart idempoten dengan `Idempotency-Key`, list `{data,meta}`, detail + audit `view`, versions, download streaming terautentikasi + audit `download`, PATCH metadata, deactivate command tanpa DELETE), permission resource `document.*` + seed role skeleton, dan UI `SCR-DOCLIB-01` Document Library (permission-aware, i18n Indonesia, state loading/empty/error/permission). Dua putaran fix-cycle review (BLOCK → fix) diselesaikan sampai verdict **APPROVE** dengan seluruh temuan blocking tertutup dan diuji. Seluruh pekerjaan berjalan via ECC dengan commit atomik; Gate 2 menunggu persetujuan manusia sebelum merge/PR (no silent approval).

## 2. Requirement terpenuhi

| Ref | Acceptance criteria | Bukti (test/file) |
|---|---|---|
| FR-090 AC-1 | Upload, metadata, version, classification, access control | `modules/documents/*`; `0008_documents.py`; `test_documents.py`; `DocumentsView.tsx`; classification metadata (`TODO-DECISION(OD-21)`); daftar versi via `GET /{id}/versions` |
| FR-090 AC-2 | File checksum & file type validation | SHA-256 server-side (`storage.py`, `service.py`); allowlist MIME + magic-byte PDF/PNG/JPEG; test `test_upload_validation_inv29`, `test_upload_rejects_magic_byte_mismatch` |
| FR-090 AC-3 | Malware scanning bila tersedia | Seam `malware_scan_status=NOT_SCANNED` + flag `malware_scan_enabled`; fail-closed 503 bila flag aktif tanpa engine; test `test_malware_scan_flag_fails_closed` |
| FR-090 AC-4 | Attachment ditautkan ke transaksi | Seam tabel `document_link` (R1 per `docs/08` §6.K); R0 storage saja |
| FR-090 AC-5 | Delete mengikuti retention/legal hold | Deactivate-only + kolom seam `retention_policy`/`legal_hold`; tanpa DELETE (test 405); `TODO-DECISION(OD-20)` |
| FR-090 AC-6 | Audit download/view untuk dokumen restricted | Audit `upload`/`view`/`download`/`update`/`deactivate` lengkap field; default aman semua download diaudit; test audit |
| INV-29 | Upload validation, endpoint terautentikasi, bukan path publik | `storage.py` traversal guard; bounded read `max_upload_bytes + 1`; upload/download via endpoint + permission + CSRF; `storage_key` tidak diekspos; `RequestBodyLimitMiddleware` 413; test |
| INV-01/06/11/25/26/27 | Metadata scope; idempotency; command-only status; scope session; guard; audit append-only | Test `test_documents.py`; `TODO-DECISION` & sitasi di kode |
| INV-32/33/35 | Tanpa dependency baru; tanpa klaim berlebih; via ECC | Hanya stdlib; badge `NOT_SCANNED` + catatan OD; artefak ECC lengkap |
| TS-01 | Tenant isolation & RBAC | Test 403 tanpa `document.view` (list/detail/versions), 403 aksi tanpa izin, 404 lintas workspace/company untuk semua endpoint `{id}` termasuk deactivate; e2e role terbatas 403 |

## 3. Files changed (12 commit task)

| Modul | File | Jenis |
|---|---|---|
| Backend core | `backend/app/core/{config,security}.py`, `backend/app/main.py`, `backend/app/models_registry.py` | modify |
| Permission | `backend/app/modules/identity/permission_registry.py` | modify |
| Documents | `backend/app/modules/documents/{__init__,storage,models,schemas,repository,service,router}.py` | new |
| Migration | `backend/migrations/versions/0008_documents.py` | new |
| Backend tests | `tests/unit/{test_documents_storage,test_permission_registry,test_config_and_errors}.py`, `tests/integration/{test_documents,test_migration_schema}.py` | new/modify |
| Infra | `infra/compose/docker-compose.dev.yml`, `.env.example`, `.gitignore` | modify |
| Frontend | `frontend/lib/{types,i18n,permissions,mocks/handlers}.ts`, `frontend/features/documents/DocumentsView.tsx`, `frontend/app/(workspace)/documents/page.tsx` | new/modify |
| Frontend tests | `frontend/tests/components/DocumentsView.test.tsx`, `frontend/tests/lib/{mocks-contract,i18n-permissions}.test.ts`, `frontend/tests/e2e/{r0-documents,r0-foundation}.spec.ts` | new/modify |
| Docs | `docs/api/{openapi-r0.json,README.md}`, `docs/data-dictionary/README.md`, `docs/ux/mockups/README.md`, `docs/ecc/T-20261229-r0-documents-storage/{00-brief,01-plan,03-review,04-laporan}.md`, `docs/ecc/lessons.md` | new/modify |

## 4. Bukti kualitas

| Item | Hasil |
|---|---|
| Unit test backend | Total suite **92 passed** (adapter storage, permission registry, config guard, migration smoke) |
| Integration test | Termasuk dalam 92 passed — `test_documents.py` (upload/list/detail/versions/download/update/deactivate, idempotency replay/409, permission 403, cross-tenant/company 404, validasi INV-29, magic-byte, malware fail-closed, transisi invalid, cleanup file, race idempotency, body limit 413) |
| Frontend test | **24 passed** (8 file; Vitest + RTL) |
| E2E | **5 passed** (Playwright: documents upload→detail/version→download+checksum→deactivate; limited role 403; 3 e2e R0 sebelumnya) |
| TS-xx mapping | TS-01 lulus; TS-13 task backup terpisah; TS-14 tidak berlaku |
| Lint/type check | Backend `ruff check .` OK, `mypy app` OK; Frontend `eslint` OK, `tsc --noEmit` OK, `next build` OK |
| Dependency scan | Tidak ada dependency baru (stdlib); `pip-audit`/`npm audit` CI tetap berlaku; compose config OK |
| Migration (naik/turun) | `alembic upgrade head → downgrade base → upgrade head` OK (SQLite lokal; CI PG 18.7) |
| OpenAPI | `docs/api/openapi-r0.json` 54 path; `POST /documents` respons 200/201/422; `Idempotency-Key` required |
| Review | `/ecc-review` **APPROVE** Round 3 (`03-review.md`) |

## 5. Deviasi dari plan

| Deviasi | Alasan | Dampak |
|---|---|---|
| Upload memakai bounded in-memory read (`max_upload_bytes + 1`), bukan streaming penuh | Idempotency/payload hash butuh checksum sebelum simpan; pola sama dengan import CSV; memori dibatasi config | Aman selama nilai Q10 produksi ditetapkan PO |
| Download **streaming** (`StreamingResponse` chunk 64KB) | Diperbaiki pada fix-cycle round 2 (R2-04) — sekarang sesuai plan S-3 | — |
| Magic-byte hanya PDF/PNG/JPEG; `text/plain`/`text/csv` allowlist header | Validasi konten teks tidak punya signature; risiko residual dicatat | Risiko rendah (disajikan attachment) |
| Belum ada endpoint unggah versi baru (hanya versi 1 + daftar versi) | Brief §3 membatasi scope "version list"; deferral R1 | Perlu konfirmasi PO bila AC-1 mencakup unggah versi baru di R0 |
| `description` tanpa batas panjang (hanya middleware body) | Saran LOW review F#5 | Backlog follow-up |
| `If-Match` optimistic concurrency belum diimplementasikan | Deviasi dicatat sejak R2-11 | Backlog / OPEN QUESTION sebelum R1 |
| Request chunked tanpa `Content-Length` tidak dibatasi middleware (handler tetap bounded read) | Saran LOW R2-10; cap ingress produksi tetap diperlukan | Residual LOW |
| `frontend/AGENTS.md`/generated files seperti task sebelumnya | Generator Next.js | Tidak berdampak fungsional |

## 6. TODO-DECISION & open decisions

| OD / Pertanyaan | Status | Default aman di kode | Perlu keputusan sebelum |
|---|---|---|---|
| OD-20 retensi/deletion | OPEN | Deactivate-only; kolom seam `retention_policy`/`legal_hold`; tanpa purge/DELETE | Proses retensi/purge workspace & dokumen |
| OD-21 klasifikasi/routing | OPEN | `classification` metadata opsional; tanpa routing/masking | Kebijakan kelas data / R2 routing |
| Q10 batas upload & MIME | OPEN | Config/env placeholder (`max_upload_bytes`, `allowed_upload_mimes`, `document_storage_root`); production guard mewajibkan env eksplisit | Nilai produksi sebelum pilot |
| Malware engine (FR-090 AC-3) | OPEN | Seam `NOT_SCANNED` + flag fail-closed 503 bila aktif tanpa engine | Integrasi AV atau tetap seam |
| Q9 taksonomi role | OPEN | Seed permission `document.*` per role = skeleton | Matriks izin final |
| ACL per-dokumen / attachment transaksi | R1/R2 | Seam `document_link` + permission `document.*`; tanpa ACL enforcement penuh | R1/R2 (FR-063 AC-1; INV-21) |
| S3 adapter | Nanti (ARD §9.1 "when needed") | Protocol adapter + LocalDiskStorage | Bila kebutuhan object storage muncul |

## 7. Sisa risiko & tindak lanjut

- **Backlog LOW review Round 3 (F#1–F#7):** cleanup file commit-aware (F#1), tutup file handle bila audit/commit gagal (F#2), validasi konten MIME teks (F#3), endpoint unggah versi baru/konfirmasi PO (F#4), batas panjang `description` (F#5), `If-Match`/optimistic concurrency (F#6), contract test MSW endpoint documents (F#7).
- **Residual:** upload bounded in-memory (bukan streaming penuh), middleware body limit hanya dari `Content-Length` (chunked mengandalkan bounded read + cap proxy produksi), magic-byte parsial.
- **Nilai produksi Q10 (max upload/MIME/storage root)** wajib ditetapkan PO; production guard menolak start bila env Q10/Q5 tidak diset.
- **Integrasi PostgreSQL 18 + RLS penuh** masih backlog lintas task (suite integrasi lokal SQLite; CI PG untuk migration smoke + e2e).
- **CI remote belum dijalankan**; verifikasi lokal lengkap.
- **Attachment transaksi (FR-090 AC-4)** baru seam `document_link` — R1.

## 8. Lessons (disalin ke `docs/ecc/lessons.md`)

- `2026-12-29 | T-20261229-r0-documents-storage | Upload file wajib bounded read / streaming dengan batas ukuran dari config, checksum dihitung terbatas; download gunakan StreamingResponse | Jangan pernah read() tanpa batas pada upload; pakai pola bounded read seperti import CSV`
- `2026-12-29 | T-20261229-r0-documents-storage | Idempotency payload hash harus mencakup seluruh field input (termasuk metadata opsional) dan cleanup file harus commit-aware | Hash canonical semua field form; hapus file hanya bila transaksi belum commit`
- `2026-12-29 | T-20261229-r0-documents-storage | Validasi whitespace/length field harus eksplisit di service sebelum DB (PostgreSQL menolak panjang berlebih dengan 500) | Tambah test negatif whitespace dan max_length untuk field teks/header`
- `2026-12-29 | T-20261229-r0-documents-storage | Test permission/cross-tenant harus mencakup semua endpoint (termasuk versions & deactivate), bukan hanya sebagian | Buat matriks endpoint x aksi (403) + endpoint x tenant (404) di test`
- `2026-12-29 | T-20261229-r0-documents-storage | Config keamanan baru (mis. Q10) harus masuk production guard dan mock kontrak frontend harus sinkron dengan seed permission | Perbarui PRODUCTION_REQUIRED_ENV + mocks/contract test setiap menambah config/permission`

## 9. Gate 2 checklist

- [x] `/ecc-review` = APPROVE (`03-review.md`, Review Round 3, 29 Desember 2026)
- [x] DoD AGENTS.md §6 lulus:
  - [x] Kode sesuai plan; deviasi tercatat (§5 + `01-plan.md` §12–§13)
  - [x] Unit + integration + frontend + e2e lulus (92 backend, 24 frontend, 5 e2e)
  - [x] Permission/tenant-scope test untuk endpoint dokumen (TS-01)
  - [x] Audit event untuk aksi sensitif (upload/view/download/update/deactivate)
  - [x] Migration `0008` bersih naik/turun
  - [x] Lint + type check + scan dependensi lulus (lokal; CI tetap berjalan)
  - [x] Business rule menyebut ID sumber (FR-090/INV-29/OD-20/OD-21/Q10/ARD §9.1)
  - [x] Dokumen diperbarui (OpenAPI 54 path, data dictionary, mockups registry)
- [x] Audit event untuk aksi sensitif ada
- [x] Dokumen diperbarui bila contract berubah
- [x] Tidak ada blocking TODO-DECISION untuk merge (OD-20/OD-21/Q10/Q9 berupa seam + default aman + `TODO-DECISION`)
- [ ] **Menunggu persetujuan manusia untuk merge/PR (no silent approval)** — GATE 2 READY
