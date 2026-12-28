# Implementation Plan — T-20261229-r0-documents-storage

| Field | Nilai |
|---|---|
| Task ID | T-20261229-r0-documents-storage |
| Tanggal | 29 Desember 2026 |
| Brief | docs/ecc/T-20261229-r0-documents-storage/00-brief.md |
| Stage | PLAN (Gate 1) |
| Status | DISETUJUI — Gate 1 ACC (SETUJU) oleh user/PO, 29 Desember 2026; fix-cycle review round 1 selesai |

## 1. Ringkasan pendekatan

Backend-first mengikuti pola R0 yang sudah ada: migration `0008_documents` → storage adapter (`LocalDiskStorage` + protocol, ARD §9.1) → API `/api/v1/documents` (upload multipart idempoten, list `{data,meta}`, download stream terautentikasi, update metadata, deactivate command tanpa DELETE) dengan permission resource `document.*` dan audit upload/version/deactivate/download/view (FR-100 AC-1; ARD §10.4). Semua baris tenant-owned membawa `workspace_id`/`company_id` dari session (INV-25); file hanya disajikan via endpoint terautentikasi (INV-29; ARD §9.1). UI `SCR-DOCLIB-01` dikerjakan di Lane Aman setelah sync point SP-1, memakai kontrak API yang sama (docs/05; docs/08 §2 poin 3).

**Aturan eksekusi lane (wajib):**
- **Lane Suci = serial**: S-1 → S-4 berurutan, satu task = satu commit (pesan commit menyebut Task ID + FR/INV).
- **Lane Aman = paralel hanya setelah SP-1** (S-1..S-4 DONE + CI lokal hijau).
- Step gagal test = tidak commit (fail-closed; docs/07 §3).

## 2. Step plan — Lane Suci (Serial)

| # | Step (task atomik) | File | Test/bukti | Perintah verifikasi | Status |
|---|---|---|---|---|---|
| S-1 | **Config + permission registry + migration 0008**: `core/config.py` tambah `document_storage_root` (default `./data/documents`), `max_upload_bytes` (placeholder dev 10 MB — `TODO-DECISION(Q10)` nilai produksi dari PO), `allowed_upload_mimes` (placeholder dev: pdf/png/jpeg/txt/csv — `TODO-DECISION(Q10)`), `malware_scan_enabled=false` (FR-090 AC-3 seam); `permission_registry.py` tambah resource `"document"` + seed role skeleton (owner/admin penuh; finance/sales/purchasing `view/create`; auditor `view/export`; operations/warehouse `view` — **Q9 skeleton**, bukan matriks final); migration `0008_documents.py` buat `document`, `document_version`, `document_link` (kolom seam `retention_policy?`, `legal_hold` default false — **OD-20**; `classification?` — **OD-21**) | `backend/app/core/config.py`, `backend/app/modules/identity/permission_registry.py`, `backend/migrations/versions/0008_documents.py`, `backend/tests/unit/test_permission_registry.py` (baru), perluasan `backend/tests/integration/test_migration_schema.py` (exercis tabel documents setelah `alembic upgrade head`) | `pytest -o addopts="" -q`; `alembic upgrade head → downgrade base → upgrade head` (SQLite); migration smoke PG-ready (`KERJAI_TEST_DATABASE_URL`) | `pytest tests/unit -q`, `alembic upgrade head`, `alembic downgrade base` | READY · TODO-DECISION(OD-20, OD-21, Q9, Q10) |
| S-2 | **Storage adapter + models/schemas/repository**: `modules/documents/storage.py` — `StorageAdapter` protocol (`save(stream, expected_mime) -> StoredFile{key,size,checksum}`; `open(key) -> BinaryIO`) + `LocalDiskStorage` (key = UUID path di bawah root; **storage_key tidak pernah dari user**; path-traversal guard; checksum SHA-256 saat streaming); `models.py` (`Document`, `DocumentVersion`, `DocumentLink` — status ACTIVE/INACTIVE, `malware_scan_status` default `NOT_SCANNED`); `schemas.py` (DTO upload/metadata/version/link); `repository.py` scope-aware (workspace+company filter seperti master_data) | `backend/app/modules/documents/{storage,models,schemas,repository}.py`, `backend/tests/unit/test_documents_storage.py` | Unit: adapter save/open/checksum; root traversal ditolak; repository scope deny (unit-level helper) | `pytest tests/unit -q` | READY |
| S-3 | **Service + router API `/api/v1/documents`**: upload multipart (wajib `Idempotency-Key`; replay key+payload sama → dokumen yang sama; key dipakai payload beda → `409 IDEMPOTENCY_CONFLICT` — docs/05 §2/§7; INV-06), list `{data,meta}` + filter `q`/`status`, `GET /{id}` (audit `view`), `GET /{id}/download` (stream; permission `document.export`; header Content-Disposition + `X-Checksum-SHA256`; audit `download` — default aman semua download, FR-090 AC-6), `PATCH /{id}` metadata (audit `update`), `POST /{id}/deactivate` (command + reason + audit; tanpa DELETE — **OD-20**), `GET /{id}/versions`. Validasi INV-29: MIME allowlist + max size (422 `VALIDATION_FAILED` sebelum menyimpan), `malware_scan_status=NOT_SCANNED` + flag (**OD-22-adjacent; FR-090 AC-3**). Router memakai `permission_guard("document.*", get_current_scope)`; scope hanya dari session (INV-25/26) | `backend/app/modules/documents/{service,router}.py`, `backend/app/main.py` (include router), `backend/tests/integration/test_documents.py` | Integration: upload happy (201 + metadata + checksum + file tersimpan); replay idempoten (200, id sama); key dipakai payload beda → 409; MIME invalid → 422; size melebihi (fixture kecil) → 422; download stream byte sama + audit `download` ada; `GET /{id}` audit `view`; cross-tenant download/get → 404; permission denied per endpoint (view/create/update/export/admin); deactivate → INACTIVE + download 404 + audit; update metadata teraudit; versi tercatat | `pytest tests/integration/test_documents.py -q` | READY |
| S-4 | **Infra + docs**: compose volume untuk storage root (`kerjai_documents:/app/data/documents`), `.env.example` tambahan, OpenAPI snapshot (`docs/api/openapi-r0.json`), `docs/api/README.md` (jumlah path), `docs/data-dictionary/README.md` (tabel documents) | `infra/compose/docker-compose.dev.yml`, `.env.example`, `docs/api/*`, `docs/data-dictionary/README.md` | `docker compose config --quiet`; snapshot OpenAPI berisi path documents; pip-audit tetap bersih (tanpa dependency baru — stdlib `hashlib`/`uuid`) | `docker compose -f infra/compose/docker-compose.dev.yml config --quiet`, `pip-audit -r requirements.txt` | READY |

**Sync point SP-1:** S-1..S-4 DONE + CI lokal hijau → Lane Aman boleh dimulai.

## 3. Step plan — Lane Aman (Paralel, setelah SP-1)

| # | Step (task atomik) | File | Test/bukti | Perintah verifikasi | Status |
|---|---|---|---|---|---|
| A-1 | **Kontrak frontend + MSW**: types `Document`, `DocumentVersion`, `DocumentLink`; i18n keys (`documents.*`); MSW handlers upload/list/detail/download/deactivate/versions sesuai kontrak | `frontend/lib/{types,i18n}.ts`, `frontend/lib/mocks/handlers.ts`, `frontend/tests/lib/mocks-contract.test.ts` (perluasan) | Vitest kontrak; `eslint`/`tsc` | `npm run lint && npm run typecheck && npx vitest run` | READY |
| A-2 | **UI SCR-DOCLIB-01**: `app/(workspace)/documents/page.tsx` + `features/documents/DocumentsView.tsx` (list + upload form + detail/versions + download + deactivate; classification opsional — `TODO-DECISION(OD-21)`; badge `malware_scan_status`; state loading/empty/error/permission; i18n penuh; tanpa logika bisnis di client); nav item `Documents` di `lib/permissions.ts` (`document.view`); nav & landing otomatis permission-aware (INV-26) | `frontend/app/(workspace)/documents/page.tsx`, `frontend/features/documents/DocumentsView.tsx`, `frontend/lib/permissions.ts`, `frontend/tests/components/DocumentsView.test.tsx` | Vitest: render list, upload form muncul sesuai permission, state error/empty, download tombol sesuai `document.export`; `next build` | `npm run lint && npm run typecheck && npx vitest run && npm run build` | READY |
| A-3 | **E2E**: `tests/e2e/r0-documents.spec.ts` — admin login → upload dokumen → list tampil → download (Playwright download event, checksum header) → deactivate → hilang dari list aktif; role terbatas (mis. operations `document.view`) tidak melihat tombol upload; 403 API untuk tanpa izin | `frontend/tests/e2e/r0-documents.spec.ts` | `npx playwright test` → lulus (backend uvicorn + Next dev; PG via `KERJAI_E2E_DATABASE_URL` di CI) | `npx playwright test --reporter=line` | READY |
| A-4 | **Docs registry**: `docs/ux/mockups/README.md` tambah baris `SCR-DOCLIB-01` status `TANPA MOCKUP` (docs/08 §5.1) | `docs/ux/mockups/README.md` | diff review | manual | READY |

## 4. Kontrak interface (draft; final via OpenAPI snapshot)

### 4.1 Endpoint (`/api/v1/documents`; docs/05)

```text
POST /api/v1/documents                                  multipart: file + name + description? + classification?
                                                        header: Idempotency-Key (wajib — INV-06)
                                                        permission: document.create
GET  /api/v1/documents                                  ?q=&status=&page=&page_size=   permission: document.view
GET  /api/v1/documents/{id}                             permission: document.view   (audit: view)
GET  /api/v1/documents/{id}/versions                    permission: document.view
GET  /api/v1/documents/{id}/download                    permission: document.export  (audit: download; stream)
PATCH /api/v1/documents/{id}                            {name?, description?, classification?}  permission: document.update
POST /api/v1/documents/{id}/deactivate                  {reason}   permission: document.admin   (tanpa DELETE — OD-20)
```

Error: `422 VALIDATION_FAILED` (MIME/size/null), `409 IDEMPOTENCY_CONFLICT`, `403 PERMISSION_DENIED` tanpa bocor, `404 NOT_FOUND` lintas tenant/company, `401 UNAUTHENTICATED` — envelope docs/05 §5 dengan `X-Correlation-ID`.

### 4.2 Skema (representatif)

```ts
DocumentRead { id; workspace_id; company_id; branch_id?; name; description?;
               mime_type; size_bytes; checksum_sha256; storage_key(TIDAK diekspos ke client);
               version; status; classification?; malware_scan_status;
               retention_policy?; legal_hold; created_at; updated_at }
DocumentVersionRead { id; document_id; version; size_bytes; checksum_sha256; mime_type;
                      created_by; created_at }
DocumentLinkRead (seam R1) { id; document_id; entity_type; entity_id; created_at }
UploadResponse = DocumentRead
```

### 4.3 Repository/service signatures (representatif)

```python
# modules/documents/storage.py
class StorageAdapter(Protocol):
    def save(self, stream: BinaryIO, *, mime: str) -> StoredFile: ...   # {key,size,checksum}
    def open(self, key: str) -> BinaryIO: ...
class LocalDiskStorage:  # root dari config; key UUID; traversal-safe

# modules/documents/repository.py
class DocumentsRepository:
    def list(self, ws: UUID, co: UUID, *, q: str | None, status: str | None, page: PageParams) -> tuple[list[Document], int]
    def get(self, ws: UUID, co: UUID, document_id: UUID) -> Document | None   # 404 lintas scope
    def add(self, document: Document) -> Document
    def add_version(self, version: DocumentVersion) -> DocumentVersion
    def deactivate(self, ws: UUID, co: UUID, document_id: UUID, reason: str, actor: Actor) -> Document

# modules/documents/service.py
def upload_document(db, scope, *, stream, filename, content_type, metadata, idempotency_key) -> tuple[Document, bool]  # (doc, replayed)
def download_document(db, scope, document_id) -> tuple[Document, BinaryIO]   # audit download
def list_versions(db, scope, document_id) -> list[DocumentVersion]
def update_metadata(db, scope, document_id, data) -> Document
def deactivate_document(db, scope, document_id, reason) -> Document
```

## 5. API & data plan (migration & rollback)

| Migration | Isi | Sumber |
|---|---|---|
| `0008_documents` | `document` (UUID PK, tenant scope, name, description?, mime_type, size_bytes BIGINT, checksum_sha256 CHAR(64), storage_key unique, version int default 1, status, classification?, malware_scan_status default NOT_SCANNED, retention_policy?, legal_hold bool default false, upload_idempotency_key? unique per scope, timestamps/actor/source per INV-01), `document_version` (document_id FK RESTRICT, version, storage_key unique, size, checksum, mime, created_by, created_at), `document_link` (document_id FK RESTRICT, entity_type, entity_id, created_at — seam FR-090 AC-4) | FR-090 AC-1..5; INV-01; ARD §9.1 |

- **Naik:** `alembic upgrade head` per step; **turun:** `alembic downgrade -1`/`downgrade base` tervalidasi (data R0 belum produksi).
- **Kontrak berdampak:** path documents baru (49 → ±55 path OpenAPI); tidak ada breaking change ke endpoint lama.

## 6. Mapping test → TS-xx (docs/06)

| TS | Suite | Dipenuhi |
|---|---|---|
| TS-01 | Tenant isolation & RBAC (gate R0) | `test_documents.py`: cross-tenant/company get/download/list → 404; permission denied per endpoint → 403; scope dari session (INV-25/26); e2e A-3 |
| TS-02..TS-12 | R1/R2/R3/appliance | Tidak berlaku (extraction/RAG = R2 — INV-21/FR-062/063) |
| TS-13 | Backup restore | Out of scope — task FR-102 (dokumen direncanakan backup, FR-102 AC-5) |
| TS-14 | Benchmark | Tidak berlaku — tanpa klaim performa (INV-33) |

Aturan docs/06 §4: test negatif per endpoint (permission/cross-tenant/state invalid), idempotency upload (INV-06), INV-29 negatif (MIME/size), audit event test (FR-100).

## 7. Invarian yang dijaga (docs/03)

| INV | Cara dijaga/test |
|---|---|
| INV-01 | `document`/`document_version` membawa scope, timestamps UTC, actor/source; test field lengkap |
| INV-06 | Upload wajib `Idempotency-Key`; replay = dokumen sama; key dipakai payload beda → 409; test |
| INV-11 | Status hanya via command `deactivate`; tanpa PATCH status generik; tanpa DELETE (OD-20) |
| INV-25/26 | Scope dari session; guard `document.*` per endpoint; storage key tak diekspos; cross-tenant 404; test |
| INV-27 | Audit upload/version/update/deactivate/download/view; append-only; commit bersama transaksi; test |
| INV-29 | MIME allowlist + max size + checksum SHA-256 server-side; serve via endpoint terautentikasi; traversal-safe; test negatif |
| INV-32 | Tidak ada dependency baru (stdlib); pin tetap; scan CI tetap berjalan |
| INV-33 | Badge `malware_scan_status=NOT_SCANNED` — tanpa klaim "aman"/"scanned" |
| INV-35 | ECC penuh; commit atomik menyebut Task ID + FR/INV |

## 8. TODO-DECISION — yang sengaja TIDAK diimplementasikan (OD/Q masih OPEN)

| OD / Q | Default aman dipakai | Lokasi kode |
|---|---|---|
| OD-20 retensi/deletion | Deactivate-only; kolom seam `retention_policy?`/`legal_hold`; tanpa purge job; tanpa DELETE endpoint | `models.py`; `service.py` |
| OD-21 klasifikasi/routing | `classification` metadata opsional; tidak dipakai routing/masking | `models.py`; UI field opsional |
| Q10 (baru) batas ukuran & MIME | `max_upload_bytes` (dev 10 MB) + `allowed_upload_mimes` (dev list) sebagai config placeholder — **PO wajib menetapkan nilai produksi** | `core/config.py`; `.env.example` |
| Malware engine (FR-090 AC-3) | `malware_scan_enabled=false`; `malware_scan_status=NOT_SCANNED`; tanpa dependency AV | `core/config.py`; `models.py` |
| ACL per-dokumen (FR-063 AC-1) | Permission `document.*` saja; tabel `document_link`/ACL = seam; enforcement R1/R2 (INV-21) | `models.py` |
| Q9 taksonomi role | Seed document permission per role = skeleton (owner/admin penuh; finance/sales/purchasing view+create; auditor view+export; operations/warehouse view) | `permission_registry.py` |
| S3 adapter (ARD §9.1 "when needed") | Protocol saja; LocalDiskStorage aktif | `storage.py` |
| Attachment UI (FR-090 AC-4) | `document_link` seam; UI/pemakaian R1 | `models.py` |

**Tidak ada task BLOCKED**: semua area OD OPEN dijalankan sebagai seam + default aman terdokumentasi; berubah BLOCKED hanya bila PO menolak default aman saat Gate 1.

## 9. Blast radius & rollback

- **Terdampak:** modul `documents` baru (backend+frontend), `core/config.py`, `permission_registry.py` (menambah resource — permission list memanjang; role seed skeleton), migration `0008`, compose volume, `.env.example`, OpenAPI/data dictionary. Modul lain tidak diubah (INV-16 aman).
- **Skenario kegagalan:** (1) scope bocor → TS-01 gagal → step tidak commit; (2) traversal/path escape di adapter → unit test gagal; (3) migration gagal → `alembic downgrade -1` + revisi; (4) upload besar menghabiskan disk → max size 422 + compose volume terpisah; (5) scope tumbuh (mis. minta ACL penuh) → kembali `/ecc-prep`.
- **Rollback:** git revert per commit atomik + `alembic downgrade`; feature flag tidak diperlukan (belum ada trafik produksi).

## 10. Gate 1 checklist

- [x] Sitasi FR/US/INV/OD/ADR lengkap (brief §2; plan §2/§6/§7/§8)
- [x] OD ditandai TODO-DECISION, bukan diputuskan (§8; INV-31)
- [x] Dependency: **tidak ada dependency baru** (stdlib `hashlib`, `uuid`, `pathlib`); pin existing tetap (INV-32); `pip-audit`/`npm audit` tetap di CI
- [x] Tidak menyentuh zona terkunci (INV-16) — hanya modul documents baru + registry permission
- [x] Mapping TS-xx lengkap (§6; TS-01 gate)
- [x] Rollback terdefinisi (§9)
- [x] Tidak ada scope di luar brief (§2/§3 hanya brief §3 In scope)
- [x] **Persetujuan eksplisit user/PO atas plan ini (Gate 1) — DISETUJUI 29 Desember 2026 (verdict ACC "SETUJU", catatan OD-20/OD-21/Q10/malware/Q9/seam ACL)**

## 11. Execution Log (diisi saat /ecc-execute)

| Step | Status | File berubah | Test + hasil | Catatan/deviasi |
|---|---|---|---|---|
| S-1 | DONE | `backend/app/core/config.py`, `backend/app/modules/identity/permission_registry.py`, `backend/migrations/versions/0008_documents.py`, `backend/tests/unit/test_permission_registry.py`, `backend/tests/integration/test_migration_schema.py` | `pytest -o addopts="" -q` → 75 passed; `ruff` OK; `mypy` OK; `alembic upgrade/downgrade/upgrade` OK (0001..0008) | Resource `document` + seed role skeleton (`TODO-DECISION(Q9)`); config doc storage/max upload/MIME placeholder (`TODO-DECISION(Q10)`); kolom seam OD-20/OD-21; malware_scan_status seam; migration smoke cek tabel documents |
| S-2 | DONE | `backend/app/modules/documents/{__init__,storage,models,schemas,repository}.py`, `backend/app/models_registry.py`, `backend/tests/unit/test_documents_storage.py` | `pytest -o addopts="" -q` → 78 passed; `ruff` OK; `mypy` OK | Adapter LocalDiskStorage + protocol; key UUID server-side + traversal guard + SHA-256; model/schema/repo scope-aware; `storage_key` tidak diekspos di schema |
| S-3 | DONE | `backend/app/modules/documents/{service,router}.py`, `backend/app/main.py`, `backend/tests/integration/test_documents.py` | `pytest -o addopts="" -q` → 83 passed (5 test dokumen); `ruff` OK; `mypy` OK | Upload multipart idempotent (replay 200 dokumen sama, payload beda 409); validasi MIME/size/empty 422 (INV-29); list `{data,meta}`; download stream terautentikasi + audit download/view; update metadata; deactivate command tanpa DELETE (OD-20); cross-tenant/company 404 termasuk `deactivate`; permission 403 create/download/update/admin, dan list/detail/versions dilengkapi di §13 (R2-01) |
| S-4 | DONE | `infra/compose/docker-compose.dev.yml` (volume `kerjai_documents`), `.env.example`, `docs/api/openapi-r0.json` (54 path), `docs/api/README.md`, `docs/data-dictionary/README.md` | `docker compose config --quiet` OK; OpenAPI 54 path berisi endpoint documents; `pytest` 83 passed | Tanpa dependency baru (stdlib); volume persistent ARD §9.1; config placeholder Q10 terdokumentasi |
| SP-1 | DONE | S-1..S-4 | Semua suite lokal hijau (83 tests, ruff, mypy, migration naik/turun, compose config) | Lane Aman boleh dimulai |
| A-1 | DONE | `frontend/lib/{types,i18n}.ts`, `frontend/lib/mocks/handlers.ts` | Vitest total frontend → 20 passed; `eslint` OK; `tsc` OK | Kontrak dokumen + MSW handlers (upload/list/detail/versions/download/patch/deactivate); i18n `documents.*` + `nav.documents`; tanpa logika bisnis di client |
| A-2 | DONE | `frontend/features/documents/DocumentsView.tsx`, `frontend/app/(workspace)/documents/page.tsx`, `frontend/lib/permissions.ts`, `frontend/tests/components/DocumentsView.test.tsx` | Vitest DocumentsView 2 test (owner perms tampil aksi; viewer hanya lihat); `npm run build` OK (route `/documents`) | Permission-aware (INV-26); classification/retention/malware dicantumkan sebagai seam (`OD-20`/`OD-21`/FR-090 AC-3); tanpa tombol hapus; upload pakai `Idempotency-Key` random per submit |
| A-3 | DONE | `frontend/tests/e2e/r0-documents.spec.ts`, `frontend/tests/e2e/r0-foundation.spec.ts` (toleransi bootstrap 409 untuk berbagi DB e2e) | `npx playwright test` → **5 passed** (upload→detail/version→download→deactivate; role terbatas 403 + tanpa tombol upload; 3 e2e lama tetap lulus) | E2E memakai backend uvicorn + Next dev + universal bootstrap; start worker paralel karena dua file e2e |
| A-4 | DONE | `docs/ux/mockups/README.md` | Baris `SCR-DOCLIB-01` berstatus `TANPA MOCKUP` | docs/08 §5.1 |

## 12. Review Round 1 — Fix Log (verdict BLOCK → perbaikan)

| Finding | Severity | Status | Perbaikan | Bukti |
|---|---|---|---|---|
| F#1 upload dibaca tanpa batas ke memori (INV-29/DoS); checksum tidak streaming | HIGH (blocking) | FIXED | Router membaca terbatas `file.file.read(max_upload_bytes + 1)` (pola sama dengan import CSV master data), jadi memori dibatasi `max+1`; service menolak > batas sebelum menyimpan file; deviasi streaming dicatat di §12 (adapter tetap mendukung stream). Test negatif upload > batas sudah ada (`test_upload_validation_inv29`) | `backend/app/modules/documents/router.py`; `test_documents.py` |
| F#2 `upload_payload_hash` tidak mencakup description/classification | MEDIUM | FIXED | Hash payload memakai canonical JSON atas name+filename+mime+checksum+description+classification; replay dengan metadata berbeda → 409 `IDEMPOTENCY_CONFLICT`; test | `service.py`; `test_documents.py::test_upload_idempotency_covers_metadata_fields` |
| F#3 file yatim saat DB gagal / race idempotency | MEDIUM | FIXED | Adapter `delete(key)`; pada exception/IntegrityError file dibersihkan; IntegrityError unique idempotency di-recheck → replay 200 atau 409 `IDEMPOTENCY_CONFLICT`; test cleanup DB gagal + race replay tanpa file yatim | `storage.py`; `service.py`; `test_documents.py` |
| F#4 bukti persetujuan Gate 1 tidak terekam | MEDIUM | FIXED | Status plan → DISETUJUI (Gate 1 ACC 29 Des 2026) + checklist §10 dicentang dengan catatan keputusan | `01-plan.md` header & §10 |
| F#5 PATCH dokumen INACTIVE / deactivate berulang tidak terdefinisi | MEDIUM | FIXED | PATCH metadata pada dokumen INACTIVE → 409 `STATE_TRANSITION_INVALID`; deactivate ulang → 409; test transisi invalid | `service.py`; `test_documents.py::test_invalid_state_transitions_on_inactive_document` |
| F#6 `malware_scan_enabled` flag inert | LOW | FIXED | Jika flag `true` tanpa engine AV → 503 `MALWARE_SCAN_UNAVAILABLE` (fail-closed), tidak ada file tersimpan; test | `service.py`; `test_documents.py::test_malware_scan_flag_fails_closed` |
| F#7 OpenAPI `Idempotency-Key` opsional padahal wajib | LOW | FIXED | Header dijadikan required di signature upload; snapshot OpenAPI regenerasi (`required: true` diverifikasi); test tanpa header tetap 422 | `router.py`; `docs/api/openapi-r0.json` |
| F#8 MSW owner tidak punya `document.*` | LOW | FIXED | `ownerPermissions` mock ditambah document.view/create/update/admin/export; contract test assert permission dokumen | `frontend/lib/mocks/handlers.ts`; `mocks-contract.test.ts` |
| F#9 `docs/api/README.md` tidak menyebut documents | LOW | FIXED | Daftar cakupan R0 ditambah modul documents (upload/list/detail/versions/download/update/deactivate) | `docs/api/README.md` |
| F#10 migration test tidak exercise skema documents | LOW | FIXED | Migration smoke membuat storage root sementara, upload dokumen via API lalu download terhadap DB hasil `alembic upgrade head` (SQLite/PG via `KERJAI_TEST_DATABASE_URL`) | `tests/integration/test_migration_schema.py` |
| F#11 MIME hanya header klien | LOW | FIXED (parsial) | Magic-byte check untuk application/pdf, image/png, image/jpeg (std lib, content mismatch → 422); format lain tetap mengandalkan allowlist header (risiko residual dicatat) | `service.py`; `test_documents.py` |
| F#12 reason deactivate konstan dari UI | LOW | FIXED | UI meminta alasan via prompt dan mengirim body `{reason}`; e2e mengisi alasan; i18n key baru | `DocumentsView.tsx`; `i18n.ts`; `r0-documents.spec.ts` |
| F#13 state permission saat tanpa `document.view` | LOW | FIXED | `meQuery` dicek dulu, list query di-enable hanya bila `document.view`; tampil `common.noPermission`; test komponen memastikan `/documents` tidak dipanggil | `DocumentsView.tsx`; `DocumentsView.test.tsx` |

### Verifikasi akhir fix-cycle (lokal)

- Backend: `pytest -o addopts="" -q` → **89 passed**; `ruff check .` OK; `mypy app` OK; OpenAPI snapshot 54 path (`Idempotency-Key` required=true).
- Frontend: `npm run lint` OK; `npm run typecheck` OK; `npx vitest run` → **21 passed**; `npm run build` OK; `npx playwright test` → **5 passed**.

### DEVIATION tercatat

1. **Streaming vs bounded in-memory:** adapter `LocalDiskStorage.save(stream)` tetap menulis streaming ke disk, tetapi router membaca upload ke memori terbatas `max_upload_bytes + 1` (bukan streaming penuh seperti kalimat plan S-2) agar checksum/idempotency hash bisa dihitung sebelum menyimpan. Memori dibatasi oleh config (bukan unbounded). Streaming penuh dapat dipertimbangkan setelah nilai Q10 produksi ditetapkan.
2. **Validasi tipe file:** magic-byte diterapkan untuk PDF/PNG/JPEG; format `text/plain`/`text/csv` mengandalkan allowlist header Content-Type (risiko residual dicatat; FR-090 AC-2).
3. **Deactivate hanya via command & tanpa DELETE/purge** (OD-20 tetap OPEN); **classification metadata saja** (OD-21 tetap OPEN); **malware engine absen** (FR-090 AC-3 "bila tersedia" → 503 fail-closed bila flag diaktifkan).

## 13. Review Round 2 — Fix Log (verdict BLOCK → perbaikan)

| Finding | Severity | Status | Perbaikan | Bukti |
|---|---|---|---|---|
| R2-01 test negatif per endpoint belum lengkap / klaim log overclaim | MEDIUM (blocking) | FIXED | Tambah test: tanpa `document.view` → 403 untuk list/detail/versions; lintas workspace & lintas company → 404 untuk download/versions/PATCH/deactivate; klaim execution log S-3 dikoreksi | `test_documents.py::test_permission_denied_view_endpoints_and_cross_tenant_all_routes`; `01-plan.md` §11 S-3 |
| R2-02 validasi whitespace PATCH name & deactivate reason | MEDIUM (blocking) | FIXED | `PATCH name` di-strip dan ditolak 422 jika kosong; `deactivate reason` di-strip dan ditolak 422 jika kosong; test | `service.py`; `test_documents.py::test_whitespace_and_length_validation` |
| R2-03 panjang field upload tidak divalidasi | MEDIUM (blocking) | FIXED | Validasi service: `name` ≤255, `classification` ≤100, `Idempotency-Key` ≤128 → 422 `VALIDATION_FAILED` (aman untuk PostgreSQL); test | `service.py`; `test_documents.py::test_whitespace_and_length_validation` |
| R2-04 download tidak streaming (deviasi plan belum tercatat) | MEDIUM (blocking) | FIXED | Service mengembalikan `BinaryIO` handle; router memakai `StreamingResponse` dengan generator chunk 64KB + `finally close()`; header checksum tetap; test download + e2e isi file & checksum | `service.py`; `router.py`; `r0-documents.spec.ts` |
| R2-05 state frontend/e2e kurang | LOW | FIXED | Vitest tambah empty state & error state; e2e verifikasi isi file terunduh + header `X-Checksum-SHA256` | `DocumentsView.test.tsx`; `r0-documents.spec.ts` |
| R2-06 Q10 tidak masuk production guard | LOW | FIXED | `PRODUCTION_REQUIRED_ENV` mencakup `KERJAI_DOCUMENT_STORAGE_ROOT`, `KERJAI_MAX_UPLOAD_BYTES`, `KERJAI_ALLOWED_UPLOAD_MIMES`; test production guard diperluas | `core/config.py`; `test_config_and_errors.py` |
| R2-07 409 `IDEMPOTENCY_CONFLICT` tanpa referensi | LOW | FIXED | `details` menyertakan `existing_document_id` pada konflik (juga jalur race) | `service.py` |
| R2-08 OpenAPI tidak mendokumentasikan 200 replay | LOW | FIXED | Route upload mendeklarasikan respons `200` (model `DocumentRead`); snapshot diregenerasi (`200/201/422`) | `router.py`; `docs/api/openapi-r0.json` |
| R2-09 MSW role mock belum sinkron document.* | LOW | FIXED | `demoRoles` finance/sales/purchasing/warehouse/operations/auditor ditambah permission dokumen sesuai seed skeleton; contract test role | `lib/mocks/handlers.ts`; `mocks-contract.test.ts` |
| R2-10 tidak ada cap body multipart sebelum parsing | LOW | PARTIAL | `RequestBodyLimitMiddleware` menolak `Content-Length` > `max_upload_bytes + 1 MB` → 413 `PAYLOAD_TOO_LARGE`; test; residual: request chunked tanpa Content-Length mengandalkan bounded read handler + cap proxy produksi (dicatat) | `core/security.py`; `main.py`; `test_documents.py` |
| R2-11 `If-Match` tidak ada pada PATCH | LOW | DEVIATION | Dicatat eksplisit di komentar route + plan ini; menunggu keputusan PO/task optimistic concurrency | `router.py`; §13 |

### Verifikasi akhir Round 2 (lokal)

- Backend: `pytest -o addopts="" -q` → **92 passed**; `ruff check .` OK; `mypy app` OK; OpenAPI snapshot 54 path (`POST /documents` respons `200/201/422`, header `Idempotency-Key` required).
- Frontend: `npm run lint` OK; `npm run typecheck` OK; `npx vitest run` → **24 passed**; `npm run build` OK; `npx playwright test` → **5 passed**.

### DEVIATION / residual yang tetap tercatat

1. Upload memakai bounded in-memory read (`max_upload_bytes + 1`) — bukan streaming penuh; checksum dihitung dari data terbatas ini. Download kini streaming.
2. `PATCH /api/v1/documents/{id}` belum mendukung `If-Match` optimistic concurrency (R2-11).
3. Request chunked tanpa `Content-Length` belum dibatasi middleware (R2-10); batas ingress produksi (reverse proxy) tetap diperlukan; handler tetap bounded read.
4. Validasi tipe file memakai allowlist header + magic-byte untuk PDF/PNG/JPEG; `text/plain`/`text/csv` mengandalkan allowlist header.
