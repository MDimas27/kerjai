# 08 — Execution Roadmap: Breakdown Task ECC per Modul/Screen

> Tujuan: menerjemahkan Sitemap & User Flow v1.0 (§2.2, §14) + Requirements Index (docs/02) menjadi **daftar task ECC siap-eksekusi per modul/screen** untuk agent OpenCode. Setiap screen dipecah menjadi beberapa **stage task** (UI frontend → API backend → integrasi) agar hasil coding UI dan fitur backend masing-masing detail, ber-blast-radius kecil, dan mudah direview. Sumber permintaan: user menyatakan mockup UI sudah dibuat di **Google Stitch** dan pengembangan dimulai dari `/ecc-prep` **per modul/screen**, lalu dipecah lagi menjadi beberapa tahap task.
>
> Dokumen ini **tidak menggantikan** precedence dokumen lain (docs/00 §2). Ia hanya memetakan *urutan dan pemecahan pekerjaan*. Bila tabel di sini bertabrakan dengan PRD/ARD/Sitemap, layer lebih tinggi menang dan catat `CONFLICT` di artefak ECC.

## 1. Cara pakai (untuk manusia & agent)

1. Buka registry screen di §6, pilih screen sesuai wave aktif (§7).
2. Isi **screen task card** (§9) — minimal: Screen ID, mockup (path/URL Stitch atau `TANPA MOCKUP`), catatan khusus.
3. Jalankan `/ecc-prep` dengan menyebut Screen ID + stage. Agent menyusun brief dari task card + dokumen kanonis.
4. Lanjut `/ecc-plan` → setujui (Gate 1) → `/ecc-execute` → `/ecc-review` → `/ecc-laporan` (Gate 2). **Satu stage task = satu siklus ECC penuh** (docs/07 §1).
5. Setelah stage selesai, lanjut stage berikutnya pada screen yang sama, atau pindah ke screen lain yang dependensinya sudah terpenuhi.

```text
/ecc-prep T-YYYYMMDD-scr-po-02-ui    →  brief (screen card + sitasi + OD check)
/ecc-plan  …                          →  Gate 1: rincian langkah UI, file, test
/ecc-execute …                        →  kode UI + MSW + vitest, log per step
/ecc-review …                         →  review adversarial fail-closed
/ecc-laporan …                        →  Gate 2: laporan + lessons → siap commit
```

## 2. Prinsip breakdown

1. **Satu screen = satu keluarga task** yang dipecah per stage (§4). Jangan menggabungkan UI + API + integrasi dalam satu task — blast radius membesar, review menjadi dangkal.
2. **Satu stage task = satu siklus ECC penuh** dengan Gate 1 dan Gate 2 sendiri (docs/07; INV-35).
3. **Kontrak dulu, tampilan kemudian.** Sebelum stage UI menulis komponen data-driven, kontrak endpoint di-*draft* mengikuti `docs/05-api-conventions.md` (bisa ringkas di brief/plan stage UI). Mock data (MSW) wajib meniru bentuk payload kontrak, bukan bentuk bebas.
4. **UI tidak pernah menghitung bisnis.** Total, pajak, saldo, aging, margin hanya dari backend (INV-02, INV-19). Saat stage UI (backend belum ada), angka yang tampil adalah dummy MSW berlabel demo — jangan tulis logika perhitungan di komponen.
5. **Mockup Stitch = referensi visual**, bukan sumber kebijakan. Precedence: SSoT > PRD > ARD > Sitemap/User Flow > mockup > preferensi agent (§5).
6. **OD terbuka tidak diisi asumsi.** Registry §6 sudah memetakan OD per screen; saat menyentuh area OD `OPEN` → `TODO-DECISION(OD-xx)` + default aman (docs/04; INV-31).
7. **Ukuran task:** satu stage task idealnya ≤ ±15 file berubah dan bisa direview dalam satu sesi. Lebih besar → pecah lagi (§4.4).
8. **Urutan dalam screen mengikuti dependensi data:** master data dulu, lalu transaksi, lalu laporan/dashboard yang mengonsumsi transaksi (Blueprint "Data Once, Reuse Everywhere").
9. **Bahasa:** UI string Bahasa Indonesia + i18n-ready; kode/komentar English (AGENTS §8).
10. **Setiap business rule menyebut ID sumber** (FR/US/INV/OD/ADR) di kode, commit, dan artefak ECC (AGENTS §4).

## 3. Konvensi ID

| Objek | Format | Contoh |
|---|---|---|
| Screen ID | `SCR-<MODUL>-<nn>` | `SCR-PO-02` (Create Purchase Order) |
| Task ID stage | `T-YYYYMMDD-<screen-id-huruf-kecil>-<stage>` | `T-20270105-scr-po-02-ui` |
| Task non-screen (scaffold/flow) | `T-YYYYMMDD-<slug>` | `T-20270102-phase0-ci`, `T-20270120-flow-b-purchase-to-stock` |
| Folder artefak ECC | `docs/ecc/<task-id>/` | `docs/ecc/T-20270105-scr-po-02-ui/` |
| Folder mockup screen | `docs/ux/mockups/<SCREEN-ID>/` | `docs/ux/mockups/SCR-PO-02/stitch.png` |

Prefiks modul mengikuti domain sitemap §2.2: `SHELL` (shell/auth), `DASH`, `SALES`, `PURCH`, `INV`, `FIN`, `OPS`, `RPT`, `AI`, `DOC`, `ADMIN`, `PLAT` (platform: audit, health, backup, license).

## 4. Model stage standar per screen

### 4.1 Daftar stage

| Stage | Nama | Isi kerja | Output utama |
|---|---|---|---|
| **UI** | Frontend screen | Halaman/komponen sesuai mockup Stitch atau pola Sitemap §4; data via MSW sesuai kontrak 05; seluruh state (loading/empty/error per Sitemap §10.3); i18n ID; responsive; permission-aware rendering; vitest komponen | `frontend/app/(workspace)/…` + komponen + test |
| **API** | Backend feature | Alembic migration; models; schemas; repository; service use-case (7 langkah, ARD §5.3); router + permission dependency; audit event; idempotency (INV-06); state machine domain (INV-11); pytest unit + integration + tenancy + idempotency | `backend/app/modules/<modul>/…` + migration + tests |
| **INT** | Integrasi & e2e | Ganti MSW → API nyata; Playwright e2e happy path + 1-2 jalur exception kunci; verifikasi error envelope 05; salinan final Bahasa Indonesia; screenshot vs mockup | e2e hijau di CI; catatan sisa isu |

Stage opsional:

| Stage | Kapan dipakai | Isi |
|---|---|---|
| **API-POST** | Screen yang mem-posting ke ledger/jurnal (GR, invoice, adjustment, payment) | Pisahkan dari API CRUD: posting engine, rekonsiliasi saldo ke ledger (INV-03/04), idempotency posting, test state transition |
| **FLOW** | Setelah semua screen pada satu alur bisnis selesai INT | E2E lintas screen untuk Flow B/C/D (Sitemap §5): purchase-to-stock, sales-to-cash, AP invoice-to-payment |

### 4.2 Urutan eksekusi stage

- **Urutan default (UX-first — cocok untuk sebagian besar screen, termasuk yang sudah ada mockup Stitch):**
  `UI → API → INT`. Stage UI menuntaskan tampilan + interaksi dengan MSW; stage API membangun fitur sesungguhnya; stage INT menyatukan.
- **Urutan logic-first (untuk screen dengan aturan domain berat — posting, matching, allocation):**
  `API-core → UI → API-POST → INT`. Contoh: Goods Receipt, Supplier Invoice match, Payment Allocation.
- Alasan pemilihan urutan dicatat di brief; bila ragu, gunakan urutan default dan biarkan review yang menandai.

### 4.3 Detail isi kerja per stage (checklist wajib)

**Stage UI:**
- [ ] Halaman di route group yang benar (`frontend/app/(workspace)/<domain>/…`, AGENTS §9) dan terdaftar di sitemap §2.2.
- [ ] Komposisi Tailwind + shadcn/ui mengikuti ARD §4; komponen reusable diekstrak bila dipakai ≥2 screen.
- [ ] Mock service worker (MSW) dengan payload = draft kontrak API (05) — bukan bentuk arbitrer.
- [ ] Seluruh state: loading (skeleton), empty (panduan aksi pertama), error (pesan + retry) — Sitemap §10.3.
- [ ] Status transaksi mengikuti Sitemap §10.1 (chip warna konsisten per status).
- [ ] i18n: seluruh string lewat resource Bahasa Indonesia; tidak ada teks hardcode; jangan salin teks placeholder mockup (§5).
- [ ] Responsive: desktop-first; tabel gudang ramah tablet; approval/AI ramah mobile (Sitemap §11; ARD v1.1 F-09).
- [ ] Permission-aware rendering: menu/aksi disembunyikan atau disabled sesuai permission; komentar eksplisit bahwa UI hiding bukan kontrol keamanan (INV-26).
- [ ] Tidak ada logika bisnis di client; angka hanya render (INV-02/19).
- [ ] Vitest untuk komponen kunci + snapshot state; lint + tsc lulus.

**Stage API:**
- [ ] Alembic migration bersih (naik-turun atau forward-only policy diikuti); tidak ada tabel di luar migration (AGENTS §7).
- [ ] Uang `NUMERIC` + currency eksplisit; qty + UOM precision eksplisit (INV-02).
- [ ] Repository + service use-case 7 langkah (ARD §5.3); cross-module write hanya via public service interface (ARD §5.2).
- [ ] Idempotency key untuk semua command posting/retry-sensitive (INV-06; header 05 §2).
- [ ] Transisi status via command endpoint eksplisit, state machine domain (INV-11; 05 §3).
- [ ] Permission dependency per endpoint; scope dari session, tidak pernah dari body (INV-25/26).
- [ ] Audit event untuk aksi sensitif (FR-100; INV-27).
- [ ] Nomor dokumen via numbering service (INV-07) — bukan generator ad-hoc di router.
- [ ] Tests: unit service + integration router + **tenant isolation** (payload tenant lain ditolak) + idempotency (duplicate submit tidak menduplikasi) + permission (role tanpa hak ditolak 403).
- [ ] OpenAPI snapshot diperbarui di `docs/api/`; business rule berkomentar dengan ID sumber.

**Stage INT:**
- [ ] MSW dimatikan untuk screen tsb; wiring ke API nyata; error envelope 05 ditangani seragam.
- [ ] Playwright e2e: happy path end-to-end + minimal 2 jalur exception (mis. submit ganda, akses tanpa permission).
- [ ] Uji lintas role: data yang tidak berhak tidak tampil (bukan cuma tersembunyi).
- [ ] Screenshot state kunci dibandingkan dengan mockup; deviasi visual dicatat di laporan (bisa diterima bila alasan UX/permission).
- [ ] e2e masuk CI; tidak menonaktifkan test lain demi hijau (AGENTS §7).

### 4.4 Kapan task dipecah lebih kecil

- Stage API screen transaksi dengan posting → pecah `API` (CRUD + state machine) dan `API-POST` (posting ke ledger/jurnal).
- Detail screen dengan ≥6 tab (mis. Item Detail, Customer Detail) → pecah per grup tab: profil dulu, tab data transaksi menyusul setelah modul terkait ada.
- Screen laporan dengan ≥3 report → satu task kerangka catalog + satu task per report kompleks.
- Aturan praktis: satu task = satu niat review yang sama ("review UI list PO" ≠ "review posting engine").

## 5. Aturan mockup Google Stitch

1. **Registrasi.** Setiap screen yang sudah ada mockup Stitch didaftarkan di `docs/ux/mockups/README.md` (index: Screen ID ↔ URL Stitch ↔ file snapshot ↔ status). Snapshot (PNG, dan HTML bila Stitch menyediakan) disimpan di `docs/ux/mockups/<SCREEN-ID>/`. Snapshot wajib meskipun Stitch terhubung langsung ke OpenCode — reviewer fresh context dan Gate 2 memerlukan bukti yang tidak berubah-ubah.
2. **Precedence.** Mockup berada di bawah Sitemap & User Flow v1.0. Bila mockup bertentangan dengan pola halaman Sitemap §4, navigation rules §1.4, atau acceptance criteria Sitemap §12 → ikuti Sitemap, catat `CONFLICT` di artefak ECC, usulkan revisi mockup (bukan diam-diam mengubah Sitemap).
3. **Bahasa.** Mockup Stitch umumnya berisi teks placeholder/Inggris. Semua UI string wajib ditulis ulang dalam Bahasa Indonesia melalui resource i18n (AGENTS §8; PRD §7.5). Dilarang menyalin teks placeholder ke kode.
4. **Keamanan & permission.** Mockup tidak memuat aturan permission. Agent wajib menambahkan permission-aware rendering sesuai role (Sitemap §3) dan tidak menganggap tampilan mockup sebagai spesifikasi otorisasi (INV-26).
5. **Angka dummy.** Semua angka pada mockup adalah dummy. Nilai nyata hanya dari API; dilarang membuat logika perhitungan untuk "meniru" angka mockup (INV-02/19).
6. **Kode.** Hasil export HTML Stitch tidak di-copy mentah ke repo. Gunakan sebagai referensi komposisi visual, lalu bangun ulang dengan Tailwind + shadcn/ui sesuai ARD §4. Cek dependency baru bila ada (INV-32: pin exact + cek lisensi).
7. **Tanpa mockup.** Screen tanpa mockup dikerjakan mengikuti pola halaman Sitemap §4.1-§4.4 (Executive Dashboard, Transaction List, Transaction Detail, AI panel) dan ditandai `TANPA MOCKUP` di index.
8. **Responsive & state.** Mockup biasanya hanya menampilkan satu ukuran layar dan satu state. State lain (loading/empty/error) dan breakpoint tetap wajib (Sitemap §10.3, §11) — jangan menunggu mockup untuk itu.

## 6. Registry screen & task per modul

> Kolom **FR/US** = sitasi minimum; baca acceptance criteria penuh di `docs/prd/` saat `/ecc-prep`. Kolom **OD** = keputusan terbuka yang menyentuh screen (status cek ulang di docs/04). Kolom **Mockup** diisi dari index `docs/ux/mockups/README.md`.

### A. Shell & Auth

| Screen ID | Screen | FR/US | OD | Rilis | Catatan stage |
|---|---|---|---|---|---|
| SCR-SHELL-01 | Global shell & role-based navigation | FR-002; Sitemap §2.1, §1.3, §3 | OD-04 | R0 | UI dulu (shell + menu per role); API permission/workspace menyusul |
| SCR-SHELL-02 | Login & workspace selection | FR-001; FR-003 | OD-04; OD-22 | R0 | API-first: session security (FR-003) sebelum UI final |
| SCR-SHELL-03 | Global search & notification center | FR-082; Sitemap §2.1 | — | R1+ | Butuh index transaksi R1; notification feed FR-082 |

### B. Dashboard

| Screen ID | Screen | FR/US | OD | Rilis | Catatan stage |
|---|---|---|---|---|---|
| SCR-DASH-01 | Executive Overview | FR-050; US-001/002/003 | — | R0 skeleton → R1 metric | R0: widget shell + empty state; R1: data dari metric service |
| SCR-DASH-02 | Snapshot panels (Sales/Purchasing/Inventory/Finance) | FR-050 | — | R1 | Widget per domain; deep-link ke detail transaksi |
| SCR-DASH-03 | Operational Exceptions panel | US-003; Sitemap §10.2 | — | R1 | Konsumsi exception service (OPS) |
| SCR-DASH-04 | AI Business Insights panel | FR-064; US-041-043 | OD-16 | R2 | Read-only + evidence link; tanpa aksi posting |
| SCR-DASH-05 | Saved Dashboards | FR-076; US-054 | OD-19 | R3 | Schema-driven views (FR-076) |

### C. Master Data (R0)

| Screen ID | Screen | FR/US | OD | Rilis | Catatan stage |
|---|---|---|---|---|---|
| SCR-ITEM-01 | Item List | FR-004; FR-020 | — | R0 | List + filter + CSV import/export (FR-091) |
| SCR-ITEM-02 | Create / Edit Item | FR-020 | OD-02 | R0 | Form; field costing = seam default aman + `TODO-DECISION(OD-02)` |
| SCR-ITEM-03 | Item Detail (units, stock, ledger, history, reorder) | FR-020; FR-021; US-012 | OD-02 | R0 profil → R1 tab data | Pecah: profil dulu; tab stok/history setelah INV ada |
| SCR-CUST-01 | Customer List | FR-004; FR-030 | — | R0 | CRUD dasar |
| SCR-CUST-02 | Customer Detail (profil, history, open orders, AR, docs, audit) | FR-030 | — | R0 profil → R1 tab | Deep-link ke SO/AR |
| SCR-SUPP-01 | Supplier List | FR-004 | — | R0 | CRUD dasar |
| SCR-SUPP-02 | Supplier Detail (terms, history, open PO, AP) | FR-004 | — | R0 profil → R1 tab | Deep-link ke PO/AP |
| SCR-WHS-01 | Warehouse List & Detail | FR-020 | OD-04 | R0 | Struktur siap multi-branch, tampil single (OD-04) |
| SCR-MSET-01 | Master Data Settings & Numbering Templates | FR-004; INV-07 | OD-03 | R0 | Numbering per tipe dokumen via service, bukan hardcode |

### D. Purchasing (R1)

| Screen ID | Screen | FR/US | OD | Rilis | Catatan stage |
|---|---|---|---|---|---|
| SCR-PO-01 | PO List | FR-012; US-010 | — | R1 | Pola Transaction List §4.2 |
| SCR-PO-02 | Create PO | FR-012; US-010 | OD-06; OD-12 | R1 | Line items editor; approval routing default aman (OD-06); PO langsung diizinkan + seam PR (OD-12) |
| SCR-PO-03 | PO Detail | FR-012 | — | R1 | Status machine UI (INV-11); riwayat approval |
| SCR-GR-01 | Receipt Queue & Receive Against PO | FR-013; US-011 | OD-02 | R1 | Partial receive; **API-first** (stok & posting) |
| SCR-GR-02 | Goods Receipt Detail | FR-013 | — | R1 | Hasil posting; link ledger |
| SCR-PINV-01 | Supplier Invoice List & Capture | FR-014; US-032 | OD-03 | R1 | Capture manual + attachment (FR-090) |
| SCR-PINV-02 | Match PO – Receipt – Invoice | FR-014 | OD-03 | R1 | 3-way match; discrepancy flow; **API-first** |
| SCR-PINV-03 | Supplier Invoice Detail | FR-014 | — | R1 | Status AP |
| SCR-PR-01 | Purchase Requests (list/create/detail) | FR-010 | OD-12 | R1 P1 (opsional) | Kerjakan hanya setelah OD-12 diputuskan |
| SCR-SQ-01 | Supplier Quotations (inbox/compare/detail) | FR-011 | OD-13 | R1+ P1 | Compare grid; gated OD-13 |
| SCR-PRPT-01 | Purchasing Reports | FR-051 | — | R1 | Dari metric service, bukan query ad-hoc |

### E. Sales (R1)

| Screen ID | Screen | FR/US | OD | Rilis | Catatan stage |
|---|---|---|---|---|---|
| SCR-SO-01 | Sales Order List | FR-032; US-020 | — | R1 | Pola §4.2 |
| SCR-SO-02 | Create Sales Order | FR-032; US-020 | OD-02; OD-13 | R1 | Availability check dari server; negative stock default ditolak (INV-05) |
| SCR-SO-03 | Sales Order Detail | FR-032 | — | R1 | Status + fulfillment links |
| SCR-QUO-01 | Quotations (list/create/detail) | FR-031 | OD-13 | R1+ P1 | Convert quotation → SO; gated OD-13 |
| SCR-DLV-01 | Delivery Queue & Create Delivery | FR-033; US-021 | OD-17 | R1 | Stock issue; **API-first**; scan barcode bila OD-17 = MVP |
| SCR-DLV-02 | Delivery Detail | FR-033 | — | R1 | Picking/shipping status |
| SCR-SINV-01 | Sales Invoice List & Create | FR-034; US-022 | OD-03 | R1 | Dari SO/delivery; pajak sesuai OD-03 (default: tax master dasar) |
| SCR-SINV-02 | Sales Invoice Detail & AR view | FR-034 | — | R1 | Link aging AR |
| SCR-RCP-01 | Customer Receipts (list/record/allocation) | FR-035 | OD-15 | R1 | Allocation INV-09; record manual dulu (OD-15) |
| SCR-SRPT-01 | Sales Reports | FR-051 | — | R1 | |

### F. Inventory & Warehouse (R1)

| Screen ID | Screen | FR/US | OD | Rilis | Catatan stage |
|---|---|---|---|---|---|
| SCR-SOH-01 | Stock on Hand | FR-021 | OD-02 | R1 | Read-only dari ledger service (INV-04) |
| SCR-LEDG-01 | Stock Ledger / Movement | FR-021; US-012 | — | R1 | Append-only view; filter item/warehouse/periode |
| SCR-TRF-01 | Warehouse Transfers (list/create/detail) | FR-022 | — | R1+ | Two-step out/in konsisten ledger |
| SCR-CNT-01 | Stock Counts (sessions/record/variance) | FR-023; US-013 | OD-02 | R1+ | Variance review + approval (OD-06) |
| SCR-ADJ-01 | Stock Adjustments | FR-023 | OD-02 | R1+ | Reason code wajib; audit (INV-27) |
| SCR-ALRT-01 | Reorder & Stock Alerts | FR-024 | — | R1+ (AI rec → R2) | Threshold dasar dulu; rekomendasi AI menyusul |
| SCR-IRPT-01 | Inventory Reports | FR-051 | OD-02 | R1 | Stock valuation hanya bila OD-02 disahkan |

### G. Finance (R1)

| Screen ID | Screen | FR/US | OD | Rilis | Catatan stage |
|---|---|---|---|---|---|
| SCR-BANK-01 | Cash & Bank (accounts & transactions) | FR-040; US-030 | — | R1 | Receipt & payment entry |
| SCR-BANK-02 | Reconciliation | FR-040 | OD-15 | R1+ | Sesuai cakupan rilis (Sitemap §2.2) |
| SCR-AR-01 | AR Overview & Open Invoices | FR-041; US-031 | — | R1 | |
| SCR-AR-02 | AR Aging & Allocation / Dispute | FR-041 | — | R1 | Over-allocation ditolak (INV-09) |
| SCR-AP-01 | AP Overview & Supplier Invoices | FR-042; US-032 | — | R1 | |
| SCR-AP-02 | AP Aging, Payment Queue & Allocation | FR-042 | OD-15 | R1 | Payment record manual; execution bank = OD-15 |
| SCR-GL-01 | Chart of Accounts | FR-043 | OD-01 | gated | Kerjakan hanya setelah OD-01 diputuskan |
| SCR-GL-02 | Journal Entries & GL Detail | FR-043 | OD-01 | gated | Debit=kredit (INV-10) |
| SCR-GL-03 | Trial Balance | FR-043 | OD-01 | gated | |
| SCR-PER-01 | Financial Period (status/checklist/close) | FR-044 | — | R2+ | Closed period menolak posting (INV-08) |

### H. Operations (R1)

| Screen ID | Screen | FR/US | OD | Rilis | Catatan stage |
|---|---|---|---|---|---|
| SCR-INBOX-01 | Work Inbox (assigned/created/team/overdue/completed) | FR-081 | — | R1 | Konsumsi approval engine |
| SCR-APPR-01 | Approval Center (pending/delegated/history/policy ref) | FR-080; FR-075 | OD-06 | R1 | INV-12/13: matrix tanpa jalur buntu; self-approval diblokir bila SoD |
| SCR-TASK-01 | Tasks & Follow-ups | FR-081 | — | R1+ | |
| SCR-EXC-01 | Operational Exceptions center | US-003; Sitemap §10.2 | — | R1 | Feed untuk SCR-DASH-03 |

### I. Reports & Analytics (R1/R2/R3)

| Screen ID | Screen | FR/US | OD | Rilis | Catatan stage |
|---|---|---|---|---|---|
| SCR-RCAT-01 | Report Catalog & Standard Reports | FR-051 | — | R1 | Hanya approved metric catalog (INV-19) |
| SCR-RANL-01 | Domain Analytics (sales/purchasing/inv/fin/ops) | FR-051 | — | R1 | Drill-down ke detail transaksi |
| SCR-RSAVE-01 | Custom / Saved Views & Export History | FR-051; FR-076 | OD-19 | R3 | Schema-driven |
| SCR-RNL-01 | Natural Language Report Builder | FR-052 | — | R2 | NL → approved metrics; tanpa SQL bebas (INV-18/19) |

### J. AI Assistant (R2; shell R1)

| Screen ID | Screen | FR/US | OD | Rilis | Catatan stage |
|---|---|---|---|---|---|
| SCR-AI-01 | Ask KERJAI + Evidence / Source Viewer | FR-060; FR-061; US-040 | OD-16 | R2 (shell R1) | Label fact/inference/recommendation; abstain (INV-20); shell UI boleh R1 |
| SCR-AI-02 | Business Analysis & Management Briefing | FR-064; US-041/042/043 | OD-16 | R2 | Insight + anomaly review (Flow J) |
| SCR-AI-03 | Suggested Actions (draft only) + Conversation History | FR-061 | — | R2 | Draft masuk alur ERP normal (INV-24) |
| SCR-AI-04 | AI Usage & Model Status | US-060; US-061 | OD-07; OD-16; OD-21 | R2 | Permission-limited; metering |

### K. Documents (R0/R2)

| Screen ID | Screen | FR/US | OD | Rilis | Catatan stage |
|---|---|---|---|---|---|
| SCR-DOCLIB-01 | Document Library & Transaction Attachments | FR-090 | — | R0 storage → R1 attachment | Upload rules INV-29 (MIME/size/checksum, endpoint terautentikasi) |
| SCR-DOCIN-01 | Incoming Document Inbox | FR-062; FR-090 | — | R2 | Flow N (Sitemap §8.1) |
| SCR-EXTREV-01 | OCR / Extraction Review | FR-062 | — | R2 | INV-17/24: hasil = draft + citation; unresolved ≠ tebakan |
| SCR-KB-01 | Knowledge Base & SOP Policies | FR-063 | OD-21 | R2 | ACL filter sebelum retrieval (INV-21) |

### L. Administration & Settings

| Screen ID | Screen | FR/US | OD | Rilis | Catatan stage |
|---|---|---|---|---|---|
| SCR-WS-01 | Workspace & Company | FR-001 | OD-04 | R0 | Single company tampil; struktur siap ekspansi |
| SCR-WS-02 | Branches / Locations | FR-001 | OD-04 | R0/R1 | |
| SCR-USR-01 | Users | FR-002 | OD-22 | R0 | MFA sesuai keputusan OD-22 |
| SCR-ROLE-01 | Roles & Permissions | FR-002 | — | R0 | Basis permission untuk semua screen lain (INV-26) |
| SCR-APOL-01 | Approval Policies | FR-073; FR-080 | OD-06 | R1 (critical config) → R3 penuh | Default aman: SoD aktif |
| SCR-ADCFG-01 | Configuration Registry | FR-070 | — | R0 dasar → R3 penuh | INV-14 lifecycle |
| SCR-SOP-01 | SOP Upload & Parse | FR-071; US-050 | — | R3 | Flow K (Sitemap §7.1) |
| SCR-CFGD-01 | AI Configuration Drafts | FR-072; US-051 | — | R3 | INV-17: draft + citation |
| SCR-CFGV-01 | Validation Results & Policy Simulation | FR-073; FR-074; US-052 | — | R3 | Flow L |
| SCR-CFGA-01 | Approval & Activation / Version History / Rollback | FR-075; US-053 | — | R3 (approval R1) | INV-14/15; rollback = event baru |
| SCR-CF-01 | Custom Fields & Metadata | FR-077; US-055 | OD-19 | R3 | Batas tipe/jumlah = OD-19 |
| SCR-INTG-01 | Integrations & Data Mapping | FR-092 | — | R2+ | |
| SCR-AIRT-01 | AI & Hybrid Runtime (local model, cloud policy, routing/masking, usage) | US-060; US-061 | OD-07; OD-21 | R2 | Flow O (Sitemap §8.2); tanpa silent fallback (INV-23) |
| SCR-AUD-01 | Audit & Security Logs | FR-100 | — | R0 | INV-27; read-only untuk user biasa |
| SCR-HEALTH-01 | System Health | FR-101 | — | R0 | |
| SCR-BACKUP-01 | Backup & Restore | FR-102; US-072 | OD-08; OD-20 | R0 | Restore drill (ARD §12.4) |
| SCR-LIC-01 | License & Subscription | FR-103 | OD-09 | R1/R2 | Offline stub sebelum pilot (ARD v1.1 F-07) |
| SCR-DEPLOY-01 | Deployment / Smart Office Box | US-063 | OD-11 | R0 (Compose) / appliance | IT Admin only; tanpa klaim kapasitas (INV-33) |

## 7. Urutan eksekusi (wave)

> Wave menyelaraskan urutan screen dengan release plan (docs/01 §4) dan rekomendasi wireframe Sitemap §14. **Selesai wave = semua stage task screen pada wave APPROVE + Gate 2 lulus + release gate PRD §10.3 (docs/03 §F) terpenuhi.**

### Wave 0 — Phase 0 scaffold (tanpa UI)

| Task | Isi | Ref |
|---|---|---|
| T-…-phase0-scaffold | Struktur repo monorepo frontend/ + backend/ sesuai AGENTS §9; lint, tsc, ruff, pytest, vitest menyala | ARD §5 |
| T-…-phase0-ci | CI: lint + type + test + scan dependensi (pin exact, cek lisensi) | INV-32; ARD §12.3 |
| T-…-phase0-compose | Docker Compose dev: db + backend + frontend; hanya reverse proxy terekspos | ARD §12 |
| T-…-phase0-identity | Identity & session API dasar: workspace, user, role, login (FR-001/002/003) | INV-25/26/28 |
| T-…-phase0-platform | Audit + health + backup skeleton (FR-100/101/102) + config registry dasar (FR-070) + document storage (FR-090) | INV-27 |

### Wave 1 — R0 shell & foundation

Urutan: SCR-SHELL-02 → SCR-SHELL-01 → SCR-WS-01/02 → SCR-USR-01 → SCR-ROLE-01 → master data (SCR-ITEM-01/02/03 profil, SCR-CUST-01/02 profil, SCR-SUPP-01/02 profil, SCR-WHS-01, SCR-MSET-01) → SCR-DOCLIB-01 → SCR-AUD-01 → SCR-HEALTH-01 → SCR-BACKUP-01 → SCR-DASH-01 (skeleton). Exit: isolation test, restore test, deployment repeatable (docs/01 §4).

### Wave 2 — R1 Distribution Core

Urutan mengikuti dependensi flow (bukan alfabet):

1. **Purchasing → stock:** SCR-PO-01/02/03 → SCR-GR-01/02 (API-first; stock ledger & posting engine di sini). *FLOW-B e2e purchase-to-stock.*
2. **Sales → cash:** SCR-SO-01/02/03 → SCR-DLV-01/02 → SCR-SINV-01/02 → SCR-RCP-01. *FLOW-C e2e sales-to-cash.*
3. **AP:** SCR-PINV-01/02/03 → SCR-AP-01/02 → SCR-BANK-01. *FLOW-D e2e AP invoice-to-payment.*
4. **Stock visibility:** SCR-SOH-01, SCR-LEDG-01 (boleh lebih awal bila dibutuhkan testing GR/DLV).
5. **Inventory lanjutan:** SCR-TRF-01, SCR-CNT-01, SCR-ADJ-01, SCR-ALRT-01, SCR-IRPT-01.
6. **Operations:** SCR-INBOX-01, SCR-APPR-01, SCR-EXC-01, SCR-TASK-01.
7. **Reporting & dashboard:** SCR-RCAT-01, SCR-RANL-01, SCR-PRPT-01, SCR-SRPT-01, SCR-DASH-02, SCR-DASH-03; SCR-AI-01 (shell saja).
8. **Admin operasional:** SCR-APOL-01 (approval default), SCR-SHELL-03, SCR-LIC-01.
9. **P1 opsional (menunggu keputusan):** SCR-PR-01 (OD-12), SCR-SQ-01 + SCR-QUO-01 (OD-13).

Exit R1: rekonsiliasi purchase-to-stock & sales-to-cash end-to-end (docs/01 §4).

### Wave 3 — R2 AI Intelligence

Urutan: SCR-AIRT-01 → SCR-AI-01 → SCR-AI-02 → SCR-AI-03 → SCR-AI-04 → SCR-RNL-01 → SCR-DOCIN-01 → SCR-EXTREV-01 → SCR-KB-01 → SCR-DASH-04 → SCR-INTG-01 → SCR-PER-01 (R2+). Exit: evidence lulus golden dataset + permission-leak test (docs/06). GL screens (SCR-GL-01/02/03) hanya bila OD-01 sudah DECIDED.

### Wave 4 — R3 Adaptive Governance

Urutan: SCR-ADCFG-01 (penuh) → SCR-SOP-01 → SCR-CFGD-01 → SCR-CFGV-01 → SCR-CFGA-01 → SCR-CF-01 → SCR-RSAVE-01 → SCR-DASH-05 → SCR-APOL-01 (penuh). Exit: tidak ada config lolos tanpa validasi/approval (docs/01 §4).

**Catatan R4 (Expansion):** advanced accounting, multi-company, HR/payroll, SSO/HA/DR tidak dipetakan sebagai screen MVP (Sitemap §2.3). Jangan membuat screen R4; siapkan struktur data & navigasi agar siap diperluas.

## 8. Contoh terisi — SCR-PO-02 (Create Purchase Order)

**Task card (diisi user, §9):**

```text
Screen ID : SCR-PO-02
Nama      : Create Purchase Order
Modul     : Purchasing
FR/US     : FR-012 · US-010
Mockup    : docs/ux/mockups/SCR-PO-02/stitch.png (index: docs/ux/mockups/README.md)
OD        : OD-06 (approval default) · OD-12 (PO langsung vs PR wajib)
Catatan   : line items editor + total dari server; jangan hitung total di client
```

**Siklus ECC stage UI (`T-20270105-scr-po-02-ui`):**

- `/ecc-prep` — brief menyebut: FR-012 AC (buka PRD), US-010, INV-02 (uang NUMERIC), INV-06 (submit idempotent — disiapkan UI-nya), INV-11 (command submit), OD-06 status OPEN (default aman: approval routing aktif; `TODO-DECISION(OD-06)` di kode threshold), OD-12 status OPEN (default aman: PO langsung diizinkan, seam PR tersedia), mockup path + konflik visual (bila ada) dicatat.
- `/ecc-plan` — langkah: route `frontend/app/(workspace)/purchasing/orders/new/`; komponen `PurchaseOrderForm`, `LineItemsEditor`, `SupplierPicker`, `ItemPicker`; MSW handler `POST /api/v1/purchasing/purchase-orders` + `POST …/preview` (draft kontrak 05); state loading/empty/error; i18n keys; vitest.
- `/ecc-execute` — implement per step + test; deviasi dicatat.
- `/ecc-review` — checklist: tidak ada perhitungan total di client (INV-02/19), semua state ada, i18n penuh, permission-aware (tombol submit disabled tanpa permission), mock = kontrak.
- `/ecc-laporan` — Gate 2; lessons → `docs/ecc/lessons.md`.

**Stage API (`T-20270106-scr-po-02-api`):** migration `purchase_orders` + `purchase_order_lines`; model/schemas; repository; service 7 langkah (validasi supplier/item aktif, harga, jumlah, nomor dokumen via numbering service INV-07); router `POST /api/v1/purchasing/purchase-orders` (+ `preview`); permission `purchasing.po.create`; audit event; idempotency key; tests: unit + integration + tenant isolation + idempotency duplicate-submit + permission 403; OpenAPI snapshot.

**Stage INT (`T-20270108-scr-po-02-int`):** lepas MSW; Playwright: buat PO → submit → status berubah → duplicate submit tidak menduplikasi; role tanpa permission ditolak; screenshot vs mockup.

## 9. Screen task card (format)

Salin blok ini satu per screen (boleh di bagian bawah file ini atau di issue/PM tool — yang penting isi sama):

```text
Screen ID : SCR-XXX-NN
Nama      : <sesuai Sitemap §2.2>
Modul     : <domain>
FR/US     : <dari registry §6>
OD        : <dari registry §6; tulis TANPA OD bila kosong>
Mockup    : docs/ux/mockups/<SCR-ID>/stitch.png · URL Stitch: <url> — atau TANPA MOCKUP
Urutan    : default (UI→API→INT) atau API-first (<alasan>)
Catatan   : <permintaan khusus, deviasi desain yang disengaja, dsb.>
```

## 10. Pengecualian & eskalasi

- **OD memblokir seluruh screen** (mis. SCR-PR-01 vs OD-12): jangan mulai; tandai BLOCKED di brief; eskalasi ke product owner.
- **Mockup vs Sitemap konflik:** ikuti Sitemap; catat CONFLICT; mockup direvisi terpisah (§5.2).
- **Screen tak terdaftar di registry:** screen baru wajib didaftarkan dulu ke dokumen ini (tambah baris + change log) sebelum `/ecc-prep` — agar traceability tetap utuh.
- **Perubahan urutan wave:** hanya via update dokumen ini (change log), bukan keputusan diam-diam agent.
- Pertanyaan yang tidak terjawab dokumen → `OPEN QUESTIONS` di brief (template docs/ecc-templates/00-brief.md §8).

## 11. Change log

| Versi | Tanggal | Perubahan |
|---|---|---|
| 1.0 | 27 Desember 2026 | Versi awal: model stage UI/API/INT, aturan mockup Stitch, registry screen 12 modul, wave 0-4, contoh SCR-PO-02, screen task card. |
