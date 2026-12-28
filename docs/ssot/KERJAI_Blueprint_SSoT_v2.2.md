# KERJAI — Blueprint SSoT v2.2
## AI-Adaptive Smart ERP & Hybrid Smart Office Platform

| Atribut | Nilai |
|---|---|
| Dokumen | KERJAI Blueprint — Single Source of Truth |
| Versi | 2.2 |
| Tanggal | 26 Desember 2026 |
| Status | Proposed Product Baseline — menunggu persetujuan pemilik produk |
| Menggantikan | Blueprint SSoT v2.1 |
| Dokumen turunan | KERJAI PRD v2.0 |
| Prinsip | One Core. One Standard. Multiple Businesses. |
| Positioning | AI-Adaptive Smart ERP — Hybrid AI Smart Office |

> **Fleksibel dalam adaptasi. Ketat dalam kontrol. Akurat dalam transaksi.**

---

# 0. Tujuan, Status, dan Hierarki Dokumen

## 0.1 Tujuan

Dokumen ini menetapkan arah bisnis, identitas produk, ruang lingkup, prinsip operasi, arsitektur konseptual, model deployment, keamanan, monetisasi, dan roadmap KERJAI.

KERJAI v2.2 merupakan perubahan arah produk dari *workflow-first Smart Office* menjadi **ERP-first, AI-powered Smart Office**. Workflow, approval, document intelligence, dan knowledge assistant tetap dipertahankan, tetapi menjadi bagian dari sistem ERP yang terintegrasi, bukan pusat produk.

## 0.2 Hierarki dokumen

1. **Blueprint SSoT** — mengapa produk dibuat, untuk siapa, batas produk, prinsip, dan strategi.
2. **PRD** — apa yang harus dilakukan produk, requirement, user story, acceptance criteria, dan UX.
3. **SAD/ADR** — bagaimana sistem dibangun dan keputusan teknis yang dikunci.
4. **Implementation Guide** — cara tim dan coding agent membangun, menguji, serta merilis sistem.

Dokumen turunan tidak boleh mengubah keputusan SSoT secara diam-diam. Konflik harus diangkat sebagai usulan perubahan produk atau ADR.

## 0.3 Status dan asumsi

Dokumen ini adalah rancangan produk yang perlu divalidasi melalui pilot. Dokumen ini bukan sertifikasi keamanan, jaminan performa hardware, opini hukum, atau spesifikasi final akuntansi/pajak.

Baseline sumber yang ditinjau adalah **KERJAI Blueprint SSoT v2.1**. Dokumen PRD v1.1, SAD/ADR v1.1, dan OpenCode-ECC v1.0 disebut dalam v2.1 tetapi tidak tersedia untuk audit independen saat penyusunan ini. Karena itu, PRD v2.0 di bawah dibuat ulang berdasarkan SSoT v2.1 dan keputusan produk terbaru; dokumen arsitektur teknis lama harus diselaraskan setelahnya.

## 0.4 Perubahan utama dari v2.1

1. Positioning berubah dari Hybrid AI Smart Office & Agentic Operating System menjadi **AI-Adaptive Smart ERP & Hybrid Smart Office Platform**.
2. ERP transaksi menjadi inti: Finance, Sales, Purchasing, Inventory, dan Operations.
3. AI menjadi intelligence layer lintas modul, bukan chatbot terpisah.
4. Ditambahkan **AI-Adaptive Configuration & Governance Engine** untuk menerjemahkan SOP/kebijakan menjadi draft konfigurasi yang tervalidasi.
5. Database, business rules, dan transaction engine tetap deterministik; AI tidak memiliki akses tulis langsung ke database produksi.
6. Workflow, approval, document management, RAG, audit, dan notifikasi tetap ada sebagai kemampuan platform.
7. Smart Office Box menjadi opsi deployment appliance, bukan ketergantungan produk.
8. Strategi implementasi: mulai dari distribusi/perdagangan dengan transaksi end-to-end yang nyata; perluasan modul bertahap.
9. Klaim offline, keamanan, AI lokal, dan kapasitas server harus dibuktikan dengan benchmark, bukan diasumsikan.

---

# BAGIAN A — IDENTITAS DAN POSITIONING

## 1. Ringkasan Eksekutif

KERJAI adalah **AI-Adaptive Smart ERP**: platform ERP terintegrasi yang menjalankan transaksi dan operasional perusahaan, dilengkapi AI untuk memahami data, membaca kebijakan/SOP, menghasilkan analisis, membantu pelaporan, dan mengusulkan konfigurasi proses kerja.

KERJAI dapat dipasang pada server atau virtual machine milik pelanggan, atau disediakan sebagai **KERJAI Smart Office Box** berbasis perangkat bisnis seperti Lenovo ThinkCentre untuk beban kerja yang sesuai. Arsitektur hybrid memungkinkan pemrosesan lokal untuk data dan layanan yang cocok dijalankan di lingkungan pelanggan, serta penggunaan cloud AI secara selektif untuk pekerjaan yang membutuhkan model atau komputasi lebih besar.

KERJAI memiliki tiga fondasi:
- **ERP Core:** sumber kebenaran transaksi dan data operasional.
- **AI Intelligence Engine:** memahami pertanyaan, dokumen, SOP, dan data ERP untuk menghasilkan jawaban, analisis, serta rekomendasi.
- **Adaptive Governance Engine:** mengubah kebutuhan dan kebijakan menjadi konfigurasi yang tervalidasi, disetujui, diberi versi, dan dapat diaudit.

KERJAI bukan proyek custom ERP per pelanggan. Produk menggunakan satu core, satu model data standar, dan konfigurasi yang dibatasi oleh kemampuan produk. Kebutuhan yang tidak didukung konfigurasi masuk evaluasi roadmap atau layanan integrasi/ekstensi yang dikendalikan.

## 2. Visi dan janji produk

### 2.1 Visi

Membantu perusahaan menjalankan bisnis melalui satu sistem operasional yang terintegrasi, dapat diaudit, adaptif terhadap kebijakan perusahaan, dan ditingkatkan dengan kecerdasan AI tanpa mengorbankan akurasi transaksi.

### 2.2 Janji produk

- Satu sumber data operasional untuk modul yang diaktifkan.
- Transaksi diproses oleh aturan deterministik yang dapat diuji.
- AI membantu memahami, menganalisis, dan menyiapkan pekerjaan.
- Kebijakan perusahaan dapat diterjemahkan menjadi konfigurasi tanpa mengubah kode inti.
- Data dapat ditempatkan di lingkungan pelanggan dengan opsi hybrid AI.
- Manajemen memperoleh dashboard dan laporan berdasarkan data yang dapat ditelusuri.

### 2.3 Tagline

**KERJAI — Smart ERP. Hybrid AI. Your Own Smart Office.**

Alternatif pesan produk:
- “ERP yang beradaptasi dengan bisnis Anda, tanpa mengorbankan kontrol.”
- “AI membantu mengambil keputusan. ERP menjaga transaksi tetap benar.”
- “One Core. One Standard. Every Business Adapts.”

## 3. Masalah pelanggan yang diselesaikan

1. Data penjualan, pembelian, stok, keuangan, dan operasional tersebar di spreadsheet dan aplikasi berbeda.
2. Data yang sama dimasukkan berulang dan menghasilkan selisih.
3. Pemilik/manajemen sulit melihat kondisi bisnis terkini tanpa meminta rekap manual.
4. Proses bisnis bergantung pada individu dan pengetahuan yang tidak terdokumentasi.
5. ERP yang terlalu kaku mendorong customisasi kode; customisasi berlebihan meningkatkan biaya upgrade dan pemeliharaan.
6. AI publik tidak selalu sesuai untuk data sensitif atau proses transaksi.
7. Perusahaan membutuhkan AI tetapi tidak ingin setiap pengguna mengelola akun dan biaya AI sendiri-sendiri.
8. Perusahaan membutuhkan sistem yang dapat dipasang di server sendiri, namun tidak ingin mengelola seluruh stack dari nol.

## 4. Target pasar dan strategi vertikal

### 4.1 Beachhead market

Fokus awal adalah perusahaan distribusi, grosir, perdagangan, dan bisnis dengan aktivitas pembelian-penjualan-persediaan yang nyata. Segmen awal dapat mencakup perusahaan berkembang dengan sekitar 10–100 pengguna, tetapi ukuran pengguna bukan jaminan kapasitas server.

Alasan memilih distribusi/perdagangan:
- Siklus pembelian, penerimaan, stok, penjualan, pengiriman, invoice, dan pembayaran mudah didemonstrasikan.
- Dampak operasional dapat diukur.
- Data master dan transaksi memiliki pola yang relatif berulang lintas perusahaan.
- AI dapat memberi nilai pada analisis margin, aging, pergerakan stok, pembelian, dan performa customer.

### 4.2 Segmen lanjutan

1. Jasa dan kontraktor: proyek, biaya, pengadaan, invoice, timesheet.
2. Manufaktur ringan: BOM, work order, pemakaian material, hasil produksi — setelah fondasi inventory dan costing matang.
3. Multi-cabang/multi-gudang: konsolidasi, transfer, otorisasi lintas lokasi.
4. Corporate: SSO, advanced RBAC, audit, integrasi, HA/DR, SLA, dan kontrol enterprise.

### 4.3 Prinsip verticalization

KERJAI tidak membangun fork aplikasi untuk setiap industri. Perbedaan industri ditangani melalui:
- modul dan capability pack standar;
- konfigurasi yang tervalidasi;
- template chart of accounts dan dokumen;
- metadata dan custom fields yang dibatasi;
- konektor;
- extension API dengan kontrak stabil.

Modul vertikal baru hanya masuk core jika dapat digunakan lintas pelanggan target dan layak dipelihara.

---

# BAGIAN B — STRATEGI PRODUK DAN OPERATING STANDARD

## 5. Prinsip produk

### 5.1 One Core. One Standard. Multiple Businesses.

Satu core product digunakan oleh seluruh pelanggan. Perbedaan pelanggan dikelola melalui workspace, konfigurasi, template, permission, dan integrasi — bukan fork kode.

### 5.2 ERP-first, AI-powered

ERP adalah sistem pencatat dan pelaksana transaksi. AI adalah lapisan kecerdasan yang membaca data yang diizinkan dan membantu pengguna. AI tidak menggantikan aturan transaksi.

### 5.3 Flexible in configuration, strict in transaction

Fleksibilitas diberikan pada:
- dashboard dan saved views;
- report layouts;
- custom metadata/fields yang diizinkan;
- template dokumen;
- approval matrix;
- workflow dan SLA;
- notifikasi;
- policy yang didukung schema;
- mapping data eksternal.

Kontrol ketat diberlakukan pada:
- identitas dan otorisasi;
- tenant/workspace isolation;
- posting jurnal;
- saldo kas/bank;
- pergerakan dan costing stok;
- nomor dokumen;
- periode akuntansi;
- pajak;
- audit trail;
- integritas transaksi dan referensinya.

### 5.4 Deterministic core, probabilistic intelligence

- Perhitungan uang, pajak, kuantitas, saldo, jurnal, status transaksi, dan otorisasi dilakukan oleh kode deterministik.
- LLM boleh mengekstrak, mengklasifikasi, merangkum, menjelaskan, dan menyarankan.
- Hasil AI harus memiliki provenance, confidence/uncertainty, dan mekanisme koreksi.
- Jika data atau sumber tidak cukup, AI harus menyatakan tidak cukup bukti, bukan mengarang.

### 5.5 Human accountability

Keputusan yang berisiko atau memiliki konsekuensi finansial/legal tetap memerlukan otorisasi manusia sesuai kebijakan. AI boleh menyiapkan draft atau rekomendasi, bukan menyetujui transaksi atas nama manusia tanpa mekanisme eksplisit yang telah disahkan.

## 6. KERJAI Operating Standard

1. **One Source of Truth:** setiap transaksi utama dicatat sekali dan digunakan ulang.
2. **Data Once, Reuse Everywhere:** master dan referensi dipakai lintas modul.
3. **One Approval Engine:** approval mengikuti policy terpusat.
4. **Everything Auditable:** perubahan dan keputusan penting tercatat.
5. **Least Privilege:** pengguna dan AI hanya melihat data sesuai hak akses.
6. **AI First, Human Controlled:** AI membantu, sistem memvalidasi, manusia mengesahkan tindakan sensitif.
7. **No Silent Mutation:** tidak ada perubahan data kritis tanpa event, alasan, identitas, dan audit.
8. **Versioned Policy:** transaksi merekam versi aturan yang berlaku saat transaksi diproses.
9. **Reconciliation over Guessing:** selisih harus ditampilkan dan diselesaikan, bukan disamarkan.
10. **Graceful Degradation:** ketika cloud tidak tersedia, fungsi lokal yang didukung tetap berjalan; fitur cloud-dependent diberi status jelas.

---

# BAGIAN C — PRODUK DAN RUANG LINGKUP ERP

## 7. Product capability map

### 7.1 ERP Core

| Domain | Kemampuan |
|---|---|
| Foundation | Workspace, company, branch, user, role, permission, master data |
| Finance | Cash/bank, AR, AP, expenses, journal, general ledger, period close, financial reports |
| Sales | Lead/customer dasar, quotation, sales order, delivery, sales invoice, sales return |
| Purchasing | Supplier, purchase request, RFQ/quotation comparison, purchase order, goods receipt, supplier invoice |
| Inventory | Item, warehouse, stock ledger, transfer, adjustment, stock count, reorder rules |
| Operations | Task/work inbox, operational requests, service/work orders sesuai paket |
| Documents | Attachment, metadata, version, OCR/extraction, links to transactions |
| Workflow | Approval matrix, task routing, SLA, notification |
| Reporting | Operational reports, financial reports, dashboards, exports |
| Administration | Settings, audit, backup, health, integration, licensing |

### 7.2 Modul bukan berarti semua harus dirilis bersamaan

Urutan implementasi:
- **Foundation:** identity, company/workspace, master data, audit, permissions, document storage, configuration registry.
- **Distribution MVP:** purchasing, inventory, sales, AR/AP dasar, cash/bank dasar, dashboard, reports, approval.
- **Accounting hardening:** GL, journal, period controls, reconciliation, financial statements, audit review.
- **AI Intelligence:** grounded Q&A, reporting copilot, anomaly detection, document extraction, business insight.
- **Adaptive Governance:** SOP-to-policy draft, schema-driven UI, simulation, versioning, rollback.
- **Expansion:** HR, payroll, manufacturing, project costing, advanced multi-company.

Fitur finance yang belum lulus validasi akuntansi tidak boleh dipasarkan sebagai accounting lengkap.

## 8. Batas MVP komersial

MVP komersial pertama adalah **KERJAI Distribution & Trading Core**, bukan ERP universal.

MVP wajib menyelesaikan alur nyata:
1. Buat master item, customer, supplier, warehouse, unit, tax setting dasar.
2. Buat purchase order.
3. Terima barang terhadap PO dan catat stock ledger.
4. Buat sales order.
5. Alokasikan/keluarkan barang dan buat delivery.
6. Buat sales invoice dan catat AR.
7. Catat supplier invoice dan AP terhadap pembelian/penerimaan.
8. Catat penerimaan dan pengeluaran kas/bank dasar.
9. Tampilkan stok, penjualan, pembelian, AR/AP aging, dan ringkasan manajemen.
10. Simpan approval, audit trail, dokumen, dan sumber data.
11. Sediakan AI Assistant read-only yang menjawab pertanyaan berdasarkan data yang diizinkan dan menampilkan sumber.
12. Sediakan konfigurasi role, approval threshold, dashboard, dan report views.

### 8.1 Non-goals MVP

- Payroll lengkap dan HRIS lengkap.
- Manufacturing execution/MRP kompleks.
- Consolidation multi-entity tingkat enterprise.
- Tax filing otomatis tanpa validasi ahli.
- AI yang membuat atau memposting jurnal tanpa aturan dan persetujuan.
- AI yang menulis SQL bebas atau mengakses database produksi langsung.
- Workflow builder tanpa batas.
- Perubahan schema SQL per klien.
- Jaminan kapasitas concurrency tanpa benchmark.
- Klaim “100% offline untuk semua AI”.
- Klaim bahwa ThinkCentre tertentu pasti mampu menjalankan model/kapasitas tertentu sebelum diuji.

## 9. AI Intelligence Layer

### 9.1 AI Assistant lintas modul

Kemampuan:
- tanya jawab natural language atas data ERP yang diizinkan;
- ringkasan periode;
- perbandingan periode;
- penjelasan perubahan KPI;
- pencarian dokumen;
- ekstraksi dokumen;
- rekomendasi tindak lanjut;
- pembuatan draft report;
- navigasi ke transaksi sumber.

Jawaban angka wajib berasal dari query/service deterministik. LLM boleh menyusun penjelasan, tetapi tidak boleh menghitung ulang angka finansial dari ingatan atau teks yang tidak tervalidasi.

### 9.2 Grounded response contract

Setiap jawaban yang mengandung fakta perusahaan harus:
- menyebut periode/filter yang digunakan;
- menyebut sumber atau link ke transaksi/laporan;
- menyebut waktu data terakhir diperbarui;
- membedakan fakta, inferensi, dan rekomendasi;
- menyatakan keterbatasan jika data tidak lengkap;
- menghormati permission pengguna sebelum retrieval;
- tidak mengungkap data lintas workspace atau departemen.

### 9.3 AI task routing

AI Gateway memilih:
- local model untuk tugas lokal yang sesuai;
- cloud model untuk tugas kompleks yang diizinkan;
- deterministic service untuk perhitungan dan validasi;
- queue saat koneksi atau provider tidak tersedia.

Routing mempertimbangkan sensitivitas data, biaya, latency, kemampuan model, dan kebijakan workspace. Cloud escalation harus opt-in per kelas data/fitur, dengan masking dan logging.

### 9.4 AI tidak boleh

- mengarang saldo, stok, invoice, atau status transaksi;
- membuat keputusan otorisasi;
- melewati RBAC;
- melakukan SQL langsung ke production;
- mengubah chart of accounts, costing, tax rule, atau financial period sendiri;
- mem-posting jurnal tanpa jalur transaksi resmi;
- mengubah konfigurasi aktif tanpa validasi dan approval;
- menggunakan dokumen yang tidak boleh diakses pengguna sebagai konteks.

## 10. AI-Adaptive Configuration & Governance Engine

Ini merupakan pembeda produk yang strategis.

### 10.1 Tujuan

Memungkinkan perusahaan menyesuaikan sistem melalui bahasa natural atau dokumen kebijakan tanpa mengubah kode inti ERP. AI menerjemahkan kebutuhan menjadi **draft konfigurasi terstruktur**, bukan program bebas.

### 10.2 Jenis adaptasi yang didukung

| Jenis adaptasi | Cara |
|---|---|
| Dashboard | Schema-driven widgets, saved views |
| Report | Metric catalog, filters, grouping, approved dimensions |
| Form | Approved fields, metadata, required rules |
| Approval | Threshold, role, routing, escalation |
| SLA | Deadline, business calendar, reminder |
| Notification | Event subscription, recipient rules |
| Document template | Approved template and field mapping |
| External mapping | Source-to-canonical field mapping |
| Knowledge policy | Document classification and access scope |

### 10.3 Zona terkunci

AI tidak boleh secara mandiri mengubah:
- skema database inti;
- formula debit/kredit;
- posting rules;
- inventory valuation/costing;
- tax engine;
- financial close;
- numbering/ledger invariants;
- authorization model;
- encryption/secrets;
- audit retention.

Perubahan pada area tersebut memerlukan perubahan produk/engineering, review domain ahli, migration plan, test suite, dan approval release.

### 10.4 SOP-to-Policy lifecycle

1. Upload dokumen dan klasifikasikan sensitivitas.
2. OCR/parser mengekstrak teks dan struktur.
3. AI mengidentifikasi kandidat aturan dan mengutip bagian sumber.
4. Configuration Builder membuat draft JSON sesuai schema registry.
5. Validator memeriksa schema, role existence, coverage, overlap, conflict, dan security invariants.
6. Simulator menjalankan skenario historis/sintetis tanpa mengubah data produksi.
7. Admin meninjau diff sumber → draft → konfigurasi saat ini.
8. Authorized approver menyetujui.
9. Policy version diterbitkan dengan effective date.
10. Runtime membaca versi aktif; transaksi menyimpan policy version.
11. Monitoring mendeteksi kegagalan; rollback mengembalikan versi sebelumnya.

### 10.5 Status konfigurasi

`DRAFT → VALIDATING → SIMULATED → PENDING_APPROVAL → APPROVED → SCHEDULED/ACTIVE → SUPERSEDED/ROLLED_BACK`

Konfigurasi gagal validasi tidak dapat diaktifkan. Perubahan policy harus atomik; sistem tidak boleh berada dalam keadaan setengah aktif.

### 10.6 Contoh

SOP: “Pembelian sampai Rp5 juta disetujui kepala departemen, di atas Rp5 juta sampai Rp25 juta oleh manajer, lebih dari Rp25 juta oleh direktur. Semua pembelian wajib memiliki satu penawaran supplier.”

AI membuat draft:
- threshold bands;
- approver roles;
- required attachment count;
- effective date;
- source citation;
- unresolved ambiguities.

Validator memastikan tidak ada celah nominal, overlap, role kosong, atau jalur approval yang buntu. Admin menyetujui sebelum berlaku.

### 10.7 Generative UI yang terkendali

AI tidak menghasilkan HTML/JavaScript bebas. AI memilih komponen dari katalog UI yang sudah diuji:
- KPI card;
- table;
- chart;
- filter;
- date range;
- approved metric;
- drill-down link;
- action card yang memanggil API resmi.

Setiap UI schema divalidasi, permission-aware, dan tidak dapat menambahkan tindakan yang tidak terdaftar.

## 11. Business intelligence dan reporting

### 11.1 Prinsip

- Metric definitions terpusat dan diberi versi.
- Angka resmi dihitung oleh query/service yang teruji.
- LLM menjelaskan, merangkum, dan membantu eksplorasi.
- Setiap laporan menyimpan filter, periode, waktu refresh, dan sumber.
- Laporan keuangan resmi harus mengikuti definisi akuntansi yang disahkan.

### 11.2 Dashboard manajemen

Ringkasan sesuai modul aktif:
- revenue dan sales trend;
- gross margin jika cost basis tervalidasi;
- cash/bank position;
- AR/AP aging;
- purchase commitments;
- inventory value dan stock alerts;
- order fulfillment;
- operational exceptions;
- AI business insight dengan evidence links.

### 11.3 AI business insight

Insight dapat berupa:
- tren naik/turun;
- outlier;
- keterlambatan;
- stok berisiko;
- supplier price variance;
- customer concentration;
- perubahan margin;
- data quality issues.

Insight bukan kebenaran final. Sistem menampilkan dasar perhitungan, pembanding, periode, dan confidence/limitation.

---

# BAGIAN D — HYBRID AI SMART OFFICE INFRASTRUCTURE

## 12. Deployment model

### 12.1 Pilihan deployment

1. **Customer Server/VM:** pelanggan menyediakan server/virtual machine; KERJAI memasang software.
2. **KERJAI Smart Office Box:** appliance preconfigured berbasis mini PC/workstation yang sesuai hasil benchmark.
3. **Dedicated Enterprise Deployment:** server dedicated, cluster, private cloud, atau hybrid sesuai kebutuhan.
4. **Managed Hybrid:** infrastruktur lokal ditambah layanan cloud AI, monitoring, update, dan support.

Fitur produk inti harus konsisten lintas deployment. Perbedaan kapasitas dan availability dinyatakan per paket.

### 12.2 Logical architecture

- Web/mobile client.
- API gateway dan identity.
- ERP application services.
- Transaction database.
- Reporting/analytics read models.
- Document/object storage.
- Search/vector index.
- AI Gateway dan model runtime.
- Configuration Registry dan Policy Engine.
- Integration Gateway.
- Audit/observability.
- Backup/restore.
- License/update control plane.

### 12.3 Local vs cloud responsibilities

| Kemampuan | Lokal | Cloud opsional |
|---|---|---|
| ERP transactions | Ya, untuk deployment on-prem | Tidak wajib |
| Database utama | Ya pada on-prem | Bergantung deployment |
| Authentication/authorization | Lokal atau federated | IdP eksternal opsional |
| Basic search | Ya | Tidak wajib |
| RAG internal | Ya jika resource cukup | Model cloud hanya sesuai policy |
| AI reasoning | Model lokal sesuai kapasitas | Model lebih besar bila diizinkan |
| OCR | Lokal atau cloud sesuai kualitas | Eskalasi opsional |
| Backup | Lokal dan/atau offsite terenkripsi | Offsite opsional |
| License/update | Cached entitlement + grace period | Control plane untuk sinkronisasi |

### 12.4 Offline behavior

Jangan menjanjikan semua fitur berjalan sempurna tanpa internet.

- Transaksi lokal tetap tersedia jika deployment dan jaringan lokal sehat.
- AI lokal berjalan sesuai model dan resource yang tersedia.
- Cloud AI, update, sinkronisasi eksternal, dan layanan pihak ketiga dapat tertunda.
- Job cloud-dependent masuk antrean dengan status terlihat.
- Sinkronisasi setelah online harus idempotent dan mencegah duplikasi.

## 13. Smart Office Box

### 13.1 Posisi produk

KERJAI Smart Office Box adalah appliance deployment yang menyederhanakan instalasi, bukan syarat untuk memakai KERJAI.

### 13.2 Kelas deployment

| Kelas | Target | Catatan |
|---|---|---|
| Essential | UMKM dan beban ringan | ERP + database + AI cloud hybrid; local AI ringan jika benchmark lulus |
| Professional | Perusahaan berkembang | RAM/CPU lebih tinggi; local inference sesuai workload teruji |
| Enterprise | Multi-site/critical workload | Server/GPU/cluster sesuai sizing; bukan harus ThinkCentre |

### 13.3 Sizing

Spesifikasi final tidak boleh ditetapkan hanya dari jumlah karyawan. Sizing menggunakan:
- concurrent users;
- transaksi per menit;
- ukuran database dan dokumen;
- jumlah dokumen yang diindeks;
- ukuran model dan context;
- token/second dan latency target;
- kebutuhan retention;
- backup window;
- RPO/RTO;
- availability requirement.

ThinkCentre Tiny dapat sesuai untuk beberapa deployment, tetapi tidak otomatis cocok untuk LLM besar, banyak concurrent inference, atau database kritikal tanpa validasi. CPU, RAM, storage endurance, GPU/NPU, thermal, network, warranty, dan upgrade path harus diuji.

### 13.4 Appliance security

- Golden image tidak boleh berisi credential pelanggan.
- Setiap instalasi menghasilkan unique instance identity.
- Secrets diinjeksi saat provisioning.
- Secure boot/firmware policy diterapkan jika didukung perangkat.
- Disk encryption dan backup encryption.
- Update bertanda tangan dan rollback.
- Remote support melalui akses sementara, disetujui, dan diaudit.
- Customer memiliki prosedur pemulihan dan ekspor data.

## 14. Control plane

Control plane mengelola:
- license entitlement;
- update metadata dan signed packages;
- AI usage metering;
- cloud gateway policy;
- fleet health;
- customer/workspace registry;
- support case metadata.

Kegagalan control plane tidak boleh menghentikan transaksi lokal yang sudah berlisensi. Gunakan signed license token, masa berlaku/grace period, dan kebijakan offline yang jelas. Control plane tidak boleh menyimpan isi transaksi pelanggan kecuali diperlukan, diizinkan, dan dijelaskan.

---

# BAGIAN E — DATA, KEAMANAN, DAN KEPATUHAN

## 15. Data architecture

### 15.1 Canonical data model

Entitas inti lintas modul:
- tenant/workspace;
- company/legal entity;
- branch;
- user/role/permission;
- item/product/service;
- customer;
- supplier;
- warehouse/location;
- unit of measure;
- tax code;
- currency;
- document;
- transaction header/line;
- approval;
- journal entry;
- stock ledger;
- payment/receipt;
- policy/configuration version;
- audit event.

Setiap transaksi harus memiliki ID, workspace/company scope, status, timestamps, actor, source, dan referensi silang yang diperlukan.

### 15.2 Data integrity

- Uang disimpan sebagai decimal fixed precision, bukan floating point.
- Quantity dan unit conversion memakai precision yang ditentukan domain.
- Nomor dokumen memiliki uniqueness scope yang jelas.
- Transaksi posting menggunakan database transaction dan idempotency key.
- Stock ledger dan journal ledger tidak diedit langsung setelah posting; koreksi melalui reversal/adjustment resmi.
- Periode yang ditutup dikunci sesuai policy.
- Reconciliation diperlukan untuk memastikan subledger dan GL seimbang.

## 16. Security model

### 16.1 Baseline controls

- RBAC dan permission checks pada server.
- Document-level access control.
- Tenant/workspace isolation.
- TLS in transit.
- Encryption at rest untuk database, file, backup, dan secrets sesuai deployment.
- Secrets manager atau mekanisme secret injection.
- Audit log append-only/tamper-evident.
- Session security, MFA untuk role sensitif, rate limiting.
- Backup terenkripsi dan restore drill.
- Patch management dan vulnerability handling.
- Secure remote support.
- Retention dan deletion policy.

### 16.2 AI-specific security

- Permission filtering dilakukan sebelum dokumen masuk ke retrieval context.
- Prompt injection dari dokumen dianggap untrusted input.
- Tool allowlist dan schema validation.
- AI tidak dapat memanggil tool tanpa authorization server-side.
- Data sensitif tidak dikirim ke cloud tanpa policy dan masking.
- Model/provider logging ditinjau agar data tidak digunakan di luar kesepakatan.
- Semua AI actions memiliki actor, model/provider, input reference, output, dan outcome log sesuai kebijakan privasi.
- Output AI tidak dipercaya sebagai instruksi sistem.

### 16.3 Data classification

| Kelas | Contoh | Perlakuan |
|---|---|---|
| Public | Brosur publik | Dapat digunakan sesuai policy |
| Internal | SOP umum internal | RAG internal; cloud sesuai konfigurasi |
| Confidential | Harga supplier, data pelanggan | Retrieval terbatas; masking dan approval sebelum cloud |
| Restricted | Payroll, rekening, data identitas sensitif | Default local-only atau deny cloud; akses sangat terbatas |

## 17. Reliability, backup, dan disaster recovery

Setiap paket harus menentukan:
- backup frequency;
- retention;
- offsite copy;
- encryption;
- restore test cadence;
- RPO;
- RTO;
- owner tanggung jawab backup;
- prosedur saat storage failure.

Jangan memasarkan high availability sebelum arsitektur redundansi dan failover benar-benar disediakan. Mini PC tunggal tetap memiliki single point of failure.

---

# BAGIAN F — MODEL BISNIS DAN KOMPETITIF

## 18. Positioning kompetitif

KERJAI bersaing dengan ERP mapan seperti SAP Business One, Odoo, Oracle NetSuite, ERPNext, dan solusi lokal. Pemain tersebut memiliki keunggulan pada kematangan modul, ekosistem, partner, dan pengalaman implementasi. KERJAI tidak boleh mengklaim mereka tidak memiliki AI, on-premises, atau hybrid capability.

Diferensiasi yang ingin dibangun:
1. ERP + AI + local Smart Office infrastructure sebagai satu penawaran.
2. AI-adaptive configuration yang mengubah SOP menjadi draft policy tervalidasi.
3. Grounded AI yang terhubung dengan transaksi dan sumber data.
4. Deployment fleksibel pada server klien atau appliance.
5. Implementasi modular dan terstandardisasi untuk perusahaan berkembang.
6. Pengalaman AI lintas modul yang menghormati permission.
7. Managed hybrid AI service dan dukungan lokal.

Diferensiasi ini harus dibuktikan melalui demo dan KPI, bukan hanya materi pemasaran.

## 19. Model pendapatan

1. ERP subscription/license per workspace/company dan tier modul.
2. Implementation and onboarding fee.
3. Maintenance/support plan.
4. Smart Office Box hardware margin atau procurement fee.
5. AI cloud credits/top-up berdasarkan penggunaan.
6. Managed infrastructure/backup/monitoring.
7. Enterprise integration dan professional services yang terdefinisi.

Hindari mengenakan biaya utama per PC. Model lisensi dapat menggabungkan jumlah pengguna aktif, entitas, modul, kapasitas, dan tingkat support secara transparan.

### 19.1 Payment discipline

- Hardware dibayar penuh sebelum pemesanan.
- Implementasi dapat memakai DP dan milestone acceptance.
- Subscription dibayar bulanan/tahunan di muka sesuai kontrak.
- Cloud AI usage dimeter dan dapat dibatasi.
- Tidak menyimpan stok hardware besar sebelum demand terbukti.

## 20. Paket produk

| Paket | Target | Cakupan |
|---|---|---|
| KERJAI Software | Pelanggan punya server | ERP modules sesuai tier, support, AI options |
| KERJAI Smart Office Essential | UMKM | Appliance teruji + ERP core + hybrid AI |
| KERJAI Smart Office Business | Growing SME | Modul distribusi lengkap, AI reporting, integration |
| KERJAI Enterprise | Corporate | Dedicated deployment, advanced security, SSO, SLA, HA/DR options |

Paket adalah bundling deployment dan layanan; bukan fork kode.

---

# BAGIAN G — ROADMAP, VALIDASI, DAN GOVERNANCE

## 21. Roadmap

### Phase 0 — Product foundation

- Finalisasi canonical data model.
- Identity, workspace, RBAC, audit.
- Configuration registry.
- Document storage.
- CI/CD, test strategy, backup/restore.
- Prototype deployment on client-owned VM.

Exit criteria: tenant isolation, permissions, audit, backup restore, dan deployment repeatable lulus.

### Phase 1 — Distribution ERP MVP

- Master data.
- Purchasing dan goods receipt.
- Inventory ledger.
- Sales order dan delivery.
- Sales invoice dan AR.
- Supplier invoice dan AP.
- Cash/bank basic.
- Approval.
- Dashboard dan standard reports.

Exit criteria: satu siklus pembelian-ke-stok dan pesanan-ke-penerimaan pembayaran berjalan end-to-end; rekonsiliasi data lulus; pilot menggunakan transaksi nyata.

### Phase 2 — AI Intelligence

- AI Assistant read-only.
- Metric catalog dan report copilot.
- RAG dokumen dengan ACL.
- Document extraction.
- AI anomaly/insight.
- Local/cloud routing dan usage metering.

Exit criteria: jawaban memiliki evidence; angka konsisten dengan laporan; permission leakage test lulus; cost/latency benchmark tersedia.

### Phase 3 — Adaptive Governance

- SOP ingestion.
- Schema-driven configuration.
- Policy validator.
- Simulation/dry-run.
- Approval/versioning/rollback.
- Generative UI dari component registry.

Exit criteria: perubahan policy dapat diuji, disetujui, diterbitkan, dilacak, dan di-rollback tanpa mengubah kode inti.

### Phase 4 — Enterprise and vertical expansion

- Multi-company, multi-branch.
- SSO/AD/LDAP.
- Advanced accounting.
- HR/payroll.
- Manufacturing/project modules sesuai validasi.
- HA/DR, SLA, advanced monitoring, external security review.

## 22. KPI

### Product and usage
- active workspaces;
- active users;
- transactions processed;
- percentage of workflows completed in KERJAI;
- report usage;
- AI query success and evidence coverage.

### Accuracy and reliability
- transaction validation failure rate;
- reconciliation exceptions;
- duplicate prevention precision/recall;
- AI answer groundedness sampling;
- permission leakage test result;
- backup restore success;
- uptime and incident rate.

### Business
- MRR/ARR;
- gross margin;
- CAC;
- churn/renewal;
- implementation hours per customer;
- support cost per workspace;
- cloud AI cost per workspace;
- appliance gross margin;
- time-to-first-value.

Target numerik ditetapkan setelah baseline pilot, bukan diasumsikan sebagai hasil.

## 23. Product governance

Setiap permintaan pelanggan diklasifikasikan:
1. Existing configuration.
2. New reusable configuration capability.
3. Core roadmap feature.
4. Connector/integration.
5. Customer-specific extension.
6. Rejected request.

Sebelum masuk core, usulan dinilai berdasarkan jumlah pelanggan terdampak, strategic fit, security, maintenance burden, testability, dan willingness to pay.

## 24. Prinsip klaim pemasaran

Dilarang mengklaim:
- AI tidak pernah salah;
- data 100% tidak pernah keluar jika cloud escalation aktif;
- seluruh fitur berjalan offline;
- kapasitas concurrent user tanpa benchmark;
- semua ERP competitor tidak punya AI/hybrid/on-prem;
- accounting/tax compliant tanpa review dan pengujian;
- penghematan persentase tertentu tanpa studi kasus terukur.

Klaim yang diperbolehkan:
- AI bekerja berdasarkan data yang diizinkan dan menampilkan sumber;
- transaksi diproses oleh deterministic business rules;
- deployment on-premises tersedia pada paket yang sesuai;
- cloud AI dapat dibatasi sesuai policy;
- sistem dapat tetap menjalankan fungsi lokal yang didukung saat internet terputus.

---

# BAGIAN H — KEPUTUSAN PRODUK YANG DIKUNCI

## 25. Product invariants

1. ERP Core adalah source of truth transaksi.
2. AI tidak memiliki direct write access ke production database.
3. AI tidak membuat angka keuangan atau stok tanpa data service.
4. Perhitungan transaksi kritis deterministik dan diuji.
5. Perubahan konfigurasi kritis melalui validate → simulate → approve → version → activate.
6. Setiap transaksi menyimpan policy/config version yang relevan.
7. Data retrieval selalu permission-filtered sebelum masuk ke model.
8. Satu core codebase; konfigurasi per workspace.
9. Appliance bukan satu-satunya deployment.
10. Tidak ada klaim performa tanpa benchmark.
11. Modul accounting harus melewati domain review dan reconciliation test.
12. Perubahan yang tidak dapat dilakukan dengan aman melalui konfigurasi memerlukan engineering review.

## 26. Change log

### v2.2 — 26 Desember 2026

- Mengubah arah dari workflow-first menjadi ERP-first, AI-powered.
- Menetapkan distribusi/perdagangan sebagai beachhead vertical.
- Menambahkan ERP Core domains: Finance, Sales, Purchasing, Inventory, Operations.
- Menambahkan AI Intelligence Layer lintas modul.
- Menambahkan AI-Adaptive Configuration & Governance Engine.
- Menetapkan deterministic transaction core dan no direct AI database write.
- Menetapkan schema-driven UI dan SOP-to-policy lifecycle.
- Memperjelas hybrid deployment, Smart Office Box, control plane, offline behavior.
- Memperkuat security, data integrity, audit, backup/restore.
- Menyusun ulang roadmap dan model pendapatan.

---

**KERJAI — One Core. One Standard. Multiple Businesses.**  
**Smart ERP. Hybrid AI. Your Own Smart Office.**
