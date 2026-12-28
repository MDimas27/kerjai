# Task Brief — T-20261228-analisis-dokumen-dan-validasi-konteks

| Field | Nilai |
|---|---|
| Task ID | T-20261228-analisis-dokumen-dan-validasi-konteks |
| Tanggal | 28 Desember 2026 |
| Sumber request | User (PLANNER / PREP stage) — riset dan konteks seluruh dokumen proyek |
| Stage | PREP |
| Status | READY untuk /ecc-plan (tidak ada fitur spesifik yang memblokir; siap untuk task berikutnya) |

## 1. Ringkasan tugas

Tugas ini adalah fase PREP (riset dan konteks) pada workflow ECC KERJAI. Tidak ada fitur spesifik yang diminta implementasikan. Tujuan: membaca dan memvalidasi pemahaman terhadap seluruh dokumen kanonis proyek (Blueprint SSoT, PRD, ARD, Sitemap UX, guides 01–08, ecc-templates), mengidentifikasi FR/US terkait, invarian terdampak, open decisions, serta struktur target repo, sebelum melanjutkan ke `/ecc-plan` untuk tugas implementasi konkret. Dilarang menulis/mengubah kode, migration, atau test pada stage ini.

## 2. Requirement & sitasi

| Ref | Sumber | Relevansi |
|---|---|---|
| FR-001 s.d. FR-103 | docs/prd/KERJAI_PRD_User_Stories_v2.0.md §4–§11 | Seluruh functional requirement MVP (R0–R3), termasuk workspace, master data, purchasing, inventory, sales, finance, AI, governance, workflow, documents, audit, health, backup, license |
| US-001 s.d. US-072 | docs/prd/KERJAI_PRD_User_Stories_v2.0.md §5 | 30 user stories dalam 8 epic (E01–E08) dengan acceptance criteria |
| FR-050 AC-7 | docs/prd §4.6 | Tidak ada angka yang dihasilkan hanya dari teks LLM |
| FR-061 AC-1/6/7 | docs/prd §4.7 | Jawaban angka dari approved metrics/data services; golden dataset regression |
| INV-01 s.d. INV-35 | docs/03-invariants-guardrails.md | Seluruh invarian transaksi, approval, AI guardrails, security/tenancy, process guardrails untuk coding agent |
| OD-01 s.d. OD-24 | docs/04-open-decisions-register.md | Open decisions yang memblokir atau perlu diputuskan PO sebelum implementasi fitur terkait |
| ADR-001 s.d. ADR-013 | docs/ard/KERJAI_ARD_Tech_Stack_v1.1.md §16 | Keputusan arsitektur (modular monolith, Next.js 16, FastAPI, PostgreSQL 18, pgvector, Ollama, job queue license pending ADR-013) |
| PRD §6 / Sitemap §1–§11 | docs/prd, docs/ux/KERJAI_Sitemap_User_Flow_v1.0.md | UX & navigation requirements, role-based navigation, user flow end-to-end, adaptive configuration flow |

## 3. Scope

- **In scope:** Analisis dan validasi pemahaman terhadap semua dokumen kanonis (layer 1–5 per docs/00-document-map.md), identifikasi FR/US/INV/OD/ADR terkait, pemetaan struktur target repo, pengisian brief 00-brief.md, dan penentuan status kesiapan untuk `/ecc-plan`.
- **Out of scope:** Menulis/mengubah kode, migration, test, atau fitur implementasi apa pun; membuat keputusan bisnis untuk OD yang masih OPEN; menentukan fitur spesifik yang akan diimplementasikan berikutnya (butuh keputusan user/PO).
- **Release target:** Semua rilis (R0 Foundation, R1 Distribution Core, R2 AI Intelligence, R3 Adaptive Governance) direview dalam konteks analisis; belum ada rilis target spesifik karena belum ada fitus task konkret.

## 4. Open decisions terdampak

Tugas ini adalah analisis umum, tidak menyentuh fitur spesifik, sehingga tidak ada satu OD yang memblokir implementasi bagian manapun saat ini. Namun, semua OD berikut **harus diperhatikan** saat task konkret ditetapkan:

| OD | Status | Dampak jika OPEN | Default aman sementara |
|---|---|---|---|
| OD-01 | OPEN | Kedalaman GL R1/R2; klaim "accounting lengkap" | Subledger-only; jangan klaim P&L/Balance Sheet formal |
| OD-02 | OPEN | Stock valuation, margin, COGS | Negative stock blocked; costing belum diklaim final |
| OD-03 | OPEN | Perhitungan pajak di invoice | Tidak ada tax engine otomatis; konfigurasi manual |
| OD-04 | OPEN | Model data & UI switcher | Single company + struktur siap ekspansi |
| OD-05 | OPEN | Onboarding pilot | Tidak ada opening balance wizard otomatis |
| OD-06 | OPEN | FR-080/075 default config | SoD aktif; self-approval dilarang |
| OD-07 | BLOCKED-by-benchmark | R2 local AI claims | Tidak ada klaim performa lokal tanpa benchmark |
| OD-08 | OPEN | R0 sign-off paket | Backup harian; RPO/RTO belum dikunci |
| OD-09 | OPEN | FR-103; komersialisasi | Lisensi tanpa entitlement detail |
| OD-10 | OPEN | Pilot R1 | Belum ditentukan vertikal/dataset |
| OD-11 | BLOCKED-by-benchmark | Klaim kapasitas Smart Office Box | Tidak ada klaim hardware tanpa benchmark |
| OD-12 | OPEN | Flow & form R1 | PO boleh langsung (PR opsional) — butuh konfirmasi PO |
| OD-13 | OPEN | Scope R1 | Hanya SO/PO dasar; quotation nanti |
| OD-14 | OPEN | Ledger event return | Tidak ada return pada R1 |
| OD-15 | OPEN | AP payment queue | Pencatatan pembayaran manual |
| OD-16 | OPEN | UX AI R2; metering | Semua role boleh AI (belum ada entitlement) |
| OD-17 | OPEN | Mobile warehouse flow | Tidak ada scan barcode/QR di MVP |
| OD-18 | OPEN | Klaim offline appliance | Tidak ada klaim offline total |
| OD-19 | OPEN | R3 schema-driven UI | Custom field terbatas (text/number/date/enum/boolean) |
| OD-20 | OPEN | R0 backup design; FR-090 delete | Retensi belum dikunci |
| OD-21 | OPEN | R2 routing; US-061 | Tidak ada silent fallback ke cloud |
| OD-22 | OPEN | R0 security baseline | MFA untuk role sensitif |
| OD-23 | OPEN | Worker Phase 1 | PostgreSQL-backed job table dulu; Valkey/Redis pending ADR-013 |
| OD-24 | OPEN | Phase 0 scaffold | Python 3.14 pinned; 3.13 fallback |

Bila OD OPEN diperlukan untuk fitur konkret → catat `TODO-DECISION(OD-xx)` di brief/plan dan **jangan memutuskan sendiri**.

## 5. File/struktur terdampak

Repo belum berisi kode backend/frontend (fase pra-implementasi, Phase 0 belum dimulai). Tidak ada file kode yang terdampak. Struktur target sesuai ARD §5.2 dan §14:

```text
backend/
├── app/
│   ├── main.py
│   ├── core/ (config, database, security, tenant_context, permissions, errors)
│   ├── modules/ (identity, workspace, master_data, sales, purchasing, inventory, finance, workflow, documents, reporting, ai, adaptive_config, audit, licensing)
│   ├── shared/ (money, numbering, pagination, events)
│   └── workers/
├── migrations/ (Alembic)
└── tests/ (unit, integration, security, contract)
frontend/
├── app/
│   ├── (auth)/
│   └── (workspace)/ (dashboard, sales, purchasing, inventory, finance, operations, reports, documents, ai, settings)
├── components/ (layout, data-table, forms, charts, ai, shared)
├── features/ (sales, purchasing, inventory, finance, approvals, reporting, adaptive-config)
├── lib/ (api-client, auth, permissions, validation)
└── tests/
docs/ (ssot, prd, ard, ux, adr, api, data-dictionary, runbooks, reviews, ecc-templates, ecc/, 00–08 guides)
.infra/ (compose, caddy, scripts, backup)
.opencode/ (commands, agents)
AGENTS.md
```

Setiap module backend memiliki: models, schemas, repository, service (use case), router, permissions, tests. Cross-module write hanya via public service interface (ARD §5.2).

## 6. Acceptance criteria (dari PRD, diringkas + ID)

Karena tidak ada fitur spesifik, berikut adalah kriteria umum yang harus terpenuhi untuk setiap tugas implementasi mendatang (dari PRD dan AGENTS.md §6):

1. Kode sesuai plan yang disetujui; deviasi tercatat di laporan.
2. Unit test + integration test lulus; transaksi baru punya test state transition + idempotency (PRD §10.1; AGENTS.md §6).
3. Permission/tenant-scope test ada untuk endpoint baru (INV-25/26; PRD §3.1).
4. Audit event ditulis untuk aksi sensitif (FR-100; INV-27).
5. Migration Alembic bersih (forward-only policy diikuti; ARD §6.4).
6. Lint + type check + scan dependensi lulus di CI (ARD §12.3).
7. Business rule baru menyebut ID sumber (FR/US/INV/OD/ADR).
8. Dokumen diperbarui bila keputusan/contract berubah (dengan change log; AGENTS.md §6).
9. `/ecc-review` berstatus APPROVE (tidak ada blocking finding).
10. `/ecc-laporan` selesai + lessons dicatat.

Release gate (PRD §10.3 / INV §F): tenant isolation test lulus, tidak ada critical permission bypass, stock ledger rekonsiliasi, financial posting seimbang, audit tidak dapat dihapus diam-diam, AI tidak bisa write ke production DB, config tidak bisa aktif meski validation error kritis, backup restore diuji, transaksi kritis idempotent.

## 7. Risiko & ketergantungan

- **Tidak ada kode Legacy:** Repo kosong dari sisi implementasi; risiko regresi minimal, tetapi risiko interpretasi requirement tinggi bila dokumen tidak difahami sepenuhnya.
- **Open decisions banyak (24 OD):** Banyak keputusan bisnis/teknis belum dikunci (OD-01 s.d. OD-24). Implementasi fitur konkret membutuhkan keputusan PO sebelum melangkah.
- **Dependensi rilis:** Beberapa FR bersifat P0 tetapi dijadwalkan R2 (mis. FR-060/061 AI Assistant). Interpretasi resmi: MVP komersial = R1+R2; UI shell AI boleh tampil sejak R1 (PRD §2 catatan sinkronisasi).
- **ARD status:** Reviewed baseline v1.1, belum disetujui final (menunggu approval PO). Versi dependency harus diverifikasi ulang sebelum release (ARD preamble, §20).
- **Ketergantungan ke task berikutnya:** Perlu penetapan fitur/modul spesifik dari user/PO sebelum `/ecc-plan` dapat dijalankan dengan runtutan.

## 8. Open questions

| Pertanyaan | Opsi | Rekomendasi | Dampak |
|---|---|---|---|
| Fitur/modul mana yang akan diimplementasikan sebagai task konkret berikutnya? | Master data (FR-004), Workspace (FR-001), Identity (FR-002/003), atau PO (FR-012) | Mulai dari R0 Foundation: workspace/auth/RBAC + master data (FR-001–004), lalu FR-100 audit | Menentukan urutan task card dan stage UI/API/INT per docs/08-execution-roadmap |
| Apakah PO boleh dibuat langsung tanpa Purchase Request (OD-12)? | PO langsung; atau PR → PO wajib | Default aman: PO boleh langsung (PR opsional P1) sampai PO keputusan | Mengarah pada flow Purchase Orders dan Goods Receipts R1 |
| Apakah multi-company aktif di MVP atau single company siap ekspansi (OD-04)? | Single company + struktur siap; atau multi aktif sejak R0 | Single company + struktur siap ekspansi (default aman) | Berpengaruh pada model data tenant/company/branch dan UI switcher |
| Job queue runtime: PostgreSQL-backed, Valkey 8.x, atau Redis 7.2.x (OD-23 / ADR-013)? | Valkey (BSD) vs Redis 7.2.x (BSD) vs PostgreSQL-only | PostgreSQL-backed dulu; Valkey/Redis setelah keputusan lisensi | Mempengaruhi backend workers Phase 1 dan deployment Compose |
| Python 3.14 atau fallback 3.13 (OD-24)? | 3.14 pinned; 3.13 fallback jika dependensi blokir | 3.14 pinned sesuai ARD v1.1 | Mempengaruhi Docker image dan backend scaffold |
| Apakah ada fitur spesifik yang ingin user prioritaskan selain R0 Foundation? | — | Tanyakan kepada user/PO sebelum /ecc-plan | Menentukan slug task berikutnya dan prioritas |

## 9. Status kesiapan

`READY untuk /ecc-plan`

Alasan: Stage PREP (riset dan konteks) telah selesai. Semua dokumen kanonis telah dibaca, FR/US teridentifikasi melalui Requirements Index, invarian (INV-01 s.d. INV-35) dan open decisions (OD-01 s.d. OD-24) telah dikatalog, struktur target repo telah dipetakan sesuai ARD, dan brief ini telah disimpan. Tidak ada blocking finding karena tugas ini tidak mengimplementasikan fitur spesifik. Siap untuk task implementasi konkret setelah user menentukan fitur/modul yang akan dikerjakan.