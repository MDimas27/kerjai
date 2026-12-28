# KERJAI — Sitemap & User Flow Specification
## Pemetaan Navigasi dan Alur Pengguna Awal

| Atribut | Nilai |
|---|---|
| Dokumen | Sitemap & User Flow |
| Versi | 1.0 |
| Tanggal | 26 Desember 2026 |
| Status | Draft UX/Product Baseline — untuk review sebelum wireframe |
| Parent | KERJAI Blueprint SSoT v2.2 |
| Acuan requirement | KERJAI PRD & User Stories v2.0 |
| Produk | KERJAI AI-Adaptive Smart ERP & Hybrid Smart Office |
| Fokus MVP | Distribution & Trading Core |
| Prinsip | ERP-first · Deterministic Core · AI Intelligence · Adaptive Governance |

> **Tujuan dokumen:** menerjemahkan requirement PRD menjadi struktur halaman, navigasi, hierarki menu, alur kerja lintas modul, serta titik interaksi AI. Dokumen ini menjadi acuan awal untuk UX wireframe, prototype, dan validasi user journey. Ini belum merupakan spesifikasi visual final atau kontrak API.

---

# 1. Prinsip UX dan Informasi Arsitektur

## 1.1 Prinsip utama

1. **ERP sebagai pusat aplikasi.** Pengguna masuk untuk menjalankan proses bisnis: melihat kondisi, membuat transaksi, memproses barang, menagih, membayar, dan merekonsiliasi.
2. **Dashboard bukan aplikasi itu sendiri.** Dashboard adalah ringkasan dan pintu masuk ke transaksi/detail yang menjadi sumber angka.
3. **Navigasi berbasis domain bisnis.** Menu mengikuti cara perusahaan bekerja, bukan struktur tabel/database.
4. **AI hadir secara kontekstual.** AI dapat dipanggil dari dashboard, transaksi, master data, laporan, dan dokumen. AI tidak menjadi jalur alternatif untuk melewati validasi ERP.
5. **Satu transaksi, satu sumber status.** Status pada dashboard, inbox, laporan, dan AI harus berasal dari sumber transaksi yang sama.
6. **Permission-aware.** Menu, halaman, record, tombol, hasil pencarian, dan konteks AI mengikuti workspace, company/branch membership, serta permission pengguna.
7. **Progressive disclosure.** Halaman ringkasan menampilkan informasi penting; detail kompleks dibuka saat diperlukan.
8. **Desktop-first untuk ERP kompleks, responsive untuk tugas lapangan.** Gudang, approval, notifikasi, dan AI Q&A tetap nyaman di tablet/mobile.

## 1.2 Model navigasi global

KERJAI menggunakan empat lapisan navigasi:

- **Global shell:** workspace/company switcher, pencarian global, notifikasi, bantuan, profil, dan AI Assistant.
- **Primary navigation:** domain ERP utama.
- **Module navigation:** daftar halaman dan subfitur dalam domain terpilih.
- **Contextual actions:** tindakan yang relevan dengan halaman/record, misalnya buat PO dari purchase request atau buka AI untuk menganalisis item.

## 1.3 Pola halaman standar

Setiap halaman modul sedapat mungkin mengikuti pola konsisten:

1. Breadcrumb dan judul halaman.
2. KPI/status ringkas bila relevan.
3. Search, filter, sort, saved view.
4. Primary action yang jelas (misalnya `Buat PO`).
5. Tabel/list dengan status, pemilik, tanggal, dan nilai.
6. Detail record dengan tab: Ringkasan, Baris/Items, Dokumen, Riwayat, Audit.
7. Panel aktivitas/approval bila relevan.
8. AI contextual action, misalnya `Jelaskan`, `Ringkas`, `Analisis`, atau `Buat draft`.
9. Empty state, loading state, error state, dan permission state yang eksplisit.

## 1.4 Aturan navigasi yang tidak boleh dilanggar

- Menu disembunyikan atau dibuat read-only sesuai entitlement dan permission; tetapi API tetap wajib memvalidasi izin.
- Deep link ke record harus memeriksa workspace, company, branch, dan permission sebelum data ditampilkan.
- AI tidak boleh menerima konteks record yang tidak boleh dibaca pengguna.
- Angka KPI harus dapat diklik menuju laporan/detail dengan filter yang konsisten.
- Tombol `Post`, `Approve`, `Pay`, `Receive`, `Issue`, `Close Period` harus memiliki konfirmasi dan konsekuensi yang jelas.
- Transaksi yang sudah posted tidak menawarkan edit/hapus langsung; tampilkan jalur reversal/adjustment.
- Demo data harus diberi label `Data Demo` secara konsisten dan tidak boleh bercampur dengan data produksi.

---

# 2. Sitemap Utama

## 2.1 Global application shell

```text
KERJAI
├── Workspace / Company Switcher
│   ├── Pilih Workspace
│   ├── Pilih Company
│   └── Pilih Branch / Location (jika diizinkan)
├── Global Search
│   ├── Search transaksi
│   ├── Search master data
│   ├── Search dokumen
│   └── Search laporan / bantuan
├── AI Assistant (global entry)
│   ├── Tanya data bisnis
│   ├── Analisis dan insight
│   ├── Ringkasan manajemen
│   ├── Riwayat percakapan
│   └── Sumber / Evidence
├── Notification Center
│   ├── Approval menunggu
│   ├── Task dan SLA
│   ├── Stok / AR / AP alerts
│   └── System alerts
├── Help & Support
└── User Profile
    ├── Profil
    ├── Preferensi
    ├── Keamanan / Session
    └── Logout
```

## 2.2 Primary sitemap — ERP workspace

```text
KERJAI Workspace
├── 1. Dashboard
│   ├── Executive Overview
│   ├── Sales Snapshot
│   ├── Purchasing Snapshot
│   ├── Inventory Snapshot
│   ├── Finance Snapshot
│   ├── Operational Exceptions
│   ├── AI Business Insights
│   └── Saved Dashboards
│
├── 2. Sales
│   ├── Overview
│   ├── Customers
│   │   ├── Customer List
│   │   ├── Customer Detail
│   │   │   ├── Profile & Contacts
│   │   │   ├── Sales History
│   │   │   ├── Open Orders
│   │   │   ├── Receivables / Aging
│   │   │   ├── Documents
│   │   │   └── Activity & Audit
│   ├── Quotations
│   │   ├── Quotation List
│   │   ├── Create / Edit Draft
│   │   └── Quotation Detail
│   ├── Sales Orders
│   │   ├── Order List
│   │   ├── Create Sales Order
│   │   └── Sales Order Detail
│   ├── Delivery
│   │   ├── Delivery Queue
│   │   ├── Create Delivery
│   │   └── Delivery Detail
│   ├── Sales Invoices
│   │   ├── Invoice List
│   │   ├── Create Invoice
│   │   └── Invoice Detail
│   ├── Customer Receipts
│   │   ├── Receipt List
│   │   ├── Record Receipt
│   │   └── Allocation Detail
│   └── Sales Reports
│       ├── Sales by Period / Item / Customer
│       ├── Order Fulfillment
│       └── Sales Return / Exception (jika capability aktif)
│
├── 3. Purchasing
│   ├── Overview
│   ├── Suppliers
│   │   ├── Supplier List
│   │   └── Supplier Detail
│   │       ├── Profile & Terms
│   │       ├── Purchase History
│   │       ├── Open PO
│   │       ├── Payables / Aging
│   │       ├── Documents
│   │       └── Activity & Audit
│   ├── Purchase Requests [P1]
│   │   ├── Request List
│   │   ├── Create Request
│   │   └── Request Detail
│   ├── Supplier Quotations [P1]
│   │   ├── Quotation Inbox
│   │   ├── Compare Quotations
│   │   └── Quotation Detail
│   ├── Purchase Orders
│   │   ├── PO List
│   │   ├── Create PO
│   │   └── PO Detail
│   ├── Goods Receipts
│   │   ├── Receipt Queue
│   │   ├── Receive Against PO
│   │   └── Goods Receipt Detail
│   ├── Supplier Invoices
│   │   ├── Invoice List
│   │   ├── Capture / Create Invoice
│   │   ├── Match PO – Receipt – Invoice
│   │   └── Supplier Invoice Detail
│   └── Purchasing Reports
│       ├── Purchase by Supplier / Item
│       ├── Open PO & Backorder
│       └── Purchase Price Variance (jika tersedia)
│
├── 4. Inventory & Warehouse
│   ├── Overview
│   ├── Items
│   │   ├── Item List
│   │   ├── Create / Edit Item
│   │   └── Item Detail
│   │       ├── Profile & Units
│   │       ├── Stock by Warehouse
│   │       ├── Stock Ledger
│   │       ├── Purchase / Sales History
│   │       ├── Reorder Settings
│   │       └── Documents & Audit
│   ├── Warehouses
│   │   ├── Warehouse List
│   │   └── Warehouse Detail
│   ├── Stock on Hand
│   ├── Stock Ledger / Movement
│   ├── Warehouse Transfers
│   │   ├── Transfer List
│   │   ├── Create Transfer
│   │   └── Transfer Detail
│   ├── Stock Counts
│   │   ├── Count Sessions
│   │   ├── Record Count
│   │   └── Variance Review
│   ├── Stock Adjustments
│   ├── Reorder & Stock Alerts
│   └── Inventory Reports
│       ├── Stock Valuation (hanya jika metode costing disahkan)
│       ├── Slow / Fast Moving
│       ├── Stock Aging
│       └── Stock Movement
│
├── 5. Finance
│   ├── Overview
│   ├── Cash & Bank
│   │   ├── Account List
│   │   ├── Cash / Bank Transactions
│   │   └── Reconciliation [sesuai release]
│   ├── Accounts Receivable (AR)
│   │   ├── AR Overview
│   │   ├── Open Invoices
│   │   ├── Aging
│   │   ├── Customer Receipts
│   │   └── Allocation / Dispute
│   ├── Accounts Payable (AP)
│   │   ├── AP Overview
│   │   ├── Supplier Invoices
│   │   ├── Aging
│   │   ├── Payment Queue
│   │   └── Payment Allocation
│   ├── General Ledger
│   │   ├── Chart of Accounts
│   │   ├── Journal Entries
│   │   ├── General Ledger Detail
│   │   └── Trial Balance
│   ├── Financial Period
│   │   ├── Period Status
│   │   ├── Closing Checklist
│   │   └── Close / Reopen Request
│   └── Finance Reports
│       ├── Profit & Loss (sesuai cakupan GL)
│       ├── Balance Sheet (sesuai cakupan GL)
│       ├── Cash Position
│       ├── AR Aging
│       └── AP Aging
│
├── 6. Operations
│   ├── Work Inbox
│   │   ├── Assigned to Me
│   │   ├── Created by Me
│   │   ├── Team Queue
│   │   ├── Overdue / SLA
│   │   └── Completed
│   ├── Approval Center
│   │   ├── Pending My Approval
│   │   ├── Delegated / Backup Approver
│   │   ├── Approval History
│   │   └── Policy Reference
│   ├── Tasks & Follow-ups
│   └── Operational Exceptions
│
├── 7. Reports & Analytics
│   ├── Report Catalog
│   ├── Sales Analytics
│   ├── Purchasing Analytics
│   ├── Inventory Analytics
│   ├── Finance Analytics
│   ├── Operational Analytics
│   ├── Custom / Saved Views
│   ├── Natural Language Report Builder
│   └── Export History
│
├── 8. AI Assistant
│   ├── Ask KERJAI
│   ├── Business Analysis
│   ├── Management Briefing
│   ├── Document & SOP Assistant
│   ├── Suggested Actions (draft only)
│   ├── Conversation History
│   ├── Evidence / Source Viewer
│   └── AI Usage & Model Status (permission-limited)
│
├── 9. Documents
│   ├── Document Library
│   ├── Transaction Attachments
│   ├── Incoming Document Inbox
│   ├── OCR / Extraction Review
│   ├── Knowledge Base
│   ├── SOP & Policies
│   └── Document Access & Retention
│
└── 10. Administration & Settings
    ├── Workspace & Company
    ├── Branches / Locations
    ├── Users
    ├── Roles & Permissions
    ├── Master Data Settings
    ├── Numbering & Document Templates
    ├── Approval Policies
    ├── Adaptive Configuration
    │   ├── Configuration Registry
    │   ├── SOP Upload & Parse
    │   ├── AI Configuration Drafts
    │   ├── Validation Results
    │   ├── Policy Simulation
    │   ├── Approval & Activation
    │   ├── Version History
    │   └── Rollback
    ├── Custom Fields & Metadata
    ├── Integrations & Data Mapping
    ├── AI & Hybrid Runtime
    │   ├── Local Model Status
    │   ├── Cloud AI Policy
    │   ├── Data Routing / Masking
    │   └── Usage & Cost
    ├── Audit & Security Logs
    ├── System Health
    ├── Backup & Restore
    ├── License & Subscription
    └── Deployment / Smart Office Box (IT Admin only)
```

## 2.3 Sitemap berdasarkan prioritas rilis

| Area | R0 Foundation | R1 Distribution Core | R2 AI Intelligence | R3 Adaptive Governance |
|---|---|---|---|---|
| Global shell, workspace, user, role | Must | — | — | — |
| Master data | Must | — | — | — |
| Dashboard | Basic system status | Executive & operational KPI | AI insight panel | Saved/adaptive views |
| Sales | — | Customer, quotation/order, delivery, invoice, receipt | AI sales analysis | Configurable views/fields |
| Purchasing | — | PO, goods receipt, supplier invoice/AP | Document extraction assist | SOP-derived purchasing policy |
| Inventory | — | Item, warehouse, ledger, transfer/count/adjustment | Stock recommendations | Configurable alert policy |
| Finance | Foundation | Cash/bank, AR/AP, GL foundation as approved | Natural language analysis | Policy configuration |
| Operations | Basic task/audit | Approval & work inbox | AI-generated work summaries | Policy lifecycle controls |
| AI Assistant | — | Contextual entry shell | Grounded Q&A, reports, RAG | Configuration drafting |
| Documents | Secure storage | Transaction attachments | OCR, extraction, RAG | SOP ingestion |
| Administration | Identity, security, health, backup | Operational settings | AI routing/usage | Registry, simulation, versioning |

**Catatan:** Rilis tidak berarti seluruh sub-menu harus langsung tampil. Menu yang belum aktif sebaiknya disembunyikan atau ditampilkan sebagai capability "Coming later" hanya jika ada alasan produk yang kuat. Jangan menampilkan menu kosong pada MVP. Release R4 (Expansion — advanced accounting, multi-company, HR/payroll, SSO/HA/DR) tidak dipetakan sebagai menu MVP; sitemap hanya menyiapkan struktur navigasi dan data yang siap diperluas tanpa restrukturisasi.

---

# 3. Role-Based Navigation

| Role | Menu utama yang terlihat | Akses khusus / batas |
|---|---|---|
| Owner / Director | Dashboard, Sales, Purchasing, Inventory, Finance (summary), Reports, AI, Approvals | Full business overview sesuai company scope; transaksi sensitif sesuai permission |
| Finance Manager | Dashboard finance, Finance, Sales (AR context), Purchasing (AP context), Reports, Documents, AI | Posting/journal/payment hanya jika permission diberikan |
| Sales Staff / Admin | Sales, Customers, Work Inbox, Documents, Reports terbatas, AI | Tidak dapat melihat biaya/margin sensitif kecuali diizinkan |
| Purchasing Staff | Purchasing, Suppliers, Inventory (availability), Work Inbox, Documents, AI | Membuat PO; approval terpisah sesuai segregation of duties |
| Warehouse Staff | Inventory, Goods Receipt, Delivery Queue, Transfers, Stock Count, Work Inbox | Tidak mengubah harga jual, jurnal, atau master finansial |
| Operations Manager | Dashboard operasional, Operations, Approval Center, Reports, AI | Monitoring lintas divisi sesuai branch/company scope |
| Company Admin | Workspace, Users, Roles, Settings, Master Data, Audit terbatas | Tidak otomatis mendapat hak posting transaksi |
| Auditor | Reports, Documents, Audit Trail, read-only transaction detail | Tidak create/update/approve/post |
| IT Admin | System Health, Backup, License, Deployment, Integration, AI Runtime | Akses infrastruktur tidak otomatis memberi akses isi transaksi bisnis |
| Approver | Dashboard ringkas, Approval Center, record terkait, AI contextual | Approve/reject sesuai policy; tidak boleh menyetujui permintaan sendiri jika segregation rule melarang |

## 3.1 Navigation rules

- Role dapat dikombinasikan dengan permission per company/branch.
- Approver adalah assignment/policy capability, bukan selalu role global tersendiri.
- Company Admin dan IT Admin harus dipisahkan: administrasi bisnis tidak sama dengan administrasi server.
- AI Assistant mewarisi otorisasi pengguna; tidak memiliki akses mandiri.
- Untuk role campuran, menu adalah gabungan capability yang diizinkan, bukan penggandaan halaman.

---

# 4. Pola Halaman Kunci

## 4.1 Executive Dashboard

**Tujuan:** menjawab "bagaimana kondisi bisnis saat ini dan apa yang perlu saya tindak lanjuti?"

```text
Dashboard
├── Header: company / branch / date range
├── KPI cards
│   ├── Sales / Revenue
│   ├── Cash & Bank
│   ├── AR Outstanding + Overdue
│   ├── AP Outstanding + Due
│   └── Stock / Inventory indicators
├── Trend panels
│   ├── Sales trend
│   ├── Purchase trend
│   └── Cash trend (jika datanya tersedia)
├── Operational status
│   ├── Open Sales Orders
│   ├── Open Purchase Orders
│   ├── Pending Receipts / Deliveries
│   └── Approval / SLA exceptions
├── Alerts
│   ├── Low stock
│   ├── Overdue AR
│   ├── Due AP
│   └── Unusual movement / anomalies
└── AI Business Insight
    ├── What changed?
    ├── Why might it have changed?
    ├── Evidence / source links
    └── Suggested next checks (no automatic posting)
```

Aturan:
- Setiap KPI memiliki definisi, periode, filter, timestamp pembaruan, dan drill-down.
- AI insight harus memisahkan fakta terhitung dari interpretasi/rekomendasi.
- Jika data tidak lengkap atau belum tersinkron, dashboard memberi indikator kualitas data.

## 4.2 Transaction List

Elemen minimum:
- tombol primary action;
- filter periode, status, company/branch, owner, partner;
- search nomor dokumen/nama;
- saved views;
- status yang jelas;
- nilai transaksi/currency;
- created/updated date;
- bulk action hanya untuk tindakan aman;
- export mengikuti permission dan audit.

## 4.3 Transaction Detail

Tab standar:
1. **Overview:** status, partner, tanggal, nilai, ringkasan baris.
2. **Lines / Items:** rincian item, qty, unit, harga, pajak/diskon jika berlaku.
3. **Related Documents:** PO, receipt, delivery, invoice, attachment.
4. **Workflow:** approval, task, SLA, komentar.
5. **Activity:** perubahan status dan aktivitas.
6. **Audit:** actor, timestamp, event, before/after sesuai permission.

Contextual actions:
- Edit Draft
- Submit
- Approve / Reject / Request Revision
- Convert / Create Related Transaction
- Post
- Print / Export
- Reverse / Adjustment (untuk transaksi posted sesuai policy)
- Ask AI about this record

## 4.4 AI Assistant panel

Panel AI harus menampilkan:
- konteks aktif (mis. Sales Order SO-…);
- identitas workspace/company/branch;
- pilihan tujuan: Tanya, Ringkas, Analisis, Buat Draft;
- jawaban dengan evidence/source;
- label `Fakta`, `Interpretasi`, atau `Rekomendasi`;
- waktu data terakhir diperbarui;
- peringatan bila pertanyaan berada di luar permission atau sumber data tidak cukup.

AI tidak boleh menampilkan SQL bebas, credential, system prompt, atau data lintas tenant.

---

# 5. User Flow End-to-End — Proses Bisnis Utama

## 5.1 Flow A — First-time setup / onboarding perusahaan

**Aktor:** Owner, Company Admin, IT Admin
**Tujuan:** workspace siap digunakan tanpa menggabungkan konfigurasi bisnis dan konfigurasi server.

```mermaid
flowchart TD
    A[Mulai onboarding] --> B[Pilih deployment: server klien / Smart Office Box]
    B --> C[Provision workspace]
    C --> D[Daftarkan company dan branch]
    D --> E[Atur timezone, currency, fiscal settings]
    E --> F[Undang user]
    F --> G[Assign role dan permission]
    G --> H[Import master data]
    H --> I[Preview dan validasi data]
    I --> J{Ada error kritis?}
    J -- Ya --> K[Perbaiki file / mapping]
    K --> I
    J -- Tidak --> L[Konfirmasi import]
    L --> M[Atur approval policy awal]
    M --> N[Uji permission dan transaksi contoh]
    N --> O[Workspace siap digunakan]
```

**Aturan & validasi:**
- Import master data harus menyediakan preview, validasi per baris, duplicate candidates, dan error report.
- User tidak otomatis memperoleh hak posting hanya karena menjadi admin workspace.
- IT Admin memvalidasi deployment, backup, health, license, dan konektivitas; Owner/Admin bisnis memvalidasi master dan policy.
- Initial balances/migration transaksi historis memerlukan proses terpisah dan rekonsiliasi; jangan dianggap selesai hanya karena CSV berhasil diimpor.

**Selesai jika:** user dapat login, melihat hanya data sesuai scope, master data valid, dan transaksi uji dapat dijalankan.

## 5.2 Flow B — Purchase-to-Stock (PO sampai barang masuk gudang)

**Aktor:** Purchasing Staff, Approver, Warehouse Staff, Finance
**Tujuan:** pembelian menjadi komitmen yang disetujui, barang diterima, dan stok bertambah melalui stock ledger.

```mermaid
flowchart TD
    A[Purchasing buka Purchase Orders] --> B[Buat PO]
    B --> C[Pilih supplier dan item]
    C --> D[Isi qty, harga, terms, gudang tujuan]
    D --> E[Validasi master, harga, dan limit]
    E --> F[Simpan Draft]
    F --> G[Submit PO]
    G --> H{Approval diperlukan?}
    H -- Ya --> I[Approval Center]
    I --> J{Keputusan approver}
    J -- Revisi --> B
    J -- Ditolak --> K[PO Rejected]
    J -- Disetujui --> L[PO Approved]
    H -- Tidak --> L
    L --> M[Warehouse buka Receipt Queue]
    M --> N[Pilih PO dan input qty aktual]
    N --> O[Validasi sisa qty / over-receipt]
    O --> P{Valid?}
    P -- Tidak --> Q[Perbaiki qty / minta approval]
    Q --> N
    P -- Ya --> R[Post Goods Receipt]
    R --> S[Stock ledger bertambah]
    S --> T[PO received quantity diperbarui]
    T --> U[Finance match supplier invoice]
```

**AI touchpoints (opsional, bukan jalur wajib):**
- Ekstrak quotation supplier menjadi draft perbandingan.
- Ringkas perbedaan harga, lead time, dan terms.
- Jelaskan PO yang terlambat atau belum diterima.
- Sarankan reorder berdasarkan aturan dan data historis; keputusan pembelian tetap oleh user.

**Kontrol wajib:**
- AI tidak membuat PO final atau posting receipt secara mandiri.
- Partial receipt didukung.
- Over-receipt mengikuti tolerance policy.
- Receipt posted tidak diedit; koreksi melalui return/adjustment.
- Duplicate submission/idempotency mencegah PO atau receipt ganda.

## 5.3 Flow C — Sales-to-Cash (order sampai penerimaan pembayaran)

**Aktor:** Sales Staff, Approver bila diperlukan, Warehouse, Finance
**Tujuan:** pesanan menjadi pengiriman, invoice, piutang, dan penerimaan kas/bank.

```mermaid
flowchart TD
    A[Sales buka Customers / Quotations] --> B[Pilih customer]
    B --> C[Buat quotation atau Sales Order]
    C --> D[Isi item, qty, harga, diskon, tanggal]
    D --> E[Validasi customer, credit/price policy, stock availability]
    E --> F[Simpan Draft]
    F --> G[Submit Sales Order]
    G --> H{Approval / credit hold?}
    H -- Ya --> I[Approval / Credit Review]
    I --> J{Disetujui?}
    J -- Tidak --> K[Rejected / On Hold]
    J -- Ya --> L[Order Confirmed]
    H -- Tidak --> L
    L --> M[Warehouse buat Delivery]
    M --> N[Pick dan konfirmasi qty aktual]
    N --> O[Post Delivery / Stock Issue]
    O --> P[Stock ledger berkurang]
    P --> Q[Finance buat Sales Invoice]
    Q --> R[Post Invoice]
    R --> S[AR terbentuk]
    S --> T[Catat Customer Receipt]
    T --> U[Alokasikan receipt ke invoice]
    U --> V[AR balance dan aging diperbarui]
```

**AI touchpoints:**
- Ringkas riwayat order/customer dan status AR yang boleh dilihat user.
- Tanyakan "invoice mana yang overdue?" lalu arahkan ke laporan AR aging.
- Analisis perubahan penjualan per customer/item/periode.
- Buat draft follow-up collection; pengiriman pesan eksternal memerlukan review dan integrasi yang disetujui.

**Kontrol wajib:**
- Availability bukan jaminan stok dapat dikeluarkan; validasi ulang pada saat posting.
- Delivery posted menghasilkan stock ledger event.
- Invoice posted membentuk AR sesuai aturan finance yang telah disahkan.
- Receipt allocation harus seimbang dan dapat ditelusuri.
- AI tidak menghitung total final atau mengubah saldo AR.

## 5.4 Flow D — Supplier Invoice-to-Payment (AP)

**Aktor:** Finance Staff, Purchasing, Approver
**Tujuan:** invoice supplier diverifikasi terhadap PO dan penerimaan, lalu dibayar sesuai otorisasi.

```mermaid
flowchart TD
    A[Invoice supplier diterima] --> B[Upload ke Incoming Document Inbox]
    B --> C[OCR / AI extraction]
    C --> D[Draft field hasil ekstraksi]
    D --> E[Finance review dan koreksi]
    E --> F[Match supplier + PO + Goods Receipt]
    F --> G{Match sesuai toleransi?}
    G -- Tidak --> H[Exception queue: selisih qty/harga/duplikasi]
    H --> I[Purchasing / Finance investigasi]
    I --> F
    G -- Ya --> J[Create Supplier Invoice]
    J --> K[Validasi invoice number, tax, total, due date]
    K --> L[Post AP invoice]
    L --> M[AP aging diperbarui]
    M --> N[Payment proposal / payment queue]
    N --> O[Approval pembayaran sesuai policy]
    O --> P{Disetujui?}
    P -- Tidak --> Q[Hold / revise]
    P -- Ya --> R[Catat pembayaran]
    R --> S[Alokasi ke invoice]
    S --> T[AP balance diperbarui]
```

**Kontrol wajib:**
- Hasil OCR/AI selalu draft sampai dikonfirmasi.
- Duplicate candidate adalah warning/exception, bukan auto-delete.
- Toleransi matching harus berupa konfigurasi deterministik.
- Posting AP dan pembayaran menggunakan transaction service resmi.
- Bukti pembayaran disimpan sebagai dokumen terkait.

## 5.5 Flow E — Stock Count & Adjustment

**Aktor:** Warehouse Staff, Warehouse Supervisor, Finance/Auditor sesuai kebijakan.

```mermaid
flowchart TD
    A[Warehouse buka Stock Count] --> B[Buat count session]
    B --> C[Pilih warehouse dan item scope]
    C --> D[Ambil snapshot sistem sesuai aturan cut-off]
    D --> E[Petugas input hasil hitung fisik]
    E --> F[Sistem hitung variance]
    F --> G{Ada selisih?}
    G -- Tidak --> H[Review dan close count]
    G -- Ya --> I[Investigasi dan lampirkan alasan]
    I --> J[Supervisor review]
    J --> K{Adjustment diizinkan?}
    K -- Tidak --> L[Recount / escalate]
    K -- Ya --> M[Approve adjustment]
    M --> N[Post stock adjustment]
    N --> O[Stock ledger diperbarui]
    O --> P[Audit trail dan laporan variance]
```

**Kontrol wajib:** adjustment tidak mengubah ledger lama; sistem membuat event koreksi baru. Snapshot, cut-off, recount, alasan, approver, dan selisih harus dapat ditelusuri.

## 5.6 Flow F — Finance monitoring & period close

**Aktor:** Finance Manager, Finance Staff, Owner/Approver, Auditor.

```mermaid
flowchart TD
    A[Finance Overview] --> B[Review cash/bank, AR, AP]
    B --> C[Review unmatched / overdue / exceptions]
    C --> D[Open General Ledger / Trial Balance]
    D --> E[Review journal dan subledger reconciliation]
    E --> F{Ada selisih atau transaksi belum lengkap?}
    F -- Ya --> G[Investigasi dan koreksi melalui transaksi resmi]
    G --> B
    F -- Tidak --> H[Closing Checklist]
    H --> I[Validasi periode, saldo, dan approval]
    I --> J{Checklist lolos?}
    J -- Tidak --> K[Resolve outstanding items]
    K --> H
    J -- Ya --> L[Submit period close]
    L --> M[Approval sesuai policy]
    M --> N[Lock period]
    N --> O[Audit record dan laporan final]
```

**Catatan:** cakupan laporan P&L, Balance Sheet, pajak, dan jurnal final harus mengikuti keputusan akuntansi yang disahkan. Jangan tampilkan laporan seolah final jika General Ledger belum lengkap atau rekonsiliasi belum lulus.

---

# 6. User Flow — Dashboard, Reporting, dan AI

## 6.1 Flow G — Executive monitoring

**Aktor:** Owner / Director / Operations Manager.

```mermaid
flowchart TD
    A[Login] --> B[Dashboard]
    B --> C[Pilih company, branch, dan periode]
    C --> D[Lihat KPI dan trend]
    D --> E{Ada KPI / exception yang perlu ditelusuri?}
    E -- Tidak --> F[Review AI Business Insight]
    E -- Ya --> G[Klik KPI / alert]
    G --> H[Drill-down ke report atau transaction list]
    H --> I[Buka record terkait]
    I --> J[Review dokumen, status, dan audit]
    J --> K[Ask AI: jelaskan / ringkas / analisis]
    K --> L[AI menampilkan jawaban + evidence]
    L --> M[User memutuskan tindakan]
    M --> N[Masuk ke modul transaksi / approval / task]
```

**Prinsip:** angka KPI berasal dari metric/report service; AI menjelaskan konteks dan kemungkinan penyebab. AI tidak boleh menjadi sumber tunggal angka resmi.

## 6.2 Flow H — Natural language report request

**Contoh:** "Bandingkan penjualan per cabang bulan ini dengan bulan lalu."

```mermaid
flowchart TD
    A[User membuka Reports atau AI Assistant] --> B[Ajukan pertanyaan laporan]
    B --> C[AI identifikasi metrik, dimensi, periode, filter]
    C --> D[Validasi izin dan kelengkapan parameter]
    D --> E{Parameter cukup dan diizinkan?}
    E -- Tidak --> F[Tanya klarifikasi / jelaskan batas akses]
    F --> B
    E -- Ya --> G[Map ke approved report definition]
    G --> H[Report service menjalankan query terkontrol]
    H --> I[Hasil terstruktur: angka, tabel, chart]
    I --> J[AI buat narasi dan insight dengan evidence]
    J --> K[User simpan view / export jika berizin]
```

**Batas teknis:**
- AI tidak menghasilkan dan mengeksekusi arbitrary SQL.
- Permintaan dipetakan ke daftar metric, dimension, filter, dan report definition yang diizinkan.
- Periode, company, branch, currency, dan definisi metrik ditampilkan.
- Hasil ekspor tetap tunduk pada permission dan audit.

## 6.3 Flow I — Contextual AI dari halaman transaksi

```mermaid
flowchart TD
    A[User membuka record yang diizinkan] --> B[Klik Ask KERJAI]
    B --> C[Sistem membangun context terbatas]
    C --> D[Permission filter + data minimization]
    D --> E[AI menerima context dan pertanyaan]
    E --> F[AI menyusun jawaban]
    F --> G[Validasi evidence / tool result]
    G --> H{Evidence memadai?}
    H -- Tidak --> I[AI menyatakan tidak cukup bukti]
    H -- Ya --> J[Tampilkan jawaban + source links]
    I --> K[User kembali ke record / minta data lain]
    J --> L[User pilih tindakan manual yang tersedia]
```

Contoh per konteks:
- **Invoice:** ringkas invoice, status pembayaran, PO/delivery terkait, dan exception.
- **Item:** jelaskan stock movement, stok per gudang, dan reorder indicator.
- **Customer:** ringkas order, invoice outstanding, dan aging sesuai permission.
- **Supplier:** ringkas PO terbuka, penerimaan, invoice, dan AP.
- **Dashboard:** jelaskan perubahan KPI berdasarkan periode dan filter yang terlihat.

## 6.4 Flow J — AI business insight / anomaly review

```mermaid
flowchart TD
    A[Scheduled metric calculation / user request] --> B[Deterministic rules detect exception]
    B --> C[Create insight candidate]
    C --> D[AI summarizes pattern and possible explanation]
    D --> E[Attach metric and source evidence]
    E --> F[Permission and quality checks]
    F --> G[Publish insight to authorized dashboard]
    G --> H[User opens detail]
    H --> I[Confirm / dismiss / create follow-up task]
```

Insight harus memiliki:
- periode dan scope;
- metrik pembanding;
- sumber data;
- alasan mengapa ditandai;
- tingkat keyakinan atau keterbatasan;
- status tindak lanjut.

Anomaly detection tidak boleh mengubah transaksi atau menuduh fraud tanpa pemeriksaan manusia.

---

# 7. User Flow — Adaptive Configuration & Governance

## 7.1 Flow K — Upload SOP menjadi draft policy

**Aktor:** Company Admin / Process Owner / AI Configuration Admin.

```mermaid
flowchart TD
    A[Admin membuka Adaptive Configuration] --> B[Upload SOP / kebijakan]
    B --> C[Document security and access check]
    C --> D[AI parse clauses and extract candidate rules]
    D --> E[Map candidate rules to supported config schema]
    E --> F[Show source clause + extracted parameter]
    F --> G[Admin reviews and edits draft]
    G --> H[Schema validation]
    H --> I{Valid?}
    I -- Tidak --> J[Show validation errors / unsupported clause]
    J --> G
    I -- Ya --> K[Run policy conflict checks]
    K --> L[Simulation / dry-run on sample scenarios]
    L --> M{Simulation passes?}
    M -- Tidak --> N[Revise policy]
    N --> G
    M -- Ya --> O[Submit for authorized approval]
    O --> P{Approved?}
    P -- Tidak --> Q[Rejected / revise]
    P -- Ya --> R[Activate new version]
    R --> S[Audit, effective date, rollback option]
```

## 7.2 Contoh mapping SOP ke parameter

| Isi kebijakan (contoh) | Parameter konfigurasi | Validasi |
|---|---|---|
| "Pembelian di atas Rp10 juta disetujui manager" | `approval_threshold` dan `approver_role` | Role harus aktif; batas nominal dan currency valid |
| "Invoice wajib memiliki PO dan bukti penerimaan" | `required_document_refs` / `match_policy` | Referensi dokumen tersedia; aturan tidak konflik |
| "Pengajuan diproses maksimal 2 hari kerja" | `sla_business_hours` | Kalender kerja dan timezone ditetapkan |
| "Gudang cabang tidak boleh melihat gudang lain" | `warehouse_scope_policy` | Uji akses lintas warehouse/branch |

**Tidak boleh diterjemahkan otomatis menjadi konfigurasi aktif:** aturan pajak, formula jurnal, costing, atau aturan legal/akuntansi yang belum memiliki schema dan pengesahan ahli.

## 7.3 Flow L — Simulasi dan aktivasi policy

```mermaid
flowchart TD
    A[Draft policy version] --> B[Static schema validation]
    B --> C[Conflict / precedence validation]
    C --> D[Dry-run against scenarios]
    D --> E[Compare current vs proposed outcome]
    E --> F[Review impact summary]
    F --> G{Authorized approval?}
    G -- No --> H[Reject / revise]
    G -- Yes --> I[Set effective date]
    I --> J[Activate immutable version]
    J --> K[New transactions use active version]
    K --> L[Historical transactions retain original policy reference]
    J --> M[Monitor and rollback if necessary]
```

## 7.4 Flow M — AI-generated dashboard / saved view

```mermaid
flowchart TD
    A[User asks for a dashboard view] --> B[AI parses requested metrics and layout]
    B --> C[Resolve to approved metrics and components]
    C --> D[Check permissions and data scope]
    D --> E[Generate view draft]
    E --> F[Preview with sample/current authorized data]
    F --> G{User accepts?}
    G -- No --> H[Edit request]
    H --> A
    G -- Yes --> I[Save as personal or shared view]
    I --> J[Version and permission controls]
```

AI hanya memilih komponen visual yang sudah disediakan dan metric resmi. AI tidak membuat HTML/JavaScript bebas, tidak mengubah schema database, dan tidak membuat definisi metrik baru tanpa governance.

---

# 8. User Flow — Documents, Integration, dan Hybrid AI

## 8.1 Flow N — Incoming document extraction

```mermaid
flowchart TD
    A[Upload / scan document] --> B[Classify document type]
    B --> C[Check access, malware, file limits]
    C --> D[OCR / extraction engine]
    D --> E[Create extracted-field draft]
    E --> F[Show original document beside extracted values]
    F --> G[User corrects and confirms]
    G --> H[Validate required fields and duplicate candidates]
    H --> I{Validation passes?}
    I -- No --> J[Resolve exceptions]
    J --> G
    I -- Yes --> K[Create linked ERP draft]
    K --> L[User submits through normal ERP flow]
```

AI extraction tidak boleh langsung mem-posting invoice, receipt, payment, atau journal.

## 8.2 Flow O — Hybrid AI routing

```mermaid
flowchart TD
    A[User submits AI request] --> B[Authenticate caller and resolve permissions]
    B --> C[Classify task and data sensitivity]
    C --> D{Allowed local processing?}
    D -- Yes --> E[Route to local model/service]
    D -- No --> F{Cloud AI allowed by policy?}
    F -- No --> G[Explain unavailable route / offer redaction]
    F -- Yes --> H[Apply minimization and masking]
    H --> I[Route to approved cloud provider]
    E --> J[Validate tool outputs and evidence]
    I --> J
    J --> K[Return answer with source and route metadata]
    K --> L[Record usage, audit, and cost metadata]
```

**Ketentuan:**
- Routing tidak boleh memperluas permission pengguna.
- Cloud route mengikuti kebijakan data perusahaan dan klasifikasi dokumen.
- Secret, credential, dan data yang tidak relevan tidak dikirim ke model.
- Bila local runtime tidak tersedia, sistem tidak boleh diam-diam mengirim data sensitif ke cloud.
- Status local/cloud dan keterbatasan layanan harus terlihat oleh admin yang berwenang.

## 8.3 Flow P — Internet terputus

```mermaid
flowchart TD
    A[Internet unavailable] --> B[Detect connectivity state]
    B --> C[Continue local ERP services supported by deployment]
    C --> D[Queue eligible outbound sync / cloud-dependent requests]
    D --> E[Show pending / unavailable state]
    E --> F[Internet restored]
    F --> G[Retry with idempotency and conflict checks]
    G --> H[Record sync outcome]
    H --> I[Notify authorized user]
```

Offline mode bukan berarti seluruh fitur otomatis tersedia. Scope transaksi lokal, sinkronisasi, conflict resolution, dan batas cloud-dependent harus ditetapkan dalam SAD/ADR serta diuji.

---

# 9. Cross-Module Navigation & Deep-Link Map

| Dari | Konteks | Tujuan deep link |
|---|---|---|
| Dashboard → AR overdue | KPI aging | Finance → AR → filtered invoice list |
| Dashboard → Low stock | Item/reorder alert | Inventory → Item Detail / Reorder |
| Dashboard → Open PO | PO status | Purchasing → PO Detail |
| Dashboard → Sales trend | Period + dimension | Reports → Sales Analytics |
| Customer Detail | Customer identity | Sales Orders, Invoices, Receipts, AR |
| Supplier Detail | Supplier identity | Purchase Orders, Goods Receipts, AP |
| Item Detail | Item identity | Stock Ledger, Warehouse Balance, Purchase/Sales History |
| PO Detail | PO reference | Goods Receipt, Supplier Invoice Matching |
| Goods Receipt Detail | Receipt reference | Item Stock Ledger, linked PO |
| Sales Order Detail | SO reference | Delivery, Sales Invoice |
| Delivery Detail | Delivery reference | Stock Ledger, Sales Order |
| Invoice Detail | Invoice reference | Receipt Allocation, AR Aging, Documents |
| AI Answer | Evidence reference | Authorized source record/report/document |
| Approval Item | Transaction reference | Original transaction detail + policy version |
| Audit Event | Entity/event reference | Original record (read-only according to permission) |

Deep link harus membawa filter dan konteks yang diperlukan, tetapi tidak boleh membawa atau mengasumsikan otorisasi. Server selalu melakukan authorization ulang.

---

# 10. Global State, Status, dan Exception UX

## 10.1 Status transaksi generik

Status final mengikuti state machine per jenis transaksi. Pola generik:

```text
Draft
  └── Submitted
       ├── Needs Revision → Draft / Resubmitted
       ├── Rejected
       └── Approved
            ├── Partially Processed
            ├── Processed / Posted
            ├── Closed
            └── Reversed / Adjusted (melalui event koreksi)
```

Tidak semua transaksi menggunakan seluruh status di atas. Label dan transisi harus berasal dari state machine domain masing-masing.

## 10.2 Exception center

Exception yang sebaiknya dapat ditemukan melalui Dashboard dan Operations:

- approval overdue;
- PO belum diterima melewati tanggal;
- partial receipt/backorder;
- invoice tidak match dengan PO/receipt;
- invoice duplicate candidate;
- AR overdue;
- AP due;
- low stock / reorder;
- stock count variance;
- failed import;
- failed integration/sync;
- backup failed;
- local AI runtime unavailable;
- cloud AI quota/policy restriction;
- policy draft validation conflict.

Setiap exception harus memiliki severity, owner/assignee, source record, timestamp, dan next action yang diizinkan.

## 10.3 Empty, error, dan loading states

- **Empty:** jelaskan mengapa belum ada data dan tampilkan tindakan awal yang relevan.
- **No permission:** jelaskan bahwa akses tidak tersedia; jangan membocorkan nama/isi record.
- **Data unavailable:** tampilkan waktu data terakhir diperbarui.
- **Partial data:** tandai komponen yang belum lengkap; jangan menampilkan total seolah final.
- **AI no evidence:** jawab bahwa bukti tidak cukup dan arahkan ke sumber yang dapat diperiksa.
- **Offline:** bedakan fungsi lokal yang tetap tersedia dengan fitur yang membutuhkan cloud.
- **Validation error:** tunjukkan field/aturan yang gagal dan cara memperbaikinya.

---

# 11. Responsive Navigation

| Pengalaman | Desktop | Tablet | Mobile |
|---|---|---|---|
| Primary navigation | Sidebar penuh | Collapsible sidebar | Bottom nav terbatas + More |
| Dashboard | Multi-column KPI dan analitik | 2-column / stacked | KPI ringkas dan alert |
| Sales/Purchasing forms | Full form + side panel | Responsive form | Input sederhana; transaksi kompleks dapat diarahkan ke desktop |
| Warehouse | Table + detail | Touch-friendly list | Scan/input/count task |
| Approval | Queue + detail side-by-side | Queue/detail | Review dan approve sesuai permission |
| Reports | Filter panel + table/chart | Stacked panels | Ringkasan; export/report kompleks diarahkan ke desktop |
| AI Assistant | Side panel atau full page | Full page/panel | Full-screen conversation |
| Admin | Full settings navigation | Collapsible | Basic settings; konfigurasi kritis disarankan desktop |

Mobile bottom navigation yang disarankan:
1. Home
2. Work
3. Create / Quick Action (hanya jika context jelas)
4. AI
5. More

Menu `More` memuat domain lain sesuai role. Jangan memaksa seluruh modul ERP masuk bottom navigation.

---

# 12. UX Acceptance Criteria

## 12.1 Navigation acceptance

- [ ] Pengguna hanya melihat menu sesuai module entitlement dan permission.
- [ ] Setiap halaman memiliki breadcrumb atau cara kembali yang jelas.
- [ ] Search global hanya mengembalikan record yang boleh diakses.
- [ ] Deep link memeriksa ulang authorization.
- [ ] Dashboard KPI dapat di-drill-down ke sumber data.
- [ ] Halaman list memiliki filter, sort, search, pagination, dan empty/error states.
- [ ] Halaman detail menampilkan status, related records, dokumen, aktivitas, dan audit sesuai izin.
- [ ] Menu yang belum tersedia tidak tampil sebagai halaman kosong.
- [ ] Label demo terlihat jelas pada semua permukaan demo.

## 12.2 Transaction flow acceptance

- [ ] Purchase-to-stock dapat diselesaikan dari PO sampai stock ledger.
- [ ] Sales-to-cash dapat ditelusuri dari sales order sampai receipt allocation.
- [ ] Supplier invoice dapat direview dan dimatch sebelum posting AP.
- [ ] Stock count menghasilkan variance dan adjustment event yang dapat diaudit.
- [ ] Transaksi posted tidak dapat diedit/hapus langsung.
- [ ] Status di dashboard, inbox, list, dan detail konsisten.
- [ ] Retry/double-click tidak menghasilkan transaksi duplikat.

## 12.3 AI UX acceptance

- [ ] AI selalu berjalan dengan identitas dan permission caller.
- [ ] Jawaban numerik menggunakan approved report/metric services.
- [ ] Jawaban penting menyertakan evidence/source links.
- [ ] Fakta, interpretasi, dan rekomendasi dibedakan.
- [ ] AI mengakui jika bukti tidak cukup.
- [ ] AI tidak dapat mem-posting transaksi atau mengeksekusi arbitrary SQL.
- [ ] Draft yang dibuat AI harus direview dan dikirim melalui alur ERP normal.
- [ ] Contextual AI tidak membocorkan record yang tidak dapat dibuka pengguna.

## 12.4 Adaptive configuration acceptance

- [ ] SOP upload menghasilkan draft, bukan konfigurasi aktif.
- [ ] Setiap parameter hasil ekstraksi menunjuk sumber/clauses bila tersedia.
- [ ] Schema dan conflict validation dijalankan.
- [ ] Critical policy dapat disimulasikan sebelum aktivasi.
- [ ] Aktivasi membutuhkan approver berwenang.
- [ ] Version, effective date, actor, dan rollback tercatat.
- [ ] Transaksi historis tetap merujuk policy version saat diproses.

---

# 13. Traceability — Sitemap & Flow ke PRD

| Sitemap / Flow | PRD Functional Requirements | User Stories terkait | Rilis utama |
|---|---|---|---|
| Workspace & onboarding | FR-001–004, FR-100–103 | US-063, US-072 | R0 |
| Executive Dashboard | FR-050 | US-001–003 | R1 |
| Sales | FR-030–035 | US-020–022 | R1 |
| Purchasing | FR-010–014 | US-010–011 | R1 (PR P1 sesuai PRD) |
| Inventory & Warehouse | FR-020–024, FR-013, FR-033 | US-012–013, US-011 | R1 |
| Finance | FR-040–044, FR-014, FR-034–035 | US-030–032 | R1 (GL mengikuti keputusan) |
| Reports & Analytics | FR-050–052 | US-001–003, US-041, US-043 | R1/R2 |
| AI Assistant | FR-060–064 | US-040–043 | R2 |
| Adaptive Configuration | FR-070–077 | US-050–055 | R3 |
| Workflow / Approval | FR-080–082 | US-010, US-050–053, US-070 | R1/R3 |
| Documents / Integration | FR-090–092, FR-062–063 | US-050, US-060–063 | R0/R2 |
| Audit / Health / Backup / License | FR-100–103 | US-070–072, US-063 | R0 |
| Hybrid AI routing | FR-060–064, FR-101–103 | US-060–063 | R2 |

**Catatan konsistensi PRD:** FR-010 Purchase Request dan FR-011 Supplier Quotation Comparison diberi prioritas P1, sedangkan FR-012 PO dan FR-013 Goods Receipt P0. Karena itu sitemap menandai Purchase Request dan Supplier Quotation sebagai capability P1, bukan syarat untuk menjalankan jalur PO dasar pada R1. Product owner perlu mengunci apakah PO dapat dibuat langsung atau harus berasal dari Purchase Request.

---

# 14. Rekomendasi Urutan Pembuatan Wireframe

## Sprint UX-0 — Shell dan fondasi
1. Login / workspace selection.
2. Global shell dan role-based navigation.
3. Dashboard skeleton.
4. Global search dan notification center.
5. User profile dan settings dasar.

## Sprint UX-1 — Distribution core
1. Customer list/detail.
2. Supplier list/detail.
3. Item list/detail.
4. Purchase Order list/create/detail.
5. Goods Receipt flow.
6. Sales Order list/create/detail.
7. Delivery flow.
8. Sales Invoice dan Customer Receipt.
9. AR/AP overview.

## Sprint UX-2 — Inventory, finance, reporting
1. Stock on Hand dan Stock Ledger.
2. Transfer, stock count, adjustment.
3. Cash & Bank.
4. Finance Overview, GL foundation, period checklist.
5. Standard reports dan drill-down.
6. Approval Center dan Work Inbox.

## Sprint UX-3 — AI Intelligence
1. Global AI Assistant.
2. Contextual AI panel pada dashboard dan record.
3. Natural language report request.
4. Evidence/source viewer.
5. AI insight panel dan anomaly review.
6. Document extraction review.

## Sprint UX-4 — Adaptive Governance
1. SOP upload.
2. AI extracted policy draft.
3. Configuration editor/diff.
4. Validation/conflict report.
5. Simulation results.
6. Approval, activation, version history, rollback.
7. Schema-driven saved dashboard view.

---

# 15. Open Decisions Sebelum Sitemap Dikunci

1. **Purchase Request wajib atau opsional?** PRD memberi P1 pada Purchase Request, tetapi perlu diputuskan apakah PO dapat dibuat langsung pada MVP.
2. **Quotation flow:** apakah quotation customer dan supplier sama-sama termasuk MVP, atau hanya PO/SO dasar?
3. **General Ledger depth:** apakah MVP mencakup jurnal otomatis lengkap dan laporan keuangan formal, atau hanya finance subledger dan GL foundation?
4. **Stock costing:** FIFO, moving average, atau metode lain harus diputuskan sebelum stock valuation dan margin dianggap final.
5. **Multi-company / multi-branch:** apakah aktif pada MVP atau single company dengan struktur siap ekspansi?
6. **Sales returns dan purchase returns:** masuk R1 atau fase lanjutan?
7. **Payment execution:** pencatatan pembayaran manual dahulu atau integrasi bank pada fase awal?
8. **Approval policy defaults:** siapa approver default untuk PO, discount, stock adjustment, dan payment?
9. **AI visibility:** apakah semua role boleh memakai AI global, atau ada entitlement/limit per role?
10. **Mobile warehouse workflow:** apakah scan barcode/QR menjadi kebutuhan MVP atau tahap berikutnya?
11. **Offline mode:** transaksi mana yang benar-benar boleh berjalan saat internet terputus?
12. **Customer-specific fields:** berapa banyak custom field dan tipe field yang didukung tanpa extension khusus?

Keputusan di atas memengaruhi menu, form, status, serta alur transaksi. Jangan mengunci wireframe detail untuk bagian yang belum diputuskan tanpa menandai asumsi.

---

# 16. Definition of Ready untuk Desain dan Engineering

Sebuah halaman/flow siap masuk wireframe detail jika:
- persona dan tujuan halaman jelas;
- PRD requirement yang didukung terpetakan;
- primary action dan status state didefinisikan;
- permission dan scope data diketahui;
- validasi dan exception utama ditentukan;
- sumber angka/status ditentukan;
- AI touchpoint dan batasnya jelas;
- responsive target ditentukan;
- open decisions yang memblokir sudah diselesaikan atau asumsi disetujui.

Sebuah flow siap masuk engineering jika selain hal di atas:
- business rules dan state machine dikunci;
- API/data contract ditentukan di SAD/ADR;
- audit events dan idempotency ditetapkan;
- acceptance tests dan test data tersedia;
- migration/rollback plan tersedia untuk perubahan data/configuration.

---

# 17. Change Log

## v1.0 — 26 Desember 2026
- Pemetaan sitemap global dan seluruh domain ERP berdasarkan PRD v2.0.
- Penambahan role-based navigation dan release-aware sitemap.
- Pemetaan alur onboarding, purchase-to-stock, sales-to-cash, AP, stock count, finance close.
- Pemetaan dashboard, natural language reporting, contextual AI, insight, adaptive configuration, document extraction, hybrid routing, dan offline behavior.
- Penambahan cross-module deep links, exception UX, responsive navigation, acceptance criteria, traceability, dan open decisions.
