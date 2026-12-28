# 01 — Context Brief (Ringkasan Konteks Proyek)

> Tujuan: memberi agent konteks inti dalam ±2 menit baca tanpa memuat tiga dokumen besar. Sumber: Blueprint v2.2, PRD v2.0, Sitemap v1.0, ARD v1.1. Bila butuh detail, buka dokumen sumber — jangan menebak.

## 1. Apa itu KERJAI

KERJAI adalah **AI-Adaptive Smart ERP & Hybrid Smart Office**: platform ERP terintegrasi untuk menjalankan transaksi distribusi/perdagangan (pembelian → stok → penjualan → piutang/utang → kas), dilengkapi lapisan AI yang membantu memahami data dan kebijakan, serta governance engine yang menerjemahkan SOP perusahaan menjadi konfigurasi tervalidasi tanpa mengubah kode inti.

Tiga fondasi:
1. **ERP Core** — sumber kebenaran transaksi; deterministic engine.
2. **AI Intelligence Engine** — grounded Q&A, ekstraksi dokumen, insight; wajib evidence; abstain bila bukti kurang.
3. **Adaptive Governance Engine** — SOP → draft config → validate → simulate → approve → activate → version/rollback.

Tagline: **Smart ERP. Hybrid AI. Your Own Smart Office.** Prinsip: *One Core. One Standard. Multiple Businesses.*

## 2. Batas MVP (Distribution & Trading Core)

MVP harus membuktikan siklus nyata end-to-end:
1. Master data (item, customer, supplier, warehouse, unit, tax dasar).
2. Purchase order → goods receipt → stock ledger bertambah.
3. Sales order → delivery (stock issue) → sales invoice → AR.
4. Supplier invoice → match PO/receipt → AP.
5. Kas/bank dasar (receipt & payment) → AR/AP aging.
6. Dashboard + laporan dari service resmi (bukan hitungan LLM).
7. AI Assistant read-only dengan evidence + sumber.
8. Konfigurasi role, approval threshold, dashboard/report views.
9. Approval, audit trail, dokumen tersimpan.
10. Instalasi server klien repeatable + restore dari backup teruji.

**Non-goals MVP:** payroll/HRIS penuh, manufacturing/MRP, consolidation enterprise, tax filing otomatis, AI posting jurnal mandiri, generative UI bebas, schema migration otomatis per tenant, WhatsApp transaction bot, bot/pivot HA tanpa infrastruktur, klaim offline total.

## 3. Persona & role (ringkas)

| Persona | Fokus | Batas penting |
|---|---|---|
| Owner/Director | Dashboard, approval, AI insight | Melihat ringkasan sesuai scope company |
| Finance Manager | AR/AP, kas/bank, jurnal | Posting sesuai otorisasi; tidak otomatis dapat hak |
| Sales Admin | Customer, SO, delivery, invoice | Tanpa margin sensitif kecuali diizinkan |
| Purchasing Staff | Supplier, PR, PO | Approval terpisah (segregation of duties) |
| Warehouse Staff | GR, delivery, transfer, count | Tanpa akses harga/jurnal |
| Operations Manager | Work inbox, approval, exception | Scope lintas divisi sesuai branch |
| Company Admin | User, role, master settings | Tidak otomatis dapat hak posting |
| Auditor | Read-only audit | Tanpa create/update/approve/post |
| IT Admin | Deployment, health, backup | Akses infra ≠ akses isi transaksi |
| AI Assistant | Membantu berdasarkan izin | Tanpa identitas sendiri; mewarisi izin caller |

## 4. Release plan (PRD §11 + ARD Phase)

| Release | Isi utama | Exit kunci |
|---|---|---|
| R0 Foundation | Workspace/auth/RBAC, master data, audit, doc storage, config registry, deployment, backup, health | Isolation test, restore test, deployment repeatable |
| R1 Distribution Core | PO+GR, ledger, SO+delivery, invoice+AR+AP, kas/bank, approval, dashboard, reports | Purchase-to-stock & sales-to-cash rekonsiliasi end-to-end |
| R2 AI Intelligence | Grounded Q&A, report assistant, ekstraksi dokumen, RAG+ACL, insight, routing lokal/cloud + metering | Evidence lulus golden dataset; permission-leak test lulus |
| R3 Adaptive Governance | SOP ingestion, config draft, validation+simulation, approval/version/rollback, schema-driven UI | Tidak ada config yang lolos tanpa validasi/approval |
| R4 Expansion | Multi-company, advanced accounting, SSO, HA/DR, vertikal lanjutan | Sesuai demand |

Catatan: "MVP komersial" mencakup R1+R2 (Blueprint memasukkan AI Assistant read-only sebagai bagian MVP; FR-060/061 berprioritas P0 tetapi penjadwalan implementasi R2 — lihat Requirements Index).

## 5. 10 Operating Standard (Blueprint §6) — harus tercermin di desain

1. One Source of Truth. 2. Data Once, Reuse Everywhere. 3. One Approval Engine. 4. Everything Auditable. 5. Least Privilege. 6. AI First, Human Controlled. 7. No Silent Mutation. 8. Versioned Policy. 9. Reconciliation over Guessing. 10. Graceful Degradation (offline: fungsi lokal berjalan, fitur cloud-dependent beri status jelas).

## 6. Stack singkat (ARD v1.1)

Next.js 16 (TypeScript, App Router, Tailwind + shadcn/ui) · FastAPI + Python 3.14 · PostgreSQL 18 (+pgvector) · Alembic · PostgreSQL-backed jobs dulu, lalu RQ+Valkey (BSD) · Caddy · Docker Compose · Ollama (opsional, lokal) · Pytest/Vitest/Playwright. Modular monolith; hanya reverse proxy yang terekspos publik.

## 7. Tiga aturan yang paling sering dilanggar agent (waspadai)

1. Menghitung uang/stok di frontend atau di LLM → **dilarang**; hanya backend deterministic service.
2. Menganggap UI-hidden sebagai keamanan → **dilarang**; server memvalidasi tiap request.
3. Mengisi keputusan yang masih OPEN (costing, pajak, GL, multi-company…) dengan asumsi → **dilarang**; lihat `docs/04-open-decisions-register.md`.
