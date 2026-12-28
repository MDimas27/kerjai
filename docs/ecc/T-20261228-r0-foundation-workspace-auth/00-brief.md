# Task Brief — T-20261228-r0-foundation-workspace-auth

| Field | Nilai |
|---|---|
| Task ID | T-20261228-r0-foundation-workspace-auth |
| Tanggal | 28 Desember 2026 |
| Sumber request | User/PO — fondasi R0 Foundation: Workspace & Company (FR-001), User & Role (FR-002), Authentication & session (FR-003), Master data (FR-004), Audit trail (FR-100); referensi `docs/08-execution-roadmap.md` stage R0 Foundation |
| Stage | PREP |
| Status | READY untuk `/ecc-plan` (dengan TODO-DECISION untuk OD OPEN — lihat §4, §8, §9) |

## 1. Ringkasan tugas

Implementasi fondasi rilis **R0 Foundation** (`docs/01-context-brief.md` §4; `docs/08-execution-roadmap.md` §7 Wave 0–1): workspace & company setup (FR-001), user & role management (FR-002), authentication & session security (FR-003), master data dasar item/customer/supplier/unit/warehouse/tax (FR-004), dan audit trail (FR-100). R0 adalah prasyarat semua rilis berikutnya: identitas, scope tenant, RBAC, master reference, dan jejak audit harus benar sebelum transaksi R1 dibangun (`docs/01-context-brief.md` §4). Stage ini adalah **PREP (riset & konteks saja)** — tidak menulis kode, migration, atau test.

Task ini memetakan ke task Wave 0 roadmap `T-…-phase0-identity` (FR-001/002/003) dan bagian `T-…-phase0-platform` untuk audit (FR-100), serta screen Wave 1 `SCR-SHELL-02`, `SCR-SHELL-01`, `SCR-WS-01/02`, `SCR-USR-01`, `SCR-ROLE-01`, master data `SCR-ITEM/CUST/SUPP/WHS/MSET-*`, dan `SCR-AUD-01` (`docs/08-execution-roadmap.md` §6.A, §6.C, §6.L, §7).

## 2. Requirement & sitasi

| Ref | Sumber | Relevansi |
|---|---|---|
| FR-001 AC-1..5 | `docs/prd/KERJAI_PRD_User_Stories_v2.0.md` §4.1 | Workspace & company setup: ID unik + status; company legal name/display name/currency/timezone/alamat; scope transaksi; non-member ditolak; deletion ikut retention/export |
| FR-002 AC-1..6 | `docs/prd/KERJAI_PRD_User_Stories_v2.0.md` §4.1 | User & role: undang/aktifkan/nonaktifkan/kunci user; role standar; permission view/create/update/submit/approve/post/export/admin; role assignment diaudit; efek perubahan role; batas delegated admin |
| FR-003 AC-1..6 | `docs/prd/KERJAI_PRD_User_Stories_v2.0.md` §4.1 | Auth & session: password hashing standar; session expiry/revocation; MFA untuk role sensitif; rate limit login gagal; audit login penting; tanpa credential default bersama |
| FR-004 AC-1..6 | `docs/prd/KERJAI_PRD_User_Stories_v2.0.md` §4.1 | Master data: kode unik dalam scope; data terpakai tak dihapus (dinonaktifkan); perubahan field penting tercatat; CSV import preview/validasi/error per baris/idempotency; duplicate candidates; unit conversion valid |
| FR-100 AC-1..5 | `docs/prd/KERJAI_PRD_User_Stories_v2.0.md` §4.11 | Audit trail: jenis aksi tercatat; field record (actor, action, entity, entity ID, timestamp, before/after, reason, request ID, source); user biasa tak bisa hapus; dapat dicari role berwenang; sensitive field dimasking |
| US-070, US-071 | `docs/prd/KERJAI_PRD_User_Stories_v2.0.md` §5 Epic E08 | Acceptance audit: before/after diff, actor/timestamp/source tersedia, audit export dibatasi permission, sensitive fields dimasking |
| INV-01 s.d. INV-11 | `docs/03-invariants-guardrails.md` §A | INV-01 metadata record (scope, actor, source, timestamps, cross-ref); INV-02 money `NUMERIC` + currency eksplisit & qty/UOM precision; INV-06 idempotency command retry-sensitive (mis. import, undangan user); INV-07 nomor/kode unik dalam uniqueness scope jelas; INV-11 transisi status via state machine tanpa endpoint update-status generik |
| INV-25 s.d. INV-29 | `docs/03-invariants-guardrails.md` §D | INV-25 scope dari session bukan request body; INV-26 otorisasi server-side tiap endpoint (UI hiding bukan kontrol); INV-27 audit append-oriented + masking sensitive field; INV-28 secrets tidak di repo/log + security baseline + MFA role sensitif; INV-29 upload validation (jika ada CSV/attachment — CSV import FR-004 AC-4) |
| INV-30 s.d. INV-35 | `docs/03-invariants-guardrails.md` §E | INV-30 dilarang mengarang rule akuntansi/pajak/costing & melonggarkan authorization; INV-31 OD OPEN → `TODO-DECISION(OD-xx)`; INV-32 dependency pinned exact + cek lisensi; INV-33 tanpa klaim performa/offline/accounting tanpa bukti; INV-34 demo data berlabel terpisah; INV-35 semua pekerjaan via ECC |
| INV-16 | `docs/03-invariants-guardrails.md` §B | Zona terkunci AI termasuk authorization model, schema inti, encryption/secrets, audit retention — tidak boleh diubah AI mandiri |
| OD-04 (OPEN) | `docs/04-open-decisions-register.md` | Multi-company/branch: aktif di MVP vs single company siap ekspansi — memengaruhi model data & UI switcher (lihat §4) |
| OD-22 (OPEN) | `docs/04-open-decisions-register.md` | Kebijakan MFA & remote support access — role wajib MFA & mekanisme (lihat §4) |
| OD-20 (OPEN) | `docs/04-open-decisions-register.md` | Retensi/deletion data & lokasi backup — relevan FR-001 AC-5 (workspace deletion/export) |
| OD-03 (OPEN) | `docs/04-open-decisions-register.md` | Aturan pajak & penomoran faktur Indonesia — relevan master tax code (FR-004) |
| OD-02 (OPEN) | `docs/04-open-decisions-register.md` | Metode costing + policy negative stock — relevan field item master (SCR-ITEM-02) |
| OD-24 (OPEN) | `docs/04-open-decisions-register.md` | Target minor Python (3.14 vs 3.13 fallback) — prasyarat scaffold backend bila belum ada |
| ARD §5.2, §5.3 | `docs/ard/KERJAI_ARD_Tech_Stack_v1.1.md` | Struktur modular monolith (`core/`, `modules/identity|workspace|master_data|audit`, `shared/money|numbering`) + use case 7 langkah |
| ARD §6.2–§6.4, §10.1–§10.4, §11 | `docs/ard/KERJAI_ARD_Tech_Stack_v1.1.md` | Modelling rules (UUID, NUMERIC, UTC, tenant scope); multi-tenancy (workspace_id/company_id/opsional branch_id, scope dari session); auth Argon2id + sesi + OIDC seam; audit events; API `/api/v1` UUID, idempotency, correlation ID |
| ARD §4.1, §14 | `docs/ard/KERJAI_ARD_Tech_Stack_v1.1.md` | Struktur frontend (`(auth)`, `(workspace)`, `lib/auth`, `lib/permissions`); workflow repo, migration hanya Alembic, ADR per keputusan |
| PRD §3.1, §7.1, §7.5, §7.6, §8, §9.2 | `docs/prd/…v2.0.md` | Identity/tenancy rules; security NFR (server-side auth, tenant isolation tests, MFA privileged roles); i18n UI Indonesia; correlation ID; logical entities (Workspace, Company, Branch, User, Role, Permission, Membership, Session, Item, Customer, Supplier, UOM, Warehouse, TaxCode, Currency, AuditEvent, SecurityEvent); approval policy invariants (role resolve ≥1 user aktif) |
| Sitemap §1.4, §2.1, §2.2, §3, §3.1, §5.1 Flow A, §10.3, §12.1 | `docs/ux/KERJAI_Sitemap_User_Flow_v1.0.md` | Navigasi permission-aware; global shell (workspace/company switcher); role-based nav; Flow A onboarding (provision workspace → company/branch → timezone/currency → undang user → assign role → import master → preview/validasi → approval policy); empty/loading/error states; nav acceptance |
| docs/05 §2, §5, §7, §9 | `docs/05-api-conventions.md` | Header wajib (`Idempotency-Key`, `X-Correlation-ID`, `If-Match`); error envelope + kode domain; audit commit bersama transaksi; checklist endpoint baru |
| docs/06 §2 TS-01, §4 | `docs/06-testing-strategy.md` | Suite R0 gate: TS-01 tenant isolation & RBAC; aturan test per fitur (permission denied, cross-tenant denied, test negatif invarian) |
| docs/08 §6.A, §6.C, §6.L, §7 Wave 0–1 | `docs/08-execution-roadmap.md` | Registry screen R0 terkait (SCR-SHELL-01/02, SCR-WS-01/02, SCR-USR-01, SCR-ROLE-01, SCR-ITEM/CUST/SUPP/WHS/MSET-*, SCR-AUD-01) + urutan wave & catatan OD |

## 3. Scope

- **In scope (untuk `/ecc-plan` dan implementasi berikutnya; stage PREP ini hanya analisis):**
  - **FR-001 Workspace & Company setup:** entitas Workspace (ID unik, status aktif/nonaktif), Company (nama legal, display name, currency dasar, timezone, alamat opsional), Branch/Location dasar sebagai struktur siap ekspansi (catatan SCR-WS-02), scope tenant pada seluruh tabel tenant-owned, penolakan non-member, nonaktifkan workspace tanpa hard-delete.
  - **FR-002 User & Role management:** undang/aktifkan/nonaktifkan/kunci user, membership workspace/company, role standar (lihat CONFLICT di §7), permission granular (`view/create/update/submit/approve/post/export/admin`), audit role assignment, pembatasan delegated admin.
  - **FR-003 Authentication & session security:** password hashing Argon2id (ARD §10.1), session dengan expiry + revocation, rate limit login gagal, audit/security log event login penting, tanpa credential default bersama, seam OIDC (tanpa membangun IdP), seam kebijakan MFA (`TODO-DECISION(OD-22)`).
  - **FR-004 Master data:** CRUD + nonaktifkan (bukan hapus bila terpakai) untuk Item, Customer, Supplier, Unit/UOM (+ unit conversion valid), Warehouse, TaxCode (referensi data saja — tanpa mesin pajak), kode unik dalam scope, audit perubahan field penting, CSV import dengan preview/validasi/error per baris/idempotency/duplicate candidates.
  - **FR-100 Audit trail:** pencatatan aksi (create/update/submit/approve/reject/post/reverse/export/config change/login/security event), field record lengkap (INV-27, FR-100 AC-2), append-oriented tanpa hapus oleh user biasa, pencarian terbatas role berwenang, masking sensitive fields.
  - **Fondasi teknis terkait:** `core/` (config, database, security, tenant_context, permissions, errors); `shared/money.py` (NUMERIC + currency, INV-02) dan `shared/numbering.py` (INV-07); Alembic migration untuk tabel R0; OpenAPI snapshot di `docs/api/`; test `TS-01` (tenant isolation & RBAC) + test permission/idempotency; audit event pada aksi sensitif.
  - **UI R0 terkait screen registry** (jika dijalankan dalam siklus ini): login/workspace selection (SCR-SHELL-02), global shell role-based nav (SCR-SHELL-01), workspace/company/branch settings (SCR-WS-01/02), users (SCR-USR-01), roles & permissions (SCR-ROLE-01), master data lists/forms (SCR-ITEM-01/02, SCR-CUST-01, SCR-SUPP-01/02, SCR-WHS-01, SCR-MSET-01), audit & security logs (SCR-AUD-01) — seluruhnya permission-aware, i18n Bahasa Indonesia, state loading/empty/error (Sitemap §10.3).
- **Out of scope:**
  - Menulis kode FastAPI/route, model SQLAlchemy, schema Next.js, migration, atau test pada stage PREP ini (larangan stage).
  - Modul transaksi R1: purchasing, inventory/stock ledger, sales, finance/AR/AP/GL (FR-010 s.d. FR-044), approval engine/workflow (FR-080/075) — R1/R3.
  - Dokumen (FR-090), health (FR-101), backup/restore (FR-102), licensing (FR-103), AI (FR-060 s.d. FR-064), adaptive config (FR-070 s.d. FR-077) — task/lini terpisah (`docs/08` §7 Wave 0/1).
  - Implementasi **multi-company aktif** / UI switcher multi-company (OD-04 OPEN) — hanya struktur siap ekspansi.
  - Implementasi mekanisme MFA (TOTP/WebAuthn/OTP) dan remote support access (OD-22 OPEN) — hanya seam/kebijakan.
  - Mesin perhitungan pajak / tarif default (OD-03 OPEN), costing/valuation (OD-02 OPEN), opening balance & migrasi data historis (OD-05 OPEN), proses retention/export workspace (OD-20 OPEN).
  - Keputusan bisnis untuk OD yang masih OPEN (INV-31).
- **Release target:** **R0 Foundation** (`docs/01-context-brief.md` §4; `docs/08-execution-roadmap.md` §7 Wave 0–1).

## 4. Open decisions terdampak

| OD | Status | Dampak jika OPEN | Default aman sementara |
|---|---|---|---|
| OD-04 | OPEN | Model data tenant (single vs multi-company/branch) & UI workspace/company switcher; penghitungan scope di semua repository | Struktur siap ekspansi: `workspace_id` + `company_id` (+ `branch_id` opsional) pada baris tenant-owned (ARD §6.3); UI menampilkan single company (SCR-WS-01/02); **tidak** mengaktifkan perilaku/switcher multi-company; `TODO-DECISION(OD-04)` |
| OD-22 | OPEN | Role yang wajib MFA & mekanisme akses sementara/remote support; FR-003 AC-3; INV-28 | Default aman: kebijakan "MFA diwajibkan untuk role sensitif" disimpan sebagai seam/flag; **tidak** mengimplementasikan mekanisme faktor MFA (TOTP/WebAuthn/OTP) tanpa keputusan PO; `TODO-DECISION(OD-22)`. Lihat §8 untuk pertanyaan jalur login admin/bootstrap sementara |
| OD-20 | OPEN | FR-001 AC-5 (workspace deletion/export mengikuti retention/export process); FR-090 delete | R0 tanpa hard-delete: workspace hanya dinonaktifkan (status nonaktif); proses retensi/export belum dibuat; `TODO-DECISION(OD-20)` |
| OD-03 | OPEN | FR-004 master `TaxCode`: apakah ada tarif/aturan pajak & penomoran faktur | TaxCode hanya master referensi data (kode, nama, atribut yang diputuskan PO); **tanpa** tarif default, tanpa mesin perhitungan pajak, tanpa aturan penomoran faktur; `TODO-DECISION(OD-03)` |
| OD-02 | OPEN | Field costing/valuation pada item master (SCR-ITEM-02) | Tidak ada field/enforcement costing atau valuation di R0; seam field bila skema butuh, tanpa default metode; `TODO-DECISION(OD-02)` |
| OD-24 | OPEN | Versi minor Python untuk scaffold backend (bila task ini mencakup scaffold) | ARD §5.1 menyebut Python 3.14 (pinned minor); fallback 3.13 hanya bila dependensi blokir dan diputuskan; `TODO-DECISION(OD-24)` bila muncul blocker |

Catatan: OD-06 (SoD/approval default) tidak diimplementasikan di R0 (approval engine R1) tetapi memengaruhi implikasi FR-002 AC-6 (`delegated administration`) — belum diaktifkan; jangan mengarang aturan delegasi. OD-04/OD-22/OD-20/OD-03/OD-02 **tidak boleh diputuskan** oleh agent (INV-31; AGENTS §4).

## 5. File/struktur terdampak

Repo saat ini **belum berisi kode implementasi** (`backend/`, `frontend/`, `infra/` belum ada; hanya `docs/`, `.opencode/`, `AGENTS.md`, `README.md`; branch `main` belum punya commit — dicek via `git status`). Karena itu brief ini menetapkan **struktur target** sesuai ARD §5.2 (backend), ARD §4.1 (frontend), dan ARD §14 (repo). File yang benar-benar dibuat akan dirinci di `01-plan.md`.

```text
backend/                                  # ARD §5.2
├── app/
│   ├── main.py
│   ├── core/
│   │   ├── config.py  database.py  security.py
│   │   ├── tenant_context.py  permissions.py  errors.py
│   ├── modules/
│   │   ├── workspace/                    # FR-001: workspace, company, branch
│   │   ├── identity/                     # FR-002/FR-003: user, role, permission, membership, session, auth
│   │   ├── master_data/                  # FR-004: item, customer, supplier, uom, warehouse, tax_code, currency
│   │   └── audit/                        # FR-100: audit_event, security_event, query, masking
│   ├── shared/
│   │   ├── money.py                      # INV-02 NUMERIC + currency
│   │   ├── numbering.py                  # INV-07 uniqueness/numbering service
│   │   ├── pagination.py  events.py
│   └── workers/
├── migrations/                           # Alembic (hanya via migration — AGENTS §7)
└── tests/ (unit, integration, security, contract)   # TS-01 gate; security: cross-tenant/role deny

frontend/                                 # ARD §4.1
├── app/
│   ├── (auth)/                           # login, seleksi workspace (SCR-SHELL-02)
│   └── (workspace)/
│       ├── settings/                     # SCR-WS-01/02, SCR-USR-01, SCR-ROLE-01, SCR-AUD-01, master settings
│       └── …                             # master data screens (SCR-ITEM/CUST/SUPP/WHS/MSET)
├── components/ (layout, data-table, forms, shared)
├── features/ (identity, workspace, master-data, audit)
├── lib/ (api-client, auth, permissions, validation)
└── tests/

docs/
├── api/                                  # OpenAPI snapshot per release (docs/05 §8)
├── data-dictionary/                      # entitas kanonik R0 (belum ada isi saat ini)
├── adr/                                  # ADR baru bila ada keputusan teknis material (ARD §14)
├── ecc/T-20261228-r0-foundation-workspace-auth/  # 00-brief.md (file ini), 01-plan.md berikutnya
docs/ux/mockups/                          # referensi visual (registry belum terisi — lihat §7/§8)
```

Referensi screen & mockup: folder mockup yang sudah ada antara lain `docs/ux/mockups/scr_shell_02_login_workspace_selection/` dan `docs/ux/mockups/scr_shell_01_mobile_global_shell_module_directory/`; namun `docs/ux/mockups/README.md` §2 masih berisi baris contoh (belum ada entri `SIAP` untuk Screen ID R0) — catat sebagai risiko/open question (§8).

## 6. Acceptance criteria (dari PRD, diringkas + ID)

**FR-001 — Workspace and company setup** (`docs/prd` §4.1)
1. Workspace memiliki ID unik dan status aktif/nonaktif (FR-001 AC-1).
2. Company memiliki nama legal, display name, currency dasar, timezone, dan alamat opsional (FR-001 AC-2).
3. Setiap transaksi wajib menyimpan workspace/company scope (FR-001 AC-3; INV-01; ARD §6.3).
4. User yang bukan anggota workspace menerima akses ditolak (FR-001 AC-4; INV-25; TS-01).
5. Workspace deletion tidak menghapus transaksi secara langsung; mengikuti retention/export process (FR-001 AC-5) → R0: nonaktifkan tanpa hard-delete; `TODO-DECISION(OD-20)` untuk proses retensi.

**FR-002 — User and role management** (`docs/prd` §4.1)
6. Admin dapat mengundang, mengaktifkan, menonaktifkan, dan mengunci user (FR-002 AC-1).
7. Role standar tersedia: Owner, Finance, Sales, Purchasing, Warehouse, Operations, Auditor, Admin (FR-002 AC-2) — lihat CONFLICT penamaan role di §7.
8. Permission dipisahkan untuk `view/create/update/submit/approve/post/export/admin` (FR-002 AC-3).
9. Role assignment dicatat di audit (FR-002 AC-4; FR-100; INV-27).
10. Perubahan role berlaku pada request berikutnya atau setelah session refresh sesuai security policy (FR-002 AC-5).
11. Admin tidak dapat memberi privilege di luar kewenangannya sendiri jika delegated administration aktif (FR-002 AC-6).

**FR-003 — Authentication and session security** (`docs/prd` §4.1; ARD §10.1)
12. Password disimpan dengan password hashing sesuai standar — ARD §10.1: Argon2id (FR-003 AC-1).
13. Session memiliki expiry dan revocation (FR-003 AC-2) — nilai expiry TIDAK DITEMUKAN di dokumen; lihat §8 open question.
14. MFA diwajibkan atau dapat diwajibkan untuk role sensitif (FR-003 AC-3; INV-28) — OD-22 OPEN → seam + `TODO-DECISION(OD-22)`.
15. Login gagal dibatasi dengan rate limit (FR-003 AC-4) — nilai ambang TIDAK DITEMUKAN di dokumen; lihat §8.
16. Peristiwa login penting masuk audit/security log (FR-003 AC-5; FR-100 AC-1).
17. Tidak ada credential default bersama pada appliance (FR-003 AC-6).

**FR-004 — Master data** (`docs/prd` §4.1)
18. Master data memiliki kode unik dalam scope yang ditentukan (FR-004 AC-1; INV-07) — scope uniqueness TIDAK DITEMUKAN eksplisit; lihat §8.
19. Data yang sudah dipakai transaksi tidak dihapus; dapat dinonaktifkan (FR-004 AC-2).
20. Perubahan field penting tercatat (FR-004 AC-3; FR-100 AC-1/2).
21. Import CSV memiliki preview, validasi, error per baris, dan idempotency (FR-004 AC-4; INV-06; INV-29 untuk validasi file).
22. Duplicate candidate ditandai sebelum commit (FR-004 AC-5).
23. Unit conversion hanya dapat memakai definisi yang valid (FR-004 AC-6; INV-02).

**FR-100 — Audit trail** (`docs/prd` §4.11; US-070, US-071)
24. Catat create/update/submit/approve/reject/post/reverse/export/config change/login/security events (FR-100 AC-1; ARD §10.4).
25. Record memuat actor, action, entity, entity ID, timestamp, before/after summary, reason, request ID, dan source (FR-100 AC-2; INV-27).
26. User biasa tidak dapat menghapus audit; audit append-oriented (FR-100 AC-3; INV-27).
27. Audit dapat dicari oleh role berwenang (FR-100 AC-4; US-070/US-071: audit export dibatasi permission).
28. Sensitive fields dimasking pada tampilan audit (FR-100 AC-5; INV-27; US-071).

**Kriteria proses/fondasi (semua task R0):**
29. Permission/tenant-scope test untuk endpoint baru; suite **TS-01** lulus (AGENTS §6; docs/06 §2; INV-25/26).
30. Audit event ditulis untuk aksi sensitif (FR-100; INV-27; docs/05 §7/§9).
31. Migration Alembic bersih; tidak ada tabel di luar migration (AGENTS §6/§7; ARD §14).
32. Lint + type check + scan dependensi lulus; dependency pinned exact + cek lisensi (INV-32; ARD §12.3).
33. Business rule baru menyebut ID sumber (FR/US/INV/OD/ADR) (AGENTS §4).
34. OpenAPI snapshot diperbarui di `docs/api/`; error envelope & header sesuai docs/05 §2/§5.
35. `/ecc-review` berstatus APPROVE; `/ecc-laporan` selesai + lessons dicatat (AGENTS §6; docs/07).

## 7. Risiko & ketergantungan

- **Repo masih kosong dari kode.** Wave 0 scaffold (`T-…-phase0-scaffold`, `T-…-phase0-ci`, `T-…-phase0-compose`) belum dikerjakan (tidak ada `backend/`, `frontend/`, `infra/`). Task ini bergantung pada scaffold tersebut atau harus memasukkannya — perlu keputusan PO/plan (§8).
- **Cakupan sangat lebar (5 FR, ±14 screen registry).** Prinsip roadmap: satu stage task = satu siklus ECC penuh dengan Gate 1/Gate 2 sendiri, idealnya ≤±15 file berubah (`docs/08` §2 poin 2 & 7, §4.1). Brief ini kemungkinan harus dipecah menjadi beberapa task ECC/lane (Lane Suci serial: migration & kontrak backend; Lane Aman paralel: UI setelah kontrak) pada `/ecc-plan` (§8).
- **Tiga+ OD OPEN menyentuh langsung fondasi** (OD-04, OD-22, OD-20; plus OD-03, OD-02) — default aman tersedia (lihat §4), tetapi keputusan PO tetap diperlukan sebelum `/ecc-execute` untuk bagian terkait (INV-31; AGENTS §4).
- **CONFLICT penamaan/taksonomi role (perlu klarifikasi):** FR-002 AC-2 menyebut 8 role standar (`Owner, Finance, Sales, Purchasing, Warehouse, Operations, Auditor, Admin`) sementara PRD §2 Personas dan Sitemap §3 menyebut `Company Admin` dan `IT Admin` terpisah (Sitemap §3.1: "Company Admin dan IT Admin harus dipisahkan") serta `Approver` sebagai capability. Perlu diputuskan pemetaannya; jangan mengarang daftar role final atau menggabungkan Admin dengan IT Admin.
- **Nilai keamanan yang tidak ditemukan di dokumen:** durasi session/expiry, idle timeout, ambang rate limit login, kebijakan password/kompleksitas, masa berlaku undangan, mekanisme pengiriman undangan (email/SMTP belum ada di stack ARD §1.1). AGENTS §4 melarang mengarang angka/threshold → tanya PO (lihat §8). ARD §10.1 hanya menetapkan Argon2id, session/refresh rotation, HttpOnly/Secure/SameSite cookie, password reset token, revocation, login audit, dan OIDC seam — itu yang boleh diikuti.
- **Kontrak API belum final:** `docs/05` menandai pagination/filter/sort, error envelope, dan window idempotency (`24 jam`) sebagai `[PROPOSAL-ADR]` — perlu dikonfirmasi/di-ADR sebelum implementasi langsung bergantung padanya.
- **Data dictionary & OpenAPI belum ada isinya:** `docs/data-dictionary/README.md` dan `docs/api/README.md` masih placeholder; skema fisik R0 akan mengisi keduanya.
- **Registry mockup belum terisi:** `docs/ux/mockups/README.md` §2 hanya berisi baris contoh; folder mockup yang ada memakai nama snake_case (mis. `scr_shell_02_login_workspace_selection`) bukan Screen ID (`SCR-SHELL-02`). Stage UI belum boleh mengklaim "sesuai mockup" sampai registry berstatus `SIAP` (docs/08 §5.1; mockups README §3). Untuk screen tanpa entri → status `TANPA MOCKUP`, ikuti pola Sitemap §4.
- **Versi dependency harus diverifikasi** sebelum pinning (AGENTS §4; ARD preamble §20) termasuk pertanyaan Python 3.14 vs 3.13 (OD-24) dan larangan `latest` (INV-32).
- **Ketergantungan task lain / release gate:** TS-01 (R0 gate) wajib lulus; TS-13 restore & deploy repeatable adalah exit R0 tetapi milik task backup/deploy terpisah (docs/06 §2; docs/08 §7). Task R1 (purchasing/sales/inventory/finance) bergantung pada FR-001/002/004/100 dari task ini.
- **Risiko keamanan spesifik:** session cookie + CSRF (ARD §10.3), rate limit login (FR-003 AC-4), cross-tenant/cross-branch deny (INV-25, TS-01), audit tanpa jalur hapus (FR-100 AC-3), masking sensitive field (FR-100 AC-5), tidak ada credential default bersama (FR-003 AC-6).

## 8. Open questions

| Pertanyaan | Opsi | Rekomendasi | Dampak |
|---|---|---|---|
| Pemecahan cakupan task: satu siklus ECC besar untuk 5 FR, atau dipecah? | (a) satu task, `/ecc-plan` memecah step + lane Suci serial (backend) lalu lane Aman (UI); (b) pecah menjadi beberapa task ECC terpisah (mis. identity/session, workspace, master data, audit, UI shell) | (b) pecah minimal per lane; jalankan Lane Suci serial dulu (migration/skema/kontrak + backend core) sebelum UI paralel — sesuai `docs/08` §2 poin 2 & 7 (≤±15 file per task) | Menentukan jumlah folder artefak ECC, ukuran PR, dan urutan commit atomik |
| Apakah Wave 0 scaffold (`T-…-phase0-scaffold/ci/compose`) sudah tersedia atau termasuk task ini? | (a) prasyarat — selesaikan Wave 0 scaffold dulu, task ini mulai di atasnya; (b) masukkan scaffold ke task ini | (a) scaffold tersendiri lebih kecil blast-radius (`docs/08` §7 Wave 0); bila belum ada, brief ini menjadi BLOCKED sampai scaffold selesai | Menentukan file awal, CI, dependency pin, Compose |
| OD-04: konfirmasi default single company + struktur siap ekspansi? | (a) single company + struktur siap ekspansi (workspace_id/company_id + branch_id opsional, UI tanpa switcher aktif); (b) multi-company/branch aktif sejak R0 | (a) sesuai catatan roadmap SCR-WS-01/SCR-WHS-01 dan `docs/01` §4 R4 = multi-company; catat `TODO-DECISION(OD-04)` | Model data, seluruh repository scope-aware, UI switcher, test TS-01 |
| OD-22: bagaimana jalur login role sensitif/admin di R0 sebelum keputusan mekanisme MFA? | (a) fail-closed: blokir login role sensitif sampai MFA tersedia (R0 admin tidak bisa login); (b) seam kebijakan MFA (flag wajib MFA tersimpan) + login diizinkan sementara dengan audit eksplisit + `TODO-DECISION(OD-22)`; (c) implementasi TOTP sekarang | (b) — tidak mengarang mekanisme, tidak mengunci onboarding total; deviasi tercatat di laporan; PO memutuskan mekanisme MFA (TOTP/WebAuthn) sebelum pilot | Memengaruhi FR-003 AC-3, Flow A onboarding, audit security event |
| Nilai session & proteksi login: session expiry/TTL, refresh rotation, idle timeout, ambang rate limit login, kebijakan password — TIDAK DITEMUKAN angka di dokumen (FR-003 AC-2/AC-4) | (a) PO menetapkan angka tertulis sebelum `/ecc-execute`; (b) jadikan config dengan default yang disetujui PO; (c) tunda butir terkait | (a)/(b): minta PO menetapkan angka; simpan sebagai konfigurasi, bukan hardcode; jangan mengarang threshold (AGENTS §4) | Acceptance criteria FR-003 AC-2/AC-4 dan test |
| Mekanisme undangan user (FR-002 AC-1) — TIDAK DITEMUKAN detail; apakah butuh email/SMTP? (stack ARD §1.1 tidak mencantumkan SMTP) | (a) undangan via token/link yang ditampilkan admin (tanpa email); (b) butuh email/SMTP (menambah komponen stack) | (a) untuk R0; email undangan ditunda sampai kebutuhan nyata | API undangan, UI users (SCR-USR-01), audit |
| Scope uniqueness kode master (FR-004 AC-1 "scope yang ditentukan") — TIDAK DITEMUKAN eksplisit | (a) per company (komposit workspace_id+company_id+code); (b) per workspace; (c) per (workspace, entity-type) | (a) konsisten dengan ARD §6.3 composite unique constraints & siap multi-company | Unique constraint, error handling duplikat, duplicate candidate |
| FR-001 AC-5 + OD-20: apakah R0 cukup nonaktifkan workspace (tanpa hard-delete/export)? | (a) hanya nonaktifkan; proses retensi/export = `TODO-DECISION(OD-20)`; (b) rancang proses export sekarang | (a) | Model status workspace, audit, tidak ada endpoint hapus |
| Taksonomi role final: FR-002 AC-2 (Owner, Finance, Sales, Purchasing, Warehouse, Operations, Auditor, Admin) vs PRD §2/Sitemap §3 (Company Admin, IT Admin terpisah) | (a) pakai 8 role FR-002 AC-2 + petakan Company Admin = Admin, IT Admin sebagai role tambahan/scope terpisah; (b) minta PO menetapkan daftar final sebelum plan | (b) — jangan mengarang; sementara rancang permission set granular yang bisa dipetakan ke kedua daftar | Seed role, permission matrix, UI SCR-ROLE-01, test RBAC |
| Registry mockup R0 belum terisi (README §2 hanya contoh; folder snake_case) | (a) daftarkan snapshot mockup R0 (mulai `scr_shell_02_login_workspace_selection`) ke folder Screen ID + index `SIAP`; (b) tandai `TANPA MOCKUP` untuk screen tanpa snapshot dan ikuti pola Sitemap §4 | (a) untuk screen yang sudah punya snapshot; (b) untuk sisanya | Status kesiapan stage UI & klaim "sesuai mockup" |

## 9. Status kesiapan

`READY untuk /ecc-plan` — dengan syarat eksplisit:

- Brief PREP selesai: FR-001/002/003/004/100 beserta acceptance criteria, invarian terdampak, OD terdampak, struktur target, risiko, dan open questions telah dipetakan dan disitasi.
- **Tidak ada blocking finding untuk masuk `/ecc-plan`**, namun:
  1. OD yang OPEN (OD-04, OD-22, OD-20, OD-03, OD-02, OD-24) **wajib** diperlakukan sebagai seam + default aman + `TODO-DECISION(OD-xx)`; agent tidak memutuskan nilainya (INV-31; AGENTS §4).
  2. Sebelum `/ecc-execute` (Gate 1), PO perlu menjawab open questions yang memblokir bagian implementasi spesifik: pemecahan scope/lane, ketersediaan Wave 0 scaffold, konfirmasi default aman OD-04/OD-22, angka session/rate-limit (FR-003 AC-2/AC-4), mekanisme undangan user, scope uniqueness kode master, dan taksonomi role final (CONFLICT).
  3. Bila Wave 0 scaffold belum tersedia dan PO tidak memasukkannya ke task ini → status berubah menjadi `BLOCKED` (dependensi scaffold; fail-closed).
  4. Bila PO menolak default aman OD-04/OD-22 → bagian terkait ditandai `BLOCKED`/`TODO-DECISION` sampai keputusan tertulis tersedia.

Rujukan siklus berikutnya (`docs/07`): `/ecc-plan` (Gate 1: lane Suci serial vs lane Aman, kontrak interface, task atomik) → `/ecc-execute` → `/ecc-review` → `/ecc-laporan` (Gate 2).
