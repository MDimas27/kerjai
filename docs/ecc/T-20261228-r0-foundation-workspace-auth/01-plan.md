# Implementation Plan — T-20261228-r0-foundation-workspace-auth

| Field | Nilai |
|---|---|
| Task ID | T-20261228-r0-foundation-workspace-auth |
| Tanggal | 28 Desember 2026 |
| Brief | docs/ecc/T-20261228-r0-foundation-workspace-auth/00-brief.md |
| Stage | PLAN (Gate 1) |
| Status | DISETUJUI — Gate 1 ACC dengan catatan (28 Desember 2026); fix-cycle review round 1 selesai |

## 1. Ringkasan pendekatan

Modular monolith backend-first sesuai ARD §5.2/§5.3: fondasi teknis (`core/` + `shared/`) → framework audit (ditulis lebih dulu karena semua modul lain menulis event lewat public service-nya, ARD §5.2 "cross-module write hanya via public service interface") → workspace → identity/session → RBAC → master data → CSV import → audit query. Setiap modul berpola models → schemas → repository → service (use case 7 langkah ARD §5.3) → router + permission dependency → audit event → test (unit, integration, tenant-isolation, idempotency, permission 403). UI dikembangkan di Lane Aman **setelah** Lane Suci selesai (sync point SP-1), dengan MSW yang meniru kontrak API §5 (docs/08 §2 poin 3). Semua tabel tenant-owned membawa `workspace_id` + `company_id` (+ `branch_id` opsional) dari session — bukan request body (INV-25; ARD §6.3), sehingga struktur siap ekspansi multi-company tanpa mengaktifkannya (OD-04 OPEN; catatan roadmap SCR-WS-01 "Single company tampil; struktur siap ekspansi").

**Aturan eksekusi lane (wajib):**
- **Lane Suci = serial, dikerjakan lebih dulu.** Step S-1 → S-9 berurutan; tidak ada dua step Lane Suci yang berjalan paralel.
- **Lane Aman = paralel, hanya setelah sync point SP-1** (seluruh step Lane Suci selesai + review lintas step). Setelah SP-1, task A-1 s.d. A-9 boleh berjalan paralel; A-10 (INT) menunggu semua task A-lane dan S-lane terkait DONE.
- **1 task = 1 commit** dengan pesan menyebut Task ID + ID sumber (AGENTS §4; docs/07 §5). Step yang gagal test = tidak commit (fail-closed, docs/07 §3).

## 2. Step plan — Lane Suci (Serial)

| # | Step (task atomik) | File | Test/bukti | Perintah verifikasi | Status |
|---|---|---|---|---|---|
| S-1 | **Scaffold backend Phase 0**: app factory FastAPI, `core/config.py` (pydantic-settings, env), `core/database.py` (SQLAlchemy 2.x + psycopg 3), Alembic init, ruff+mypy+pytest harness, `.env.example` (placeholder tanpa secret), CI workflow (lint→type→test→scan), `infra/compose/docker-compose.dev.yml` (db PostgreSQL 18 + backend). Dependency di-pin exact + link sumber versi dicatat di execution log (INV-32; OD-24: Python 3.14 pinned; fallback 3.13 hanya bila blocker → TODO-DECISION) | `backend/app/main.py`, `backend/app/core/{config,database,errors}.py`, `backend/alembic.ini`, `backend/migrations/env.py`, `backend/tests/conftest.py`, `backend/pyproject.toml`, `backend/requirements*.txt`/`uv.lock`, `.github/workflows/ci.yml`, `infra/compose/docker-compose.dev.yml`, `.env.example` | Pipeline hijau pada repo kosong; compose `config` valid; `alembic upgrade head` jalan di DB kosong; scan dependensi lulus (pin + lisensi tercatat) | `pytest -q`, `ruff check .`, `mypy app`, `docker compose -f infra/compose/docker-compose.dev.yml config`, `alembic upgrade head` | READY |
| S-2 | **Core tenancy & shared foundation**: `core/tenant_context.py` (resolve `workspace_id/company_id/branch_id` HANYA dari authenticated session; cross-tenant default deny), `core/permissions.py` (framework dependency otorisasi per endpoint), `core/errors.py` (error envelope docs/05 §5 + kode domain), `core/security.py` (Argon2id hash/verify — ARD §10.1; generator token sesi), base model mixin (`id` UUID, `workspace_id`, `company_id`, `branch_id` nullable, timestamps UTC, actor/source — INV-01), `shared/money.py` (NUMERIC + currency eksplisit — INV-02), `shared/numbering.py` (uniqueness scope — INV-07), `shared/pagination.py`, `shared/events.py` (correlation ID — FR-100 AC-2; PRD §7.6) | `backend/app/core/{tenant_context,permissions,errors,security}.py`, `backend/app/core/models_base.py`, `backend/app/shared/{money,numbering,pagination,events}.py` | Unit: tenant context menolak scope dari body; money = Decimal bukan float; helper uniqueness; error envelope shape | `pytest backend/tests/unit -q`, `ruff check .`, `mypy app` | READY |
| S-3 | **Audit framework — write path (FR-100 AC-1/2/3)**: tabel `audit_event` + `security_event` (migration M003); `AuditService.write()` public interface (dipakai modul lain, commit bersama transaksi — docs/05 §7; ARD §6.4); masking utility sensitive field; **tanpa** endpoint/service update/delete (append-only — INV-27; FR-100 AC-3) | `backend/app/modules/audit/{models,schemas,repository,service}.py`, `backend/migrations/versions/*_audit_events.py`, `backend/app/shared/masking.py` | Integration: event tersimpan dengan field lengkap (actor, action, entity, entity ID, timestamp, before/after, reason, request ID, source — FR-100 AC-2); test negatif: tidak ada jalur UPDATE/DELETE; masking unit test | `pytest backend/tests/integration/test_audit_write.py -q` | READY |
| S-4 | **Workspace & Company module (FR-001)**: models `workspace`, `company`, `branch` (migration M004); repo scope-aware; service use case 7 langkah: bootstrap workspace (idempotent, via setup command), create/update/**deactivate** company (tanpa hard-delete — FR-001 AC-5; TODO-DECISION(OD-20)), branch CRUD; non-member ditolak (FR-001 AC-4); router `/api/v1/workspace`, `/api/v1/companies`, `/api/v1/branches`; permission dependency; audit event tiap mutasi | `backend/app/modules/workspace/{models,schemas,repository,service,router,permissions}.py`, `backend/migrations/versions/*_workspace_company_branch.py` | Unit + integration: non-member 403/404 tanpa bocor; company inactive menolak operasi; deactivate tidak menghapus baris (FR-001 AC-5); audit event tercatat; cross-tenant deny (TS-01 awal) | `pytest backend/tests/integration/test_workspace.py -q` | READY · TODO-DECISION(OD-04): struktur siap ekspansi, semantik single-company; TODO-DECISION(OD-20): deactivate-only |
| S-5 | **Identity, session & auth (FR-002 AC-1; FR-003)**: models `user`, `membership`, `session` (migration M005); invite user via one-time token + link yang ditampilkan ke admin **tanpa email/SMTP** (TODO-DECISION Q6); activate/deactivate/lock; login/logout/refresh/me (cookie HttpOnly/Secure/SameSite — ARD §10.1/§10.3); Argon2id (FR-003 AC-1); session expiry + revocation — nilai dari **config/env, bukan hardcode** (FR-003 AC-2; angka = TODO-DECISION Q5); rate limit login gagal counter config-driven (FR-003 AC-4; angka = TODO-DECISION Q5); security events login sukses/gagal/lockout/revocation (FR-003 AC-5); **tidak ada credential default bersama**: bootstrap admin via one-time setup command yang menuntuk password awal dari env (FR-003 AC-6); seam OIDC (stub interface, tanpa IdP — ARD §10.1); **seam MFA**: flag `require_mfa` per role sensitif tersimpan + enforcement point mengembalikan kebutuhan MFA — tanpa mekanisme faktor (TODO-DECISION OD-22, opsi (b) brief) | `backend/app/modules/identity/{models,schemas,repository,service,router,permissions}.py`, `backend/migrations/versions/*_identity_session.py` | Integration: login sukses/gagal; double-login revocation; expired session ditolak; rate limit terpicu (nilai dari test fixture, bukan klaim bisnis); user non-member workspace lain ditolak (INV-25, TS-01); audit/security event tercatat; bootstrap tanpa default credential (test: tanpa env password → setup menolak) | `pytest backend/tests/integration/test_auth_session.py backend/tests/security -q` | READY · TODO-DECISION(OD-22): seam tanpa mekanisme; TODO-DECISION(Q5): angka session/rate-limit; TODO-DECISION(Q6): undangan tanpa email |
| S-6 | **RBAC matrix & role seed (FR-002 AC-2/3/5/6)**: registry permission `module.action` (aksi: view/create/update/submit/approve/post/export/admin — FR-002 AC-3); seed 8 role standar FR-002 AC-2 (Owner, Finance, Sales, Purchasing, Warehouse, Operations, Auditor, Admin) dengan permission set granular; permission **di-resolve per request dari DB** (perubahan role berlaku request berikutnya — FR-002 AC-5); guard delegated admin: admin tidak dapat memberi permission di luar miliknya (FR-002 AC-6); role assignment via command endpoint + audit (FR-002 AC-4); audit export/read dibatasi role berwenang | `backend/app/modules/identity/{role_seed.py,permission_registry.py}`, router roles/assignments, migration seed data M006 | Integration: role tanpa izin → 403 tanpa bocor keberadaan record (docs/05 §5); perubahan role efektif pada request berikutnya; delegated-admin guard menolak eskalasi; role assignment teraudit | `pytest backend/tests/integration/test_rbac.py backend/tests/security/test_tenant_isolation.py -q` | READY · TODO-DECISION(Q9): taksonomi role final (IT Admin/Company Admin) — seed hanya 8 role terdokumentasi; IT Admin capability bukan scope R0 (health/backup = task terpisah, docs/08 §6.L) |
| S-7 | **Master data core (FR-004 AC-1/2/3/6)**: entities `uom` (+ aturan unit conversion valid), `currency`, `warehouse`, `item` (**tanpa** field costing — TODO-DECISION(OD-02)), `customer`, `supplier`, `tax_code` (**referensi saja**, tanpa tarif/mesin pajak — TODO-DECISION(OD-03)); migration M007; unique code komposit `(workspace_id, company_id, code)` (TODO-DECISION Q7 default); nonaktifkan bukan hapus (FR-004 AC-2); audit perubahan field penting (FR-004 AC-3); tanpa DELETE endpoint | `backend/app/modules/master_data/{models,schemas,repository,service,router,permissions}.py`, `backend/migrations/versions/*_master_data.py` | Integration: duplikat kode ditolak (INV-07); unit conversion invalid ditolak (FR-004 AC-6); deactivate bukan delete; perubahan field penting teraudit; permission 403; cross-tenant deny | `pytest backend/tests/integration/test_master_data.py -q` | READY · TODO-DECISION(OD-02, OD-03, Q7) |
| S-8 | **Master data CSV import (FR-004 AC-4/5)**: `POST /api/v1/master/{entity}/import/preview` (validasi, error per baris, duplicate candidates) + `POST /api/v1/master/{entity}/import/commit` dengan `Idempotency-Key` (INV-06; docs/05 §2); validasi file MIME/size (INV-29); idempotency conflict → `409 IDEMPOTENCY_CONFLICT` (docs/05 §7) | `backend/app/modules/master_data/{import_service,import_schemas}.py`, router import, test fixture CSV | Integration: preview menandai error per baris + duplicate candidates tanpa commit; commit idempotent (submit ganda tidak menduplikasi — INV-06); file invalid ditolak | `pytest backend/tests/integration/test_master_import.py -q` | READY |
| S-9 | **Audit query & masking API (FR-100 AC-4/5; US-070/US-071)**: `GET /api/v1/audit/events`, `GET /api/v1/audit/security-events` — permission-gated (Auditor/Admin), pagination docs/05 §4, filter entity/actor/periode, masking sensitive field pada response (INV-27), export dibatasi permission (US-071 AC-3) | `backend/app/modules/audit/{router,query_service}.py`, OpenAPI snapshot `docs/api/openapi-r0.json` | Integration: role tanpa hak → 403; sensitive field termask di response; pagination + filter konsisten; correlation ID ter-propagasi | `pytest backend/tests/integration/test_audit_query.py -q`; snapshot OpenAPI dibandingkan | READY |

**Sync point SP-1:** seluruh S-1..S-9 DONE + CI hijau + TS-01 lulus → Lane Aman boleh dimulai.

## 3. Step plan — Lane Aman (Paralel, setelah SP-1)

| # | Step (task atomik) | File | Test/bukti | Perintah verifikasi | Status |
|---|---|---|---|---|---|
| A-1 | **Scaffold frontend + compose**: Next.js 16 App Router + TS strict, Tailwind + shadcn/ui, i18n resource Bahasa Indonesia (AGENTS §8), TanStack Query, Vitest + RTL, Playwright init; docker compose service frontend; pin exact + lisensi tercatat (INV-32) | `frontend/*` (app skeleton, `lib/api-client`, `lib/auth`, `lib/permissions`), `infra/compose/*` | `tsc` + `eslint` + `vitest` baseline hijau; compose config valid | `npm run lint && npm run typecheck && npm run test` | READY |
| A-2 | **Kontrak draft + MSW**: handler MSW untuk semua endpoint §5 dengan payload sesuai kontrak (docs/05 §2/§5); `docs/api/openapi-r0-draft.md` (ringkasan kontrak; snapshot final menyusul dari FastAPI) | `frontend/lib/mocks/*`, `docs/api/openapi-r0-draft.md` | Vitest: handler menghasilkan bentuk payload = kontrak | `npm run test -- mocks` | READY |
| A-3 | **SCR-SHELL-02** Login & workspace selection (UI): form login, state loading/empty/error, seleksi workspace dari session (bukan body — INV-25); permission-aware; i18n penuh; snapshot mockup `docs/ux/mockups/scr_shell_02_login_workspace_selection/` dipakai HANYA setelah terdaftar `SIAP` di registry (A-8), jika belum → pola Sitemap §4 + status TANPA MOCKUP | `frontend/app/(auth)/login`, komponen form | Vitest komponen + state; tidak ada logika bisnis di client (INV-02/19) | `npm run test -- login` | READY · TODO-DECISION(OD-22): tampilan MFA tidak dibuat sampai keputusan |
| A-4 | **SCR-SHELL-01** Global shell & role-based navigation: menu per permission dari `GET /api/v1/auth/me` (server-side otorisasi tetap wajib — INV-26); workspace selector read-only single company (OD-04); logout | `frontend/app/(workspace)/layout`, `components/layout/*` | Vitest: menu tampil/tersembunyi sesuai permission; i18n | `npm run test -- shell` | READY · TODO-DECISION(OD-04) |
| A-5 | **SCR-WS-01/02** Workspace, Company & Branch settings UI: list/detail/form company (nama legal, display name, currency, timezone, alamat), branch; deactivate-only (tanpa delete — FR-001 AC-5, TODO-DECISION(OD-20)) | `frontend/app/(workspace)/settings/workspace`, `features/workspace` | Vitest komponen + state; aksi sensitif konfirmasi (Sitemap §1.4) | `npm run test -- workspace-settings` | READY · TODO-DECISION(OD-04, OD-20) |
| A-6 | **SCR-USR-01 + SCR-ROLE-01** Users & Roles UI: daftar user + undang/aktifkan/nonaktifkan/kunci (FR-002 AC-1); detail role & permission matrix read; role assignment dengan konfirmasi + audit trail link | `frontend/app/(workspace)/settings/users`, `settings/roles`, `features/identity` | Vitest: aksi tanpa permission disabled (UI hiding bukan kontrol — INV-26); state lengkap | `npm run test -- users roles` | READY · TODO-DECISION(Q6, Q9) |
| A-7 | **Master data UI** (SCR-ITEM-01/02, SCR-CUST-01, SCR-SUPP-01/02, SCR-WHS-01, SCR-MSET-01): list + filter + form + deactivate; item tanpa field costing (OD-02); tax code referensi (OD-03); import CSV wizard (preview → error per baris → commit) | `frontend/app/(workspace)/settings/master-data/*`, `features/master-data` | Vitest: form validasi, state, permission-aware; import preview menampilkan error per baris | `npm run test -- master-data` | READY · TODO-DECISION(OD-02, OD-03) |
| A-8 | **SCR-AUD-01** Audit & Security Logs UI: list + filter + detail before/after; field sensitive termask (INV-27); akses read-only | `frontend/app/(workspace)/settings/audit`, `features/audit` | Vitest: masking tampil, filter, permission state | `npm run test -- audit` | READY |
| A-9 | **Registry mockup R0 (docs-only)**: daftarkan snapshot mockup R0 yang ada ke `docs/ux/mockups/README.md` §2 (folder Screen ID; mulai `scr_shell_02_login_workspace_selection` → `SCR-SHELL-02`); sisanya berstatus `TANPA MOCKUP` (docs/08 §5.1; mockups README §3) | `docs/ux/mockups/README.md`, folder snapshot bila perlu | Index terisi + status jelas per screen | review manual + diff | READY |
| A-10 | **INT — integrasi & e2e**: lepas MSW per screen; wiring API nyata; Playwright: login → pilih workspace → kelola company → undang user → assign role → CRUD master → lihat audit; exception: login gagal berulang (rate limit), akses tanpa permission (403), cross-tenant deny; screenshot vs mockup (deviasi dicatat) | `frontend/tests/e2e/*`, penyesuaian wiring | e2e hijau di CI; TS-01 lulus end-to-end | `npm run e2e` (CI) | READY (menunggu S-5/S-6/S-9 + A-1..A-9) |

## 4. Kontrak interface (draft; final via OpenAPI snapshot — docs/05 §8)

Semua endpoint `/api/v1`, JSON, UUID ID, error envelope docs/05 §5, header wajib docs/05 §2 (`Idempotency-Key` untuk command; `X-Correlation-ID` semua request; `If-Match` untuk PATCH). Otorisasi via dependency `require_permission("...")` (INV-26); scope hanya dari session (INV-25).

### 4.1 Auth & session (FR-003; S-5)

```text
POST /api/v1/auth/login                 {email, password} → set cookie sesi + daftar membership (TOCTOU-safe: scope disimpan server-side)
POST /api/v1/auth/workspace-selection   {workspace_id, company_id?} → simpan scope di SESI server-side (INV-25)
POST /api/v1/auth/logout                revoke sesi aktif
POST /api/v1/auth/refresh               rotasi refresh (ARD §10.1)
GET  /api/v1/auth/me                    → user, permissions efektif (di-resolve per request — FR-002 AC-5), workspace aktif
POST /api/v1/auth/setup/bootstrap       one-time; menuntuk password awal dari env; menolak bila sudah ada admin (FR-003 AC-6)
```

### 4.2 Workspace, Company, Branch (FR-001; S-4)

```text
GET   /api/v1/workspace                  → workspace sesi aktif
PATCH /api/v1/workspace                  (admin; status via command, bukan PATCH status generik — INV-11)
POST  /api/v1/workspace/deactivate       command eksplisit; tanpa delete (FR-001 AC-5; TODO-DECISION(OD-20))
GET/POST /api/v1/companies               CompanyCreate{legal_name, display_name, base_currency, timezone, address?}
GET/PATCH /api/v1/companies/{id}
POST  /api/v1/companies/{id}/deactivate  command eksplisit + reason + audit
GET/POST /api/v1/branches                ; GET/PATCH /api/v1/branches/{id}
```

### 4.3 Identity — user, role, permission (FR-002; S-5/S-6)

```text
GET   /api/v1/identity/users                          list (pagination docs/05 §4)
POST  /api/v1/identity/users                          UserInvite{email, display_name, role_codes[]} → invite token + link (tanpa email — TODO-DECISION Q6)
POST  /api/v1/identity/users/{id}/activate|deactivate|lock   command eksplisit + reason + audit (INV-11)
POST  /api/v1/identity/users/{id}/role-assignments    {role_code, company_id?} → audit (FR-002 AC-4)
GET   /api/v1/identity/roles                          seed 8 role FR-002 AC-2 (TODO-DECISION Q9)
GET   /api/v1/identity/permissions                    registry granular FR-002 AC-3
```

### 4.4 Master data (FR-004; S-7/S-8)

```text
GET  /api/v1/master/{items|customers|suppliers|uoms|warehouses|tax-codes|currencies}
POST /api/v1/master/{entity}                       create (kode unik per scope — INV-07)
GET  /api/v1/master/{entity}/{id}                  detail
PATCH /api/v1/master/{entity}/{id}                 edit; perubahan field penting teraudit (FR-004 AC-3)
POST /api/v1/master/{entity}/{id}/deactivate       command (FR-004 AC-2); tanpa DELETE
POST /api/v1/master/{entity}/import/preview        multipart CSV → ringkasan validasi + error per baris + duplicate candidates
POST /api/v1/master/{entity}/import/commit         Idempotency-Key wajib (INV-06); 409 IDEMPOTENCY_CONFLICT bila duplikat (docs/05 §7)
```

### 4.5 Audit (FR-100; S-3/S-9)

```text
GET /api/v1/audit/events            permission `audit.view`; filter actor/entity/period/correlation_id; masking di response (INV-27)
GET /api/v1/audit/security-events   permission `audit.view`; login/session events (FR-003 AC-5)
```

### 4.6 Repository/service signatures (representatif)

```python
# core/tenant_context.py
def resolve_scope(session: SessionContext) -> TenantScope   # HANYA dari session; tanpa argumen body (INV-25)

# modules/workspace/repository.py
class CompanyRepository:
    def list_for_workspace(self, ws: UUID) -> list[Company]
    def get(self, ws: UUID, company_id: UUID) -> Company | None      # scope-aware, deny by default
    def create(self, ws: UUID, data: CompanyCreate, actor: Actor) -> Company
    def deactivate(self, ws: UUID, company_id: UUID, reason: str, actor: Actor) -> Company

# modules/identity/repository.py
class UserRepository:
    def get_by_email(self, email: str) -> User | None
    def set_status(self, user_id: UUID, status: UserStatus, reason: str, actor: Actor) -> User
class SessionRepository:
    def create(self, user_id: UUID, scope: TenantScope, ttl: timedelta) -> Session
    def get_valid(self, session_id: UUID, now: datetime) -> Session | None
    def revoke(self, session_id: UUID, reason: str) -> None
class RoleAssignmentRepository:
    def assign(self, user_id: UUID, role_code: str, actor: Actor) -> RoleAssignment  # + audit event

# modules/identity/permissions.py
def effective_permissions(user_id: UUID) -> set[PermissionCode]   # di-resolve per request (FR-002 AC-5)
def require_permission(code: PermissionCode) -> Dependency        # 403 tanpa bocor (docs/05 §5)

# modules/master_data/repository.py
class MasterDataRepository(Protocol[T]):
    def list(self, ws: UUID, co: UUID, page: Page) -> PageResult[T]
    def find_duplicates(self, ws: UUID, co: UUID, code: str) -> list[T]   # FR-004 AC-5
    def deactivate(self, entity_id: UUID, reason: str, actor: Actor) -> T
    def count_usage(self, entity_id: UUID) -> int                          # FR-004 AC-2

# modules/audit/service.py
class AuditService:            # public interface lintas modul (ARD §5.2)
    def write(self, event: AuditEventDraft) -> None   # commit bersama transaksi (docs/05 §7)
def mask_sensitive(payload: dict) -> dict

# shared/numbering.py
def ensure_unique_code(session, scope: TenantScope, code: str) -> None  # INV-07
```

## 5. API & data plan (migration & rollback)

| Migration | Isi | Sumber |
|---|---|---|
| M001 | `workspace` (id UUID PK, name, status aktif/nonaktif, timestamps) | FR-001 AC-1 |
| M002 | `company` (legal_name, display_name, base_currency, timezone, address?, status), `branch` (company FK, name, status) — FK + composite unique | FR-001 AC-2; ARD §6.2 |
| M003 | `audit_event`, `security_event` (append-oriented; kolom per FR-100 AC-2; tanpa jalur update/delete) | FR-100; INV-27 |
| M004 | *(gabungan M001–M003 dapat menjadi satu migration awal bila execute memilih begitu — keputusan kecil, dicatat di log)* | — |
| M005 | `user` (email unik global, password_hash Argon2id, status), `membership` (user↔workspace/company, role), `session` (token hash, scope server-side, expiry, revoked_at) | FR-002 AC-1; FR-003 AC-2 |
| M006 | `role`, `permission`, `role_permission` + seed 8 role FR-002 AC-2 | FR-002 AC-2/3 |
| M007 | `uom`, `uom_conversion`, `currency`, `warehouse`, `item`, `customer`, `supplier`, `tax_code` — semua tenant-owned (workspace_id, company_id, branch_id?) + composite unique kode | FR-004; INV-07; ARD §6.3 |
| M008 | tabel import batch/row-result (idempotency key, hash payload) | FR-004 AC-4/5; INV-06 |

- **Naik:** `alembic upgrade head` per step; setiap migration berisi `upgrade()` dan `downgrade()` (kebijakan naik-turun; AGENTS §6).
- **Turun/rollback:** `alembic downgrade -1` per step terbalik; repo belum berisi data produksi (fase R0 awal) sehingga rollback aman; jika migration gagal → perbaiki migration, jangan patch DB manual (AGENTS §7).
- **Perubahan kontrak berdampak:** ini kontrak pertama (`docs/api/` kosong) — tidak ada breaking change; snapshot OpenAPI final disimpan per release (docs/05 §8).

## 6. Mapping test → TS-xx (docs/06)

| TS | Suite | Bagaimana dipenuhi di task ini |
|---|---|---|
| TS-01 | Tenant isolation & RBAC (R0 **gate**) | S-4/S-5/S-6/S-9: test cross-tenant deny, non-member deny, role tanpa izin → 403, scope dari session (INV-25/26); A-10 e2e exception path |
| TS-02..TS-08 | Suite R1/R3 | **Tidak berlaku** di task ini (modul transaksi R1, config R3) |
| TS-09..TS-12 | AI/offline | **Tidak berlaku** (R2; out of scope brief §3) |
| TS-13 | Backup restore (R0 gate) | **Out of scope** — task backup/deploy terpisah (docs/08 §6.L SCR-BACKUP-01/DEPLOY-01); dicatat sebagai dependensi exit R0, bukan bagian task ini |
| TS-14 | Benchmark | **Tidak berlaku** — tanpa klaim performa (INV-33) |

Aturan tambahan docs/06 §4: tiap endpoint → test permission denied + cross-tenant denied; tiap invarian terdampak → minimal 1 test negatif; idempotent double-submit (S-8); money decimal (S-2); frontend state empty/loading/error/permission (A-lane).

## 7. Invarian yang dijaga (docs/03)

| INV | Cara dijaga/test |
|---|---|
| INV-01 | Mixin base model: scope, timestamps UTC, actor/source pada seluruh tabel tenant-owned (S-2); test field lengkap |
| INV-02 | `shared/money.py` Decimal/NUMERIC + currency eksplisit; UOM conversion precision eksplisit (S-2/S-7); test bukan float |
| INV-06 | Idempotency-Key untuk import commit & command retry-sensitive (S-5 invite, S-8); test duplicate submit tidak menduplikasi |
| INV-07 | Unique kode komposit per scope + `shared/numbering.py` (S-2/S-7); test duplikat ditolak |
| INV-11 | Status hanya via command endpoint eksplisit (deactivate/lock/activate); tidak ada PATCH status generik (S-4/S-5/S-7); test transisi invalid |
| INV-16 | Authorization model & schema dibangun **persis** mengikuti PRD/ARD — tidak ada pelonggaran; perubahan berikutnya via ADR; dicatat di review |
| INV-25 | `tenant_context` resolve dari session; test menolak scope dari body; workspace selection disimpan server-side (S-5) |
| INV-26 | `require_permission` dependency di semua router; test 403; UI hiding tidak dianggap kontrol (A-lane komentar eksplisit) |
| INV-27 | Audit append-only tanpa delete; masking sensitive (S-3/S-9); test negatif tidak ada jalur hapus |
| INV-28 | Argon2id; secrets hanya env/secret file; cookie HttpOnly/Secure/SameSite; CSRF; rate limit; MFA seam (S-5); test |
| INV-29 | Validasi file import: MIME/size/encoding (S-8); test file invalid ditolak |
| INV-30/31 | OD OPEN → `TODO-DECISION(OD-xx)` di kode + artefak; tanpa rule pajak/costing baru (S-7) |
| INV-32 | Pin exact version + cek lisensi + link sumber di execution log (S-1/A-1) |
| INV-33 | Tanpa klaim performa/kapasitas di kode/docs (semua step) |
| INV-34 | Data demo hanya di fixture test berlabel; tidak masuk workspace produksi |
| INV-35 | Seluruh pekerjaan via ECC ini; commit per atomic task menyebut Task ID + FR/US |

## 8. TODO-DECISION — bagian yang sengaja TIDAK diimplementasikan (OD masih OPEN)

| OD / Open question | Default aman dipakai | Lokasi kode |
|---|---|---|
| OD-04 multi-company (OPEN) | Single company + struktur siap ekspansi (`workspace_id`/`company_id`/`branch_id` opsional); TANPA switcher aktif/multi-company behavior | `core/models_base.py` mixin; `modules/workspace/`; shell UI A-4 |
| OD-22 MFA (OPEN) | Seam: flag `require_mfa` per role sensitif tersimpan + enforcement point; TANPA mekanisme faktor (TOTP/WebAuthn/OTP); login diizinkan sementara dengan audit eksplisit (opsi (b) brief) | `modules/identity/service.py` (mfa_seam), seed role |
| OD-20 retensi/export (OPEN) | Workspace/company hanya `deactivate`; TANPA hard-delete/export | `modules/workspace/service.py` |
| OD-03 pajak (OPEN) | `tax_code` referensi data saja; TANPA tarif default/mesin pajak/aturan penomoran faktur | `modules/master_data/models.py` (tax_code) |
| OD-02 costing (OPEN) | Item TANPA field costing/valuation | `modules/master_data/models.py` (item) |
| OD-24 Python minor (OPEN) | Python 3.14 pinned (ARD §5.1); fallback 3.13 hanya bila dependensi blokir → eskalasi | `backend/pyproject.toml`, Dockerfile |
| Q5 session/rate-limit/password angka (OPEN) | Nilai dari config/env (`SESSION_TTL`, `IDLE_TIMEOUT`, `LOGIN_RATELIMIT_*`, password policy) — **PO wajib menetapkan nilai produksi sebelum pilot**; test memakai nilai fixture eksplisit (bukan klaim bisnis) | `core/config.py`, `.env.example` |
| Q6 undangan user (OPEN) | Invite via one-time token + link tanpa email/SMTP | `modules/identity/service.py` (invite) |
| Q7 scope uniqueness kode (OPEN) | Komposit `(workspace_id, company_id, code)` per entity | migration M007 |
| Q9 taksonomi role (OPEN) | Seed 8 role terdokumentasi FR-002 AC-2; Company Admin/IT Admin mapping ditunda; capability IT Admin bukan scope R0 | `modules/identity/role_seed.py` |
| `[PROPOSAL-ADR]` docs/05 (pagination/envelope/idempotency window) | Diikuti sebagai konvensi default (docs/05 header); dikonfirmasi via ADR terpisah bila PO minta | `shared/pagination.py`, `core/errors.py` |

**Tidak ada task berstatus BLOCKED** pada plan ini: semua area OD OPEN diimplementasikan sebagai seam + default aman terdokumentasi (sesuai arahan evaluasi PREP: default aman boleh jalan, keputusan tetap milik PO). Task yang berubah BLOCKED hanya bila PO menolak default aman terkait saat persetujuan Gate 1.

## 9. Blast radius & rollback

- **Blast radius:** seluruh kode baru (repo belum berisi implementasi) + `docs/api/`, `docs/data-dictionary/` (entitas R0), `docs/ux/mockups/README.md` (A-9), CI workflow. Modul R1 belum ada → tidak ada dampak silang; namun skema R0 adalah fondasi R1 (perubahan skema setelah R1 mahal) — TS-01 wajib hijau sebelum lanjut.
- **Skenario kegagalan & penanganan:**
  1. Tenant scope bocor / permission bypass → test TS-01 gagal → step tidak di-commit; fix di `core/tenant_context.py`/`permissions.py`, bukan pelonggaran test (AGENTS §7).
  2. Migration gagal/berubah → `alembic downgrade -1` + revisi migration; tidak ada patch DB manual.
  3. Auth/session regresi → e2e A-10 gagal → blok Gate; revert commit step terkait.
  4. Implementasi melebihi default aman OD → `TODO-DECISION(OD-xx)` ditandai reviewer; step dikembalikan ke seam.
  5. Scope tumbuh (fitur di luar brief) → kembali ke `/ecc-prep` untuk brief baru, bukan menambah step di sini.
- **Rollback:** git revert per commit atomik (1 task = 1 commit membuat revert per step bersih) + `alembic downgrade` terkait; feature flag tidak diperlukan di R0 (belum ada trafik produksi).

## 10. Gate 1 checklist

- [x] Semua sitasi FR/US/INV/OD/ADR lengkap (tabel §2–§8; brief §2)
- [x] OD ditandai TODO-DECISION, bukan diputuskan sendiri (§8; INV-31)
- [x] Dependency: pin exact version + lisensi dicek — backend S-1: PyPI JSON API dicek 2026-12-28 (fastapi 0.169.1, pydantic 2.14.4, pydantic-settings 2.16.4, sqlalchemy 2.1.10, alembic 1.20.1, psycopg 3.3.11, argon2-cffi 25.1.0, uvicorn 0.58.0, httpx 0.29.0, pytest 9.2.0, ruff 0.17.8, mypy 2.5.0, python-multipart 0.0.37, email-validator 2.4.0, pip-audit 2.10.1) — lisensi semua permissive (MIT/BSD/Apache-2.0; argon2-cffi MIT); image: Docker Hub 2026-12-28 (postgres:18.7, python:3.14.11-slim-trixie). Frontend A-1: npm registry 2026-12-28 (next 16.5.3, react 19.3.1, typescript 5.9.3, eslint 9.39.5, tailwindcss 4.3.5, vitest 5.1.2, msw 3.0.13, @playwright/test 1.66.1, @testing-library/user-event 14.6.15) — semua lisensi permissive (MIT/Apache-2.0/BSD/ISC); `npm audit --audit-level=high` → 0 vulnerabilities; `pip-audit -r requirements.txt` → no known vulnerabilities
- [x] Tidak menyentuh zona terkunci secara melanggar (INV-16): authorization model & schema inti dibangun sesuai spesifikasi PRD/ARD, bukan dimodifikasi melewati spec
- [x] Mapping TS-xx lengkap (§6; TS-01 gate; TS-13 dialihkan ke task terpisah)
- [x] Rollback terdefinisi (§9)
- [x] Tidak ada scope di luar brief (§2/§3 hanya mengincar brief §3 In scope)
- [x] **Persetujuan eksplisit user/PO atas plan ini (Gate 1) — DISETUJUI 28 Desember 2026 (verdict ACC "SETUJU dengan catatan")**

## 11. Execution Log (diisi saat /ecc-execute)

| Step | Status | File berubah | Test + hasil | Catatan/deviasi |
|---|---|---|---|---|
| S-1 | DONE | `backend/requirements.txt`, `backend/pyproject.toml`, `backend/alembic.ini`, `backend/migrations/{env.py,script.py.mako}`, `backend/app/{main.py,models_registry.py}`, `backend/app/core/{config,database,errors}.py`, `backend/Dockerfile`, `backend/tests/unit/test_scaffold.py`, `.github/workflows/ci.yml`, `infra/compose/docker-compose.dev.yml`, `.env.example`, `.gitignore` | `pytest -q` → 2 passed; `ruff check .` → OK; `mypy app` → OK; `alembic upgrade head` → OK (sqlite); `docker compose config --quiet` → OK | DEVIATION: runner lokal hanya Python 3.12.0 (target image tetap python:3.14.11-slim-trixie; kode kompatibel 3.12+); Docker daemon tidak aktif → migration check lokal pakai SQLite, integrasi PostgreSQL belum diverifikasi; `create_app()` + `/api/v1/meta`; lisensi dependency dicek via PyPI/Docker Hub (2026-12-28) |
| S-2 | DONE | `backend/app/core/{tenant_context,permissions,models_base}.py`, `backend/app/shared/{money,numbering,pagination,events}.py`, `backend/tests/unit/{test_core_tenancy,test_shared}.py` | `pytest tests/unit -q` → 6 passed (total suite 8 passed); `ruff check .` OK; `mypy app` OK | Scope hanya dari principal/session; `ensure_scope_matches` menolak scope body (INV-25); permission deny-by-default (INV-26); Money menolak float (INV-02) |
| S-3 | DONE | `backend/app/modules/audit/{models,schemas,repository,service}.py`, `backend/app/shared/masking.py`, `backend/migrations/versions/0001_audit_events.py`, `backend/tests/conftest.py`, `backend/tests/integration/test_audit_write.py` | `pytest -q` → 12 passed; `ruff` OK; `mypy` OK; `alembic upgrade head` → `alembic downgrade base` → upgrade OK (sqlite) | Audit append-only tanpa method update/delete; masking password/token/secret pada write; migration revision `0001_audit_events` (peta label M003) |
| S-4 | DONE | `backend/app/modules/workspace/{models,schemas,repository,service,router}.py`, `backend/app/modules/identity/deps.py` (placeholder), `backend/migrations/versions/0002_workspace_company_branch.py`, `backend/tests/integration/test_workspace.py`, `backend/app/main.py`, `backend/app/core/tenant_context.py` | `pytest -q` → 20 passed (8 test S-4); `ruff` OK; `mypy` OK; `alembic upgrade/downgrade/upgrade` OK | Deactivate-only (tanpa DELETE — 405); audit event tiap mutasi; cross-tenant 404; permission 403 tanpa bocor; `TODO-DECISION(OD-04)` struktur branch_id; `TODO-DECISION(OD-20)` tanpa hard-delete |
| S-5 | DONE | `backend/app/core/security.py`, `backend/app/core/config.py`, `backend/app/core/models_base.py`, `backend/app/modules/identity/{models,schemas,repository,service,deps,router}.py`, `backend/migrations/versions/0003_identity_auth.py`, `backend/app/main.py`, `backend/tests/unit/test_security.py`, `backend/tests/integration/test_auth_session.py` | `pytest -q` → 33 passed (10 test S-5); `ruff` OK; `mypy` OK; `alembic upgrade/downgrade/upgrade` OK | Argon2id; cookie HttpOnly+CSRF double-submit; session expiry/idle/revocation; rate limit config-driven (test max=3); security events; invite one-time token tanpa email (TODO-DECISION(Q6)); bootstrap via env token+password tanpa credential default; MFA hanya seam TODO-DECISION(OD-22); belum ada role/permission (S-6) |
| S-6 | DONE | `backend/app/modules/identity/{models,permission_registry,rbac,schemas,router,service}.py`, `backend/migrations/versions/0004_rbac.py`, `backend/tests/integration/test_rbac.py`, `backend/tests/conftest.py` | `pytest -q` → 37 passed (4 test RBAC); `ruff` OK; `mypy` OK; `alembic upgrade/downgrade/upgrade` OK | Seed 8 role FR-002 AC-2 (skeleton, `TODO-DECISION(Q9)`); permission di-resolve tiap request (AC-5); delegated-admin guard aktif default (AC-6); role assignment teraudit (AC-4); bootstrap owner diberi role owner |
| S-7 | DONE | `backend/app/modules/master_data/{models,schemas,service,router}.py`, `backend/migrations/versions/0005_master_data.py`, `backend/app/main.py`, `backend/tests/integration/test_master_data.py` | `pytest -q` → 41 passed (4 test S-7); `ruff` OK; `mypy` OK; `alembic upgrade/downgrade/upgrade` OK | Kode unik komposit `(workspace_id, company_id, code)` (TODO-DECISION(Q7)); deactivate-only tanpa DELETE; item tanpa costing (OD-02); tax_code tanpa rate (OD-03); konversi UOM tervalidasi (FR-004 AC-6); audit create/update/deactivate |
| S-8 | DONE | `backend/app/modules/master_data/{models,service,router,import_schemas,import_service}.py`, `backend/migrations/versions/0006_master_import.py`, `backend/tests/integration/test_master_import.py` | `pytest -q` → 45 passed (4 test S-8); `ruff` OK; `mypy` OK; `alembic upgrade/downgrade/upgrade` OK | Preview validasi per baris + duplicate candidates; commit wajib `Idempotency-Key`; replay idempotent tidak menduplikasi (INV-06); key lintas batch → 409; file type/size divalidasi (INV-29); commit atomic via `commit=False` + rollback |
| S-9 | DONE | `backend/app/modules/audit/{query_service,router}.py`, `backend/app/modules/identity/service.py` (login-failed workspace context), `backend/app/main.py`, `backend/tests/integration/test_audit_query.py`, `docs/api/openapi-r0.json` (48 paths) | `pytest -q` → 48 passed (3 test S-9); `ruff` OK; `mypy` OK; OpenAPI snapshot dibuat | Audit query scoped workspace + filter + pagination + masking on read; export CSV butuh `audit.export` (403 tanpa); security-events scoped; cross-tenant events tidak bocor |
| A-1 | DONE | `frontend/package.json`, `frontend/package-lock.json`, `frontend/{next.config.ts,tsconfig.json,postcss.config.mjs,eslint.config.mjs,vitest.config.ts}`, `frontend/app/{globals.css,layout.tsx,providers.tsx,page.tsx}`, `frontend/tests/{setup.ts,smoke.test.ts}` | `npm run lint` OK; `npm run typecheck` OK; `npx vitest run` → 1 passed | Dependency pinned exact (npm registry 2026-12-28): next 16.5.3, react 19.3.1, typescript 5.9.3 (peer next <6.1), eslint 9.39.5, tailwindcss 4.3.5, vitest 5.1.2, msw 3.0.13, @playwright/test 1.66.1; npm warn EBADENGINE jsdom 31 butuh node >=22.22.2 (runner node 22.15.0) — test tetap lulus, dicatat risiko dev-env |
| A-2 | DONE | `frontend/lib/{types,i18n,permissions,api-client}.ts`, `frontend/lib/mocks/{handlers,browser,server}.ts`, `frontend/components/ui/{Button,Input,Card,Badge}.tsx`, `frontend/next.config.ts`, `frontend/tests/lib/{i18n-permissions,mocks-contract}.test.ts` | `eslint` OK; `tsc --noEmit` OK; `vitest run` → 11 passed | Kontrak draft + MSW payload meniru skema FastAPI (docs/05); `apiFetch` kirim `X-CSRF-Token` dari cookie; i18n Indonesia; nav permission-aware (INV-26); dev `next build` sukses (10 route) |
| A-3 | DONE | `frontend/features/identity/LoginForm.tsx`, `frontend/app/(auth)/login/page.tsx`, `frontend/tests/components/LoginForm.test.tsx` | Vitest LoginForm → 2 test; total suite frontend saat A-10 = 11 test (6 file), setelah fix-cycle = 15 test (7 file); `eslint`/`tsc` OK | State loading/error/success; pesan Indonesia; tidak ada logika bisnis di client; `useRouter` navigation; MFA tidak ditampilkan (TODO-DECISION(OD-22)) |
| A-4 | DONE | `frontend/components/layout/AppShell.tsx`, `frontend/app/(workspace)/layout.tsx`, `frontend/tests/components/AppShell.test.tsx` | Vitest AppShell: menu sesuai permission, unauthorized state; `eslint`/`tsc` OK | Single company tampil (OD-04); catatan UI hiding bukan kontrol keamanan (INV-26) |
| A-5 | DONE | `frontend/features/workspace/WorkspaceView.tsx`, `frontend/app/(workspace)/settings/{workspace,page}.tsx` | `next build` OK; e2e A-10 create branch lulus | Deactivate-only (TODO-DECISION(OD-20)); edit company & branch; OD-04 catatan single company |
| A-6 | DONE | `frontend/features/identity/{UsersView,RolesView}.tsx`, `frontend/app/(workspace)/settings/{users,roles}/page.tsx` | `next build` OK; e2e A-10 invite + assign role lulus | Invite tanpa email (Q6); matriks role skeleton (Q9); permission actions disembunyikan/disabled sesuai izin |
| A-7 | DONE | `frontend/features/master-data/MasterDataView.tsx`, `frontend/app/(workspace)/settings/master-data/page.tsx` | `next build` OK; e2e A-10 create UOM + item lulus | Tanpa field costing (OD-02), tax code referensi (OD-03); import preview error per baris + duplicate candidates + commit dengan `Idempotency-Key` |
| A-8 | DONE | `frontend/features/audit/AuditView.tsx`, `frontend/app/(workspace)/settings/audit/page.tsx`, `frontend/tests/components/AuditView.test.tsx` | Vitest AuditView: masking + export hanya jika `audit.export`; e2e audit events & LOGIN_SUCCESS tampil | Masking `***` ditampilkan (INV-27); security events scoped |
| A-9 | DONE | `docs/ux/mockups/README.md`, `docs/ux/mockups/SCR-SHELL-01/stitch.png`, `docs/ux/mockups/SCR-SHELL-02/stitch.png` | Registry terisi; snapshot disalin ke folder Screen ID | SCR-SHELL-01/02 = SIAP (snapshot legacy); screen R0 lain = TANPA MOCKUP; URL Stitch TIDAK DICATAT |
| A-10 | DONE | `frontend/playwright.config.ts`, `frontend/tests/e2e/r0-foundation.spec.ts` | `npx playwright test` → **2 passed** (31.1s) dengan backend uvicorn (SQLite hasil `alembic upgrade head`) + Next dev; chromium headless terpasang | Happy path: login → company/branch → invite → accept → assign role → UOM/item → audit; exception: login salah (pesan Indonesia) + auditor nav terbatas + `/settings/users` 403 state; TS-01 e2e |

## 12. Review Round 1 — Fix Log (verdict BLOCK → perbaikan)

Reviewer menemukan 4 HIGH blocking + 1 MEDIUM blocking DoD (M-1). Semua ditangani:

| Finding | Status | Perbaikan | Bukti |
|---|---|---|---|
| H-1 schema drift `uom_conversion` | FIXED | Migrasi `0005_master_data.py` diselaraskan dengan model (`status` saja, tanpa `code`/`name`); test `test_migration_schema.py` menjalankan `alembic upgrade head` nyata lalu `POST /master/uom-conversions` + `/master/items` (mendukung `KERJAI_TEST_DATABASE_URL` PostgreSQL di CI) | `backend/migrations/versions/0005_master_data.py`; `backend/tests/integration/test_migration_schema.py` |
| H-2 status workspace/company tidak ditegakkan | FIXED | `_tenant_is_active` dicek di `login`, `authenticate_token`, `select_workspace`; deactivate workspace/company me-revoke semua sesi aktif; tambah command `POST /workspace/activate` & `/companies/{id}/activate`; test sesi mati + login 403 `TENANT_INACTIVE` + reaktivasi | `identity/service.py`; `workspace/service.py`; `workspace/router.py`; `test_auth_session.py`; `test_workspace.py` |
| H-3 export audit tidak tercatat | FIXED | `GET /audit/events?format=csv` menulis `AuditEvent(action="export", entity="audit_event", after={format,filters,count})` sebelum response; test memverifikasi event | `audit/router.py`; `test_audit_query.py` |
| H-4 seam MFA tidak ada | FIXED | Kolom `role.require_mfa` (migration `0007_mfa_seam`), seed owner/admin `require_mfa=True`; `MeResponse.mfa_required` + `mfa_enforced=false`; login menulis `SecurityEvent("MFA_BYPASS", todo=TODO-DECISION(OD-22))`; tanpa mekanisme faktor | `identity/models.py`; `0007_mfa_seam.py`; `permission_registry.py`; `rbac.py`; `identity/service.py`; `identity/router.py`; `test_auth_session.py` |
| M-1 CI tanpa scan & PG | FIXED | CI: `pip-audit==2.10.1`, `npm audit --audit-level=high`, service `postgres:18.7`, migration check PG naik/turun, `KERJAI_TEST_DATABASE_URL` untuk migration smoke; versi tool dipin (`python 3.14.11`, `node 22.24.0`) | `.github/workflows/ci.yml` |
| M-2 PATCH null → 500 | FIXED | Tolak `null` pada field non-nullable (`company`, master data `code/name/base_uom_id`) → 422; test | `workspace/service.py`; `master_data/service.py`; `test_workspace.py`; `test_master_data.py` |
| M-3 IntegrityError → 500 | FIXED | Exception handler `IntegrityError` → 409 `DUPLICATE_CODE`/`INTEGRITY_ERROR` | `core/errors.py` |
| M-4 X-Correlation-ID tanpa validasi | FIXED | `sanitize_correlation_id` (regex aman ≤64 char; lainnya generate UUID); test header 200 char | `core/errors.py`; `test_config_and_errors.py`; `test_auth_session.py` |
| M-5 default produksi tidak aman | FIXED | `Settings` validator: production wajib `cookie_secure=true` + 5 env Q5 eksplisit (fail-closed start); dokumentasi `.env.example`; test | `core/config.py`; `.env.example`; `test_config_and_errors.py` |
| M-6 enumerasi email lintas tenant | FIXED | Undangan email existing → respons netral 201 `user: null` + token dummy + audit `invite_noop`; test | `identity/service.py`; `identity/schemas.py`; `identity/router.py`; `test_auth_session.py` |
| M-7 deviasi kontrak plan | FIXED (sebagian) | `role_codes[]` didukung saat invite (guard `role.admin`, validasi role lebih dulu); seam OIDC `core/oidc.py`; `branch.company_id` dibatasi scope company; `Idempotency-Key` invite TIDAK diimplementasikan → dicatat sebagai DEVIATION (retry undangan kini netral/no-op); OpenAPI snapshot diperbarui (50 path) | `identity/router.py`; `core/oidc.py`; `workspace/service.py`; `docs/api/openapi-r0.json` |
| M-8 cakupan test | FIXED | +14 test backend (total 62): transisi state invalid, permission/cross-tenant/branch/scope, MFA seam, export audit, migration smoke, null patch, invite role_codes/netral, correlation header, production guard, OIDC; +4 test komponen frontend (total 15): WorkspaceView, UsersView, RolesView, MasterDataView; e2e +1 skenario rate limit (total 3 lulus). Cross-tenant e2e tidak ditambahkan (dibuktikan TS-01 backend) — dicatat DEVIATION | `backend/tests/**`; `frontend/tests/components/Views.test.tsx`; `frontend/tests/e2e/r0-foundation.spec.ts` |
| M-9 dokumen tidak diperbarui | FIXED | `docs/data-dictionary/README.md` (entitas/tabel R0), `docs/api/README.md` (index snapshot + regenerasi), status/checklist Gate 1, ralat angka log, section ini | file terkait |
| L-1 scope company | FIXED | Filter `company_id` pada audit/security event, list user, role list/assignment, branch list; test branch cross-company | `audit/query_service.py`; `identity/service.py`; `identity/rbac.py`; `workspace/repository.py`; `test_workspace.py` |
| L-2 append-only DB | PARTIAL | Guard ORM `before_update`/`before_delete` + test; DB-level grant/trigger tetap item operasional (dicatat risiko) | `audit/models.py`; `test_audit_write.py` |
| L-3 reason role assignment | FIXED | Field `reason` opsional pada `RoleAssignmentRequest` → audit `reason`; test | `identity/schemas.py`; `identity/rbac.py`; `identity/router.py`; `test_rbac.py` |
| L-4 `ensure_scope_matches` | PARTIAL | Branch company & role assignment company divalidasi terhadap scope; helper tetap tersedia untuk endpoint baru | `workspace/service.py`; `identity/rbac.py` |
| L-5 `If-Match`/`as_of` | PARTIAL | `meta.as_of` ditambahkan pada semua envelope list; `If-Match` optimistic concurrency TIDAK diimplementasikan → DEVIATION | `shared/pagination.py`; `test_shared.py` |
| L-6 pin CI/FK ondelete | FIXED | Versi Python/Node CI dipin; `ondelete="RESTRICT"` pada FK migrasi master data disamakan dengan model | `.github/workflows/ci.yml`; `0005_master_data.py` |
| L-7 i18n & UI | FIXED | String hardcoded dipindah ke `lib/i18n.ts`; tombol edit jadi "Edit"; aksi deactivate workspace ditambahkan | `frontend/lib/i18n.ts`; `features/workspace/WorkspaceView.tsx`; `features/identity/UsersView.tsx`; `features/master-data/MasterDataView.tsx` |
| L-8 sitasi komponen | FIXED | Komentar sitasi FR/INV ditambahkan pada komponen utama | `components/layout/AppShell.tsx`; `features/**` |

### Verifikasi akhir fix-cycle (lokal)

- Backend: `pytest -q` → **62 passed**; `ruff check .` → OK; `mypy app` → OK; `alembic upgrade head` → `downgrade base` → `upgrade head` OK (termasuk `0007_mfa_seam`); `pip-audit -r requirements.txt` → no known vulnerabilities.
- Frontend: `npm run lint` OK; `npm run typecheck` OK; `npx vitest run` → **15 passed** (7 file); `npm run build` OK; `npm audit --audit-level=high` → 0 vulnerabilities; `npx playwright test` → **3 passed** (happy path, invalid login + auditor nav, rate limit).
- CI remote dan PostgreSQL 18.7 nyata belum dijalankan di mesin lokal (config CI sudah disiapkan; migration smoke mendukung `KERJAI_TEST_DATABASE_URL`).

### Daftar DEVIATION yang diterima sadar (bukan silent)

1. Runner lokal Python 3.12.0 (image target `python:3.14.11-slim-trixie`); OD-24 tetap OPEN.
2. Docker daemon tidak aktif → verifikasi DB lokal SQLite; PostgreSQL 18 + RLS diverifikasi hanya via konfigurasi CI (belum dieksekusi remote).
3. `Idempotency-Key` belum diterapkan pada invite user (retry undangan = respons netral no-op; import commit sudah idempoten).
4. `If-Match` optimistic concurrency belum diterapkan; `as_of` sudah ada di meta.
5. Batas angka Q5 (session TTL, idle, rate limit, password policy) tetap placeholder config; production fail-closed mewajibkan env eksplisit.
6. Role permission matrix masih skeleton FR-002 AC-2 sampai PO memutuskan Q9 (IT Admin/Company Admin).
7. Append-only audit di lapisan aplikasi/ORM; hardening grant/trigger DB belum ada.
8. E2E cross-tenant deny tidak ditambahkan (dibuktikan test integrasi backend TS-01); e2e rate-limit ditambahkan.
9. `frontend/AGENTS.md` dan `next-env.d.ts` adalah file generated Next.js yang ikut di-commit agar tree bersih.

## 13. Review Round 2 — Fix Log (verdict BLOCK → perbaikan)

| Finding | Status | Perbaikan | Bukti |
|---|---|---|---|
| **F1 (HIGH)** company scope tidak ditegakkan | FIXED | Filter `company_id == scope.company_id` diterapkan pada: `CompanyRepository.list/get` + `get_company` (cross-company → 404), `BranchRepository.get/list` + `update_branch`, `_get_user_in_scope` (identity service & rbac), `list_user_roles`/`assign_role`; test negatif company A vs B (company list/get/patch/deactivate, user list/lock/role-assign, branch patch) | `workspace/{repository,service}.py`; `identity/{service,rbac}.py`; `test_workspace.py::test_company_scope_isolation_within_workspace` |
| **F2 (HIGH)** jalur reaktivasi mati | FIXED | Endpoint activate berbasis sesi dihapus. Reaktivasi resmi hanya via operator: `POST /api/v1/auth/setup/reactivate` dengan header `X-Bootstrap-Token` (tanpa sesi), menulis audit `reactivate` (source=bootstrap) + security event `TENANT_REACTIVATED`; test HTTP alur nyata (owner deactivate → sesi 401 → login 403 → operator 403 tanpa token → operator 200 → login 200) | `workspace/service.py::operator_reactivate`; `identity/router.py`; `test_auth_session.py::test_inactive_company_denies_login_and_revokes_session`; `test_workspace.py` (endpoint activate 404) |
| **F3 (MEDIUM)** invite + role_codes tidak atomik | FIXED | `validate_roles_for_scope` (eksistensi + delegated-admin subset) dijalankan SEBELUM user dibuat; `assign_role(commit=False)` di dalam satu transaksi `invite_user` dengan rollback saat gagal; test admin mengundang `role_codes=["owner"]` → 403 dan jumlah User/Membership/InviteToken/AuditEvent tidak berubah | `identity/rbac.py`; `identity/service.py`; `identity/router.py`; `test_rbac.py::test_invite_with_role_codes_is_atomic_on_delegated_guard_failure` |
| **F4 (MEDIUM)** event accept-invite tanpa scope | FIXED | `accept_invite` mengambil membership user aktif dan mengisi `workspace_id`/`company_id` pada audit `accept_invite` + security event `INVITE_ACCEPTED`; test event terlihat di `/audit/events?action=accept_invite` & `/audit/security-events?event_type=INVITE_ACCEPTED` | `identity/service.py`; `test_auth_session.py::test_accept_invite_events_are_workspace_scoped` |
| **F5 (MEDIUM)** CI belum build/e2e | FIXED | CI frontend menjalankan `npm run build`; tambah job `e2e` (PostgreSQL 18.7 + Playwright chromium + `npm run e2e`); `playwright.config.ts` mendukung `KERJAI_E2E_PYTHON` & `KERJAI_E2E_DATABASE_URL` | `.github/workflows/ci.yml`; `frontend/playwright.config.ts` |
| **F6 (MEDIUM)** test negatif per endpoint | FIXED | Tambah test: security-events tanpa `audit.view` → 403; user status tanpa `user.update` → 403; master PATCH/deactivate cross-tenant → 404; company-scope isolation; invite atomik; reaktivasi operator; accept-invite scoped; transisi state invalid; rate limit e2e | `test_audit_query.py`; `test_rbac.py`; `test_master_data.py`; `test_workspace.py`; `test_auth_session.py` |
| **F7 (LOW)** envelope list / deviasi header | PARTIAL | List master + audit memakai envelope `{data,meta}`; list `companies/branches/users/roles` masih plain array → DEVIATION dicatat (butuh persetujuan PO); deviasi `Idempotency-Key` invite & `If-Match` tetap tercatat | `01-plan.md` §13 |
| **F8 (LOW)** string UI hardcoded | FIXED | `<th>Status</th>/<th>Aksi</th>` → `common.status/actions`; `Pilih role` → `users.selectRole` | `frontend/lib/i18n.ts`; `MasterDataView.tsx`; `UsersView.tsx` |
| **F9 (LOW)** rate limiter in-memory | RISK DICATAT | Limiter in-memory per proses, key email; tetap placeholder Q5. Dicatat sebagai risiko operasional; rencana storage bersama (DB/Redis via ADR) setelah Q5 diputuskan | catatan §13 |
| **F10 (LOW)** drift `ondelete` | FIXED | `ondelete="RESTRICT"` disamakan pada migrasi `0002`, `0003`, `0004` (workspace/company/branch/identity/rbac) sesuai model | `migrations/versions/0002..0004` |
| **F11 (LOW)** append-only audit DB-level | RISK DICATAT | Guard ORM tetap; hardening grant/trigger DB dicatat backlog terpisah (FR-100 AC-3; INV-27) | catatan §13 |

### Verifikasi akhir Round 2 (lokal)

- Backend: `pytest -q` → **68 passed**; `ruff check .` → OK; `mypy app` → OK; `alembic upgrade head → downgrade base → upgrade head` → OK; `pip-audit -r requirements.txt` → no known vulnerabilities.
- Frontend: `npm run lint` OK; `npm run typecheck` OK; `npx vitest run` → **15 passed**; `npm run build` OK; `npx playwright test` → **3 passed**; `npm audit --audit-level=high` → 0 vulnerabilities.
- OpenAPI snapshot: 49 path (activate endpoint sesi dihapus; setup/reactivate ditambah; skema invite/MFA diperbarui).

### Tambahan DEVIATION tercatat

10. List `GET /companies`, `/branches`, `/identity/users`, `/identity/roles` masih mengembalikan array polos (bukan envelope `{data,meta}` dokumen 05 §4); list master data & audit memakai envelope. Perlu persetujuan PO atau task konversi terpisah.
11. Rate limiter login in-memory per proses (F9) — perlu storage bersama setelah Q5 diputuskan.
12. Append-only audit di lapisan aplikasi/ORM; DB grant/trigger (F11) adalah item backlog terpisah.

## 14. Review Round 3 — Fix Log (verdict BLOCK → perbaikan)

| Finding | Status | Perbaikan | Bukti |
|---|---|---|---|
| **F-01 (HIGH)** PATCH currency code lewat validasi ISO | FIXED | Tambah `CurrencyUpdate` dengan validator `validate_currency` (uppercase + ISO-4217 alpha-3); `RESOURCES["currencies"].update_schema = CurrencyUpdate`; invalid (`US`, `RUPIAH`) → 422 `VALIDATION_FAILED` sebelum DB; valid (`usd` → `USD`); test PATCH valid/invalid; migration-smoke tetap mencakup schema PG | `master_data/schemas.py`; `master_data/service.py`; `test_master_data.py::test_patch_currency_code_validation` |
| **F-02 (MEDIUM)** landing tidak permission-aware / seleksi workspace | FIXED | `LoginForm` redirect ke `/settings`; halaman `/settings` = `LandingView` permission-aware (menampilkan workspace/company + tautan hanya dari `visibleNav(me.permissions)`, state `noAccess` bila kosong); tidak ada redirect paksa ke `/settings/workspace` (403 untuk auditor); E2E diperbarui (admin landing → klik Workspace & Company; auditor landing tanpa error) | `features/workspace/LandingView.tsx`; `app/(workspace)/settings/page.tsx`; `LoginForm.tsx`; e2e |
| **F-03 (LOW)** `Membership.status` tidak dicek saat auth | FIXED | `authenticate_token` memverifikasi membership aktif `(user_id, workspace_id, company_id)`; jika tidak ada → revoke sesi (`membership_inactive`) + 401; `effective_permissions` join `membership` aktif; test negatif membership INACTIVE → 401 | `identity/service.py`; `identity/rbac.py`; `test_rbac.py::test_inactive_membership_denies_session` |
| **F-04 (LOW)** drift `ondelete` role_permission | FIXED | Model `RolePermission.role_id` disamakan ke `ondelete="RESTRICT"` (sesuai migrasi `0004`); catatan F10 kini akurat untuk seluruh FK | `identity/models.py`; `0004_rbac.py` |
| **F-05 (MEDIUM)** cakupan test negatif | FIXED (parsial) | Tambah test negatif: import preview/commit permission-denied + cross-tenant, uom-conversion permission/envelope, workspace/branch permission; test komponen error/empty/landing permission-aware (18 test frontend); total backend 73. Integration test tenant/RBAC tetap SQLite lokal; PostgreSQL hanya migration smoke via `KERJAI_TEST_DATABASE_URL` di CI (dicatat deviasi) | `test_master_import.py`; `test_master_data.py`; `test_workspace.py`; `frontend/tests/components/Views.test.tsx` |
| **F-06 (LOW)** `TODO-DECISION(OD-24)` tidak ditandai | FIXED | Komentar `TODO-DECISION(OD-24)` ditambahkan di `pyproject.toml` beserta deviasi runner lokal 3.12 vs CI/image 3.14.11 | `backend/pyproject.toml` |
| **F-07 (LOW)** `/meta` membocorkan environment | FIXED | Respons anonim `/api/v1/meta` kini hanya `{app}` (field `environment` dihapus) | `backend/app/main.py`; `tests/unit/test_scaffold.py` |
| **F-08 (LOW)** envelope `uom-conversions` tanpa meta | FIXED | `GET /master/uom-conversions` mengembalikan `{data, meta}` dengan pagination (`page`, `page_size`) seperti list master lain | `master_data/router.py`; `test_master_data.py::test_uom_conversion_permission_and_envelope` |

### Verifikasi akhir Round 3 (lokal)

- Backend: `pytest -o addopts="" -q` → **73 passed**; `ruff check .` → OK; `mypy app` → OK.
- Frontend: `npm run lint` → OK; `npm run typecheck` → OK; `npx vitest run` → **18 passed**; `npm run build` → OK; `npx playwright test` → **3 passed**.
- OpenAPI snapshot diperbarui (49 path; parameter pagination `uom-conversions`).
- Backlog/deviasi tetap: integration suite PostgreSQL penuh (saat ini SQLite lokal + migration smoke PG di CI), list `companies/branches/users/roles` plain array, rate limiter in-memory, append-only audit DB grant/trigger, `Idempotency-Key` invite, `If-Match`.
