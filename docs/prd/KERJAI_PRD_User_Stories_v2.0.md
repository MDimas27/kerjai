# KERJAI — Product Requirements Document (PRD) v2.0
## AI-Adaptive Smart ERP & Hybrid Smart Office Platform

| Atribut | Nilai |
|---|---|
| Dokumen | Product Requirements Document + User Stories |
| Versi | 2.0 |
| Tanggal | 26 Desember 2026 |
| Status | Draft baseline untuk review produk dan engineering |
| Parent | KERJAI Blueprint SSoT v2.2 |
| Produk | KERJAI AI-Adaptive Smart ERP |
| Target MVP | Distribution & Trading Core |
| Prinsip | Deterministic ERP Core, AI Intelligence, Adaptive Governance |

---

# 0. Cara Membaca PRD

Dokumen ini menjabarkan requirement yang dapat diuji. Setiap requirement memiliki:
- ID unik;
- prioritas;
- aktor;
- kondisi awal;
- alur utama;
- acceptance criteria;
- aturan bisnis;
- dependensi;
- non-goal bila diperlukan.

Prioritas:
- **P0:** wajib untuk MVP dan keamanan fondasi.
- **P1:** penting untuk pilot komersial atau fase berikutnya.
- **P2:** ekspansi setelah fondasi terbukti.
- **Later:** belum masuk komitmen delivery.

MoSCoW:
- Must: tanpa ini MVP tidak layak.
- Should: penting tetapi bisa menyusul jika ada mitigasi.
- Could: nilai tambah.
- Won't now: eksplisit di luar scope fase ini.

PRD ini adalah spesifikasi produk, bukan keputusan teknologi final. Database engine, framework, model AI, deployment orchestrator, dan vendor cloud ditetapkan dalam SAD/ADR.

# 1. Product Overview

## 1.1 Product statement

KERJAI adalah ERP terintegrasi untuk menjalankan transaksi distribusi/perdagangan, dilengkapi AI untuk analisis dan bantuan kerja, serta configuration governance untuk adaptasi kebijakan tanpa mengubah kode inti.

## 1.2 MVP outcomes

MVP harus membuktikan:
1. Pembelian sampai penerimaan barang tercatat dan menambah stok dengan benar.
2. Penjualan sampai pengiriman dan invoice tercatat dengan benar.
3. Piutang, utang, penerimaan, dan pembayaran dasar dapat ditelusuri.
4. Saldo stok dapat direkonsiliasi dari stock ledger.
5. Dashboard dan laporan berasal dari query/service resmi.
6. AI dapat menjawab pertanyaan atas data yang diizinkan dengan evidence.
7. Pengguna dapat mengonfigurasi role dan approval tanpa custom coding.
8. Instalasi pada server pelanggan dapat diulang dan dipulihkan dari backup.

## 1.3 Out of scope MVP

- Payroll dan HRIS penuh.
- Manufacturing/MRP.
- Advanced consolidation.
- Tax filing otomatis.
- AI posting journal secara mandiri.
- Generative UI bebas dengan HTML/JS arbitrary.
- Schema migration otomatis per tenant.
- Integrasi dua arah ke semua aplikasi eksternal.
- WhatsApp transaction bot.
- High availability tanpa infrastruktur yang mendukung.

# 2. Personas and Roles

| Persona | Tujuan | Hak/aktivitas utama |
|---|---|---|
| Owner/Director | Memantau bisnis dan mengambil keputusan | Dashboard, reports, approval, AI insight |
| Finance Manager | Mengendalikan AR/AP, kas/bank, jurnal | Finance views, reconciliation, posting sesuai otorisasi |
| Sales Admin | Mengelola customer, order, delivery, invoice | Sales operations |
| Purchasing Staff | Membuat PO dan mengelola supplier | Purchasing operations |
| Warehouse Staff | Menerima, memindahkan, dan mengeluarkan barang | Inventory operations |
| Operations Manager | Mengawasi pekerjaan lintas fungsi | Work inbox, approvals, operational reports |
| Company Admin | Mengatur user, role, master settings | Workspace configuration |
| Auditor | Memeriksa jejak transaksi dan perubahan | Read-only audit access |
| IT Admin | Mengelola deployment dan health | Infrastructure settings, backup, updates |
| AI Assistant | Membantu analisis berdasarkan izin | No independent user identity; inherits caller authorization |

AI Assistant bukan role yang memiliki privilege sendiri. Setiap permintaan AI harus berjalan dalam konteks identitas dan izin pengguna yang memintanya.

# 3. Global Product Rules

## 3.1 Identity and tenancy
- Semua request terikat pada tenant/workspace.
- User hanya dapat mengakses company/branch sesuai membership.
- Server memvalidasi permission pada setiap API; UI hiding bukan kontrol keamanan.
- Cross-tenant access harus gagal secara default.

## 3.2 Transaction rules
- Semua posting menggunakan service transaksi resmi.
- Monetary values memakai decimal fixed precision.
- Posted financial/inventory records tidak dihapus atau diedit langsung.
- Koreksi dilakukan dengan reversal/adjustment.
- Mutasi sensitif memiliki idempotency key.
- Status transition mengikuti state machine yang ditentukan.

## 3.3 AI rules
- No direct database write.
- No arbitrary SQL execution.
- No bypass of authorization.
- Numeric answers come from approved data services/metrics.
- AI output is labeled as fact, inference, or recommendation.
- AI must cite source records/documents where applicable.
- If evidence is insufficient, AI says so.
- Tool calls require schema validation and server-side authorization.

## 3.4 Configuration rules
- Configuration is schema-defined.
- AI-generated configuration is always draft.
- Critical config requires simulation and approval.
- Every activation creates immutable version metadata.
- Rollback is supported.
- Active policy changes do not silently rewrite historical transactions.

---

# 4. Functional Requirements

## 4.1 Foundation, Workspace, Identity

### FR-001 — Workspace and company setup
**Priority:** P0

Sebagai company admin, saya ingin membuat workspace dan mengatur entitas perusahaan agar data operasional setiap perusahaan terisolasi.

Acceptance criteria:
1. Workspace memiliki ID unik dan status aktif/nonaktif.
2. Company memiliki nama legal, display name, currency dasar, timezone, dan alamat opsional.
3. Setiap transaksi wajib menyimpan workspace/company scope.
4. User yang bukan anggota workspace menerima akses ditolak.
5. Workspace deletion tidak menghapus transaksi secara langsung; mengikuti retention/export process.

### FR-002 — User and role management
**Priority:** P0

Sebagai admin, saya ingin mengundang pengguna dan menetapkan role agar setiap orang hanya dapat melakukan pekerjaan sesuai tanggung jawabnya.

Acceptance criteria:
1. Admin dapat mengundang, mengaktifkan, menonaktifkan, dan mengunci user.
2. Role standar tersedia: Owner, Finance, Sales, Purchasing, Warehouse, Operations, Auditor, Admin.
3. Permission dipisahkan untuk view/create/update/submit/approve/post/export/admin.
4. Role assignment dicatat di audit.
5. Perubahan role berlaku pada request berikutnya atau setelah session refresh sesuai security policy.
6. Admin tidak dapat memberi privilege di luar kewenangannya sendiri jika delegated administration aktif.

### FR-003 — Authentication and session security
**Priority:** P0

Acceptance criteria:
1. Password disimpan menggunakan password hashing yang sesuai standar.
2. Session memiliki expiry dan revocation.
3. MFA diwajibkan atau dapat diwajibkan untuk role sensitif.
4. Login gagal dibatasi dengan rate limit.
5. Peristiwa login penting masuk audit/security log.
6. Tidak ada credential default bersama pada appliance.

### FR-004 — Master data
**Priority:** P0

Sebagai admin operasional, saya ingin mengelola master item, customer, supplier, unit, gudang, dan tax code agar transaksi memakai referensi konsisten.

Acceptance criteria:
1. Master data memiliki kode unik dalam scope yang ditentukan.
2. Data yang sudah dipakai transaksi tidak dihapus; dapat dinonaktifkan.
3. Perubahan field penting tercatat.
4. Import CSV memiliki preview, validasi, error per baris, dan idempotency.
5. Duplicate candidate ditandai sebelum commit.
6. Unit conversion hanya dapat memakai definisi yang valid.

## 4.2 Purchasing

### FR-010 — Purchase request
**Priority:** P1

Sebagai pemohon, saya ingin membuat permintaan pembelian agar kebutuhan barang tercatat sebelum dibuat PO.

Acceptance criteria:
1. Request berisi requester, department/branch, item/service, quantity, needed date, reason, dan attachment opsional.
2. Field wajib divalidasi server-side.
3. Status mengikuti Draft → Submitted → Approved/Rejected/Needs Revision → Converted/Closed.
4. Perubahan setelah submit memerlukan revisi yang tercatat.
5. Approval policy version disimpan.

### FR-011 — Supplier quotation comparison
**Priority:** P1

Sebagai purchasing staff, saya ingin membandingkan penawaran supplier agar keputusan pembelian memiliki dasar.

Acceptance criteria:
1. Sistem dapat mencatat lebih dari satu quotation untuk request/item.
2. Perbandingan menampilkan harga, currency, lead time, validity, terms, dan attachment.
3. AI boleh mengekstrak data quotation menjadi draft.
4. Nilai hasil ekstraksi harus dikonfirmasi pengguna sebelum menjadi data pembanding final.
5. Sistem tidak otomatis memilih supplier hanya berdasarkan rekomendasi AI.

### FR-012 — Purchase order
**Priority:** P0

Sebagai purchasing staff, saya ingin membuat PO berdasarkan supplier dan item yang disetujui agar komitmen pembelian tercatat.

Acceptance criteria:
1. PO memiliki nomor unik, supplier, tanggal, currency, lines, tax/discount sesuai konfigurasi, delivery address, payment terms, dan status.
2. PO melewati approval sesuai policy aktif.
3. PO yang sudah approved tidak diedit langsung; perubahan membuat revision atau amendment.
4. PO dapat diunduh/di-print.
5. PO memiliki remaining quantity dan received quantity.
6. Duplicate submission tidak menghasilkan PO ganda.

### FR-013 — Goods receipt
**Priority:** P0

Sebagai warehouse staff, saya ingin menerima barang terhadap PO agar kuantitas stok bertambah berdasarkan penerimaan aktual.

Acceptance criteria:
1. Goods receipt mereferensikan PO yang valid.
2. Sistem mendukung partial receipt.
3. Quantity received tidak boleh negatif.
4. Over-receipt mengikuti tolerance policy; default ditolak atau memerlukan approval.
5. Posting receipt menghasilkan stock ledger event.
6. Receipt yang sudah posted tidak dapat diedit; koreksi menggunakan return/adjustment.
7. Sistem menyimpan user, waktu, warehouse, item, quantity, unit, dan referensi PO.

### FR-014 — Supplier invoice and AP
**Priority:** P1

Sebagai finance staff, saya ingin mencatat invoice supplier dan mencocokkannya dengan PO/receipt agar utang dapat dipantau.

Acceptance criteria:
1. Invoice memiliki supplier, invoice number, invoice date, due date, currency, total, tax, attachment.
2. Duplicate detection menggunakan supplier + document number + amount dan aturan tambahan yang dapat dikonfigurasi.
3. Matching menampilkan PO/receipt/invoice variance.
4. Variance melebihi tolerance memerlukan review.
5. AP balance berasal dari posted supplier invoice dan payment/credit events.
6. AI extraction selalu berstatus draft sampai diverifikasi.

## 4.3 Inventory

### FR-020 — Item and warehouse
**Priority:** P0

Acceptance criteria:
1. Item memiliki SKU/code, name, base UOM, item type, active status, dan optional category.
2. Warehouse memiliki code, name, branch, active status.
3. Item/warehouse yang sudah direferensikan transaksi tidak dihapus.
4. Access dapat dibatasi per warehouse.

### FR-021 — Stock ledger
**Priority:** P0

Sebagai warehouse manager, saya ingin seluruh perubahan stok tercatat sebagai ledger agar saldo dapat ditelusuri.

Acceptance criteria:
1. Stock movements berasal dari receipt, delivery, transfer, adjustment, return, atau opening balance.
2. Setiap event memiliki reference document, actor, timestamp, warehouse, item, quantity, and movement type.
3. Posted movement immutable; koreksi menggunakan reversal/adjustment.
4. Saldo on-hand dihitung dari ledger atau materialized balance yang dapat direkonsiliasi.
5. Negative stock ditolak secara default; pengecualian harus policy-gated dan diaudit.
6. Concurrent movements tidak boleh menyebabkan lost update.

### FR-022 — Warehouse transfer
**Priority:** P1

Acceptance criteria:
1. Transfer memiliki source warehouse, destination warehouse, lines, quantity, and status.
2. Transfer dapat menggunakan status In Transit bila model operasi mengharuskan.
3. Quantity source dan destination diperbarui melalui event yang seimbang.
4. Transfer tidak boleh memindahkan item yang tidak tersedia kecuali policy eksplisit.
5. Semua perubahan masuk audit.

### FR-023 — Stock count and adjustment
**Priority:** P1

Acceptance criteria:
1. User membuat stock count berdasarkan warehouse dan item scope.
2. Count dapat membekukan snapshot sistem pada waktu tertentu.
3. Selisih ditampilkan sebelum adjustment.
4. Adjustment membutuhkan reason dan approval sesuai threshold.
5. Posting menghasilkan ledger event; count record tetap tersimpan.

### FR-024 — Reorder and stock alert
**Priority:** P1

Acceptance criteria:
1. Reorder point dapat ditetapkan per item/warehouse.
2. Alert menghitung berdasarkan saldo yang tervalidasi.
3. AI boleh memberi penjelasan atau rekomendasi berdasarkan usage history.
4. Prediksi AI tidak mengubah stok atau membuat PO otomatis.
5. Data yang tidak cukup menghasilkan status “insufficient history”.

## 4.4 Sales

### FR-030 — Customer management
**Priority:** P0

Acceptance criteria:
1. Customer memiliki code, name, billing/shipping address, contact, payment terms, tax profile, credit limit opsional.
2. Customer dapat dinonaktifkan tanpa menghapus histori.
3. Perubahan credit limit dan payment terms diaudit.
4. Data sensitif customer dibatasi oleh permission.

### FR-031 — Quotation
**Priority:** P1

Acceptance criteria:
1. Quotation memiliki expiry date, lines, price, discount, tax, terms, and status.
2. Price list/discount policy diterapkan deterministik.
3. Diskon di luar threshold memerlukan approval.
4. AI dapat membantu membuat draft narasi atau ringkasan, bukan mengarang harga.
5. Approved quotation dapat dikonversi menjadi sales order.

### FR-032 — Sales order
**Priority:** P0

Sebagai sales admin, saya ingin membuat sales order agar permintaan customer tercatat dan dapat dipenuhi gudang.

Acceptance criteria:
1. SO memiliki customer, order date, requested delivery, lines, price, tax, discount, currency, and status.
2. Credit hold dan pricing policy dijalankan oleh rule engine.
3. SO tidak dapat mengalokasikan stok melebihi ketersediaan kecuali backorder policy diaktifkan.
4. Approval threshold diterapkan.
5. Perubahan SO setelah approval membuat revision/event.
6. Semua line dapat ditelusuri ke delivery dan invoice.

### FR-033 — Delivery and stock issue
**Priority:** P0

Acceptance criteria:
1. Delivery mereferensikan SO.
2. Partial delivery didukung.
3. Stock issue dibuat hanya setelah validasi availability.
4. Delivery note dapat dicetak.
5. Posted delivery immutable.
6. Return/correction melalui proses terpisah.

### FR-034 — Sales invoice and AR
**Priority:** P0

Acceptance criteria:
1. Invoice dibuat dari SO/delivery sesuai policy.
2. Nomor invoice unik.
3. Due date dihitung berdasarkan payment terms.
4. Posting invoice menghasilkan AR event dan journal mapping sesuai finance configuration yang telah disahkan.
5. Invoice yang sudah posted tidak dapat diedit langsung.
6. Credit note/reversal digunakan untuk koreksi.
7. AR aging dihitung dari invoice, receipt, credit note, dan allocation yang posted.

### FR-035 — Customer receipt
**Priority:** P1

Acceptance criteria:
1. Receipt mereferensikan customer dan bank/cash account.
2. Receipt dapat dialokasikan ke satu atau beberapa invoice.
3. Unallocated receipt ditampilkan terpisah.
4. Over-allocation ditolak.
5. Reversal dicatat sebagai event baru.

## 4.5 Finance and Accounting

### FR-040 — Cash and bank accounts
**Priority:** P0

Acceptance criteria:
1. Account memiliki code, name, currency, account type, opening balance, and active status.
2. Opening balance hanya dapat dimasukkan melalui setup/wizard yang diaudit.
3. Cash/bank transactions memiliki source reference dan status.
4. Saldo dihitung dari posted entries.
5. Manual adjustment memerlukan permission dan reason.

### FR-041 — Accounts receivable
**Priority:** P0

Acceptance criteria:
1. AR berasal dari posted invoice/credit note/receipt allocations.
2. Aging bucket dapat dikonfigurasi (misalnya current, 1–30, 31–60, 61–90, >90 hari).
3. Aging memakai due date dan as-of date yang jelas.
4. Report menampilkan invoice-level drill-down.
5. AI hanya merangkum hasil query resmi.

### FR-042 — Accounts payable
**Priority:** P0

Acceptance criteria:
1. AP berasal dari posted supplier invoice/debit-credit/payment allocations.
2. Aging dapat ditelusuri per supplier dan invoice.
3. Payment allocation tidak boleh melebihi outstanding amount.
4. Due date dan as-of date ditampilkan.
5. AI tidak boleh mengubah nilai AP.

### FR-043 — General ledger foundation
**Priority:** P1 — release only after accounting review

Acceptance criteria:
1. Setiap posted journal memiliki total debit = total credit dalam currency/base currency sesuai design.
2. Journal lines memiliki account, amount, debit/credit side, dimensions, source reference, and posting date.
3. Closed period menolak posting kecuali reopen dengan permission khusus dan audit.
4. Posted journal immutable; koreksi via reversal.
5. Subledger-to-GL reconciliation tersedia.
6. Financial statements menggunakan account mapping yang tervalidasi.
7. Tidak boleh mengklaim accounting module lengkap sebelum test pack dan review akuntansi lulus.

### FR-044 — Financial period close
**Priority:** P2

Acceptance criteria:
1. Period close checklist menampilkan outstanding items.
2. Close mengunci posting sesuai policy.
3. Reopen membutuhkan elevated permission dan reason.
4. Semua aksi close/reopen diaudit.

## 4.6 Dashboard and Reporting

### FR-050 — Executive dashboard
**Priority:** P0

Sebagai owner, saya ingin melihat kondisi perusahaan pada satu dashboard agar dapat mengambil keputusan tanpa meminta rekap manual.

Acceptance criteria:
1. Dashboard menampilkan hanya KPI dari modul aktif dan data valid.
2. Setiap KPI memiliki definisi, period, as-of time, currency, dan drill-down.
3. KPI tanpa data menampilkan “belum tersedia”, bukan nol palsu.
4. User hanya melihat KPI dan records sesuai permission.
5. Filter branch, date range, company, and dimensions diterapkan konsisten.
6. Dashboard dapat menampilkan data freshness.
7. Tidak ada angka yang dihasilkan hanya dari teks LLM.

KPI awal:
- sales revenue;
- purchase value;
- cash/bank balance;
- AR outstanding and aging;
- AP outstanding and aging;
- stock on hand/value bila valuation telah tervalidasi;
- open sales orders;
- pending purchase orders;
- delivery fulfillment;
- operational exceptions.

### FR-051 — Standard reports
**Priority:** P0

Acceptance criteria:
1. Reports memakai metric/query registry yang disetujui.
2. Filter dan as-of date ditampilkan.
3. Export mengikuti permission.
4. Export memiliki generated timestamp dan filter context.
5. Laporan keuangan memiliki status “draft/official” sesuai kelengkapan accounting controls.

### FR-052 — Natural language report request
**Priority:** P1

Sebagai manajer, saya ingin meminta laporan dengan bahasa natural agar tidak perlu merancang filter secara manual.

Acceptance criteria:
1. AI memetakan permintaan ke approved metric catalog.
2. AI menampilkan interpretasi filter sebelum menjalankan query bila ambigu.
3. Query dijalankan oleh report service, bukan SQL bebas dari LLM.
4. Hasil menampilkan filter, periode, metric definitions, and source.
5. AI menyatakan jika metrik tidak tersedia.
6. User dapat menyimpan report view jika memiliki permission.

## 4.7 AI Assistant and Intelligence

### FR-060 — AI Assistant entry point
**Priority:** P0

Acceptance criteria:
1. AI Assistant tersedia dari navigasi utama dan context panel modul.
2. Pertanyaan berjalan dengan identity dan permission pengguna.
3. Assistant dapat membedakan pertanyaan dokumen, data transaksi, dan pengetahuan umum.
4. Pertanyaan data transaksi diarahkan ke approved data tools.
5. Assistant menampilkan status local/cloud processing sesuai policy jika relevan.
6. Assistant tidak menampilkan data di luar scope.

### FR-061 — Grounded ERP Q&A
**Priority:** P0

Sebagai owner, saya ingin bertanya tentang kondisi bisnis dan mendapatkan jawaban berdasarkan transaksi aktual agar tidak bergantung pada tebakan AI.

Acceptance criteria:
1. Jawaban angka berasal dari approved metrics/data services.
2. Jawaban menyertakan periode, filter, waktu data, dan source/drill-down.
3. Jika data tidak cukup, AI menyatakan keterbatasan.
4. Jika pertanyaan ambigu, AI meminta klarifikasi yang spesifik.
5. Output membedakan observed facts, interpretation, and recommendation.
6. AI tidak boleh membuat angka yang tidak ditemukan pada source result.
7. Regression tests memeriksa jawaban terhadap golden dataset.

Contoh:
- “Berapa piutang lewat jatuh tempo per hari ini?”
- “Produk mana yang paling banyak terjual bulan ini?”
- “PO mana yang belum diterima penuh?”
- “Bandingkan penjualan bulan ini dengan bulan lalu.”

### FR-062 — Document extraction
**Priority:** P1

Acceptance criteria:
1. Upload PDF/JPG/PNG.
2. AI mengekstrak field sesuai document schema.
3. Setiap field memiliki confidence/uncertainty indicator bila tersedia.
4. Hasil ekstraksi berstatus draft.
5. User dapat mengoreksi field sebelum commit.
6. Duplicate detection memunculkan warning, bukan auto-delete.
7. Original file dan extracted values dapat ditelusuri.
8. Ekstraksi tidak otomatis mem-posting invoice/journal/stock movement.

### FR-063 — RAG knowledge assistant
**Priority:** P1

Acceptance criteria:
1. Dokumen memiliki classification, owner, department, and ACL.
2. ACL diterapkan sebelum retrieval result masuk ke prompt.
3. Jawaban mengutip dokumen/halaman/chunk yang relevan.
4. Jika tidak ada evidence, AI menyatakan tidak menemukan dasar.
5. Prompt injection di dokumen tidak dapat mengubah system policy/tool permission.
6. Dokumen yang dihapus/aksesnya dicabut dikeluarkan dari index sesuai SLA.

### FR-064 — Business insight and anomaly detection
**Priority:** P1

Acceptance criteria:
1. Anomaly rules menggunakan data service/metric yang disetujui.
2. AI dapat menjelaskan mengapa item ditandai dan pembandingnya.
3. Alert mencantumkan sumber, periode, threshold, and severity.
4. False positive dapat ditandai untuk tuning.
5. AI tidak mengeksekusi tindakan bisnis secara otomatis.
6. Insight tidak menyatakan sebab-akibat jika hanya menunjukkan korelasi.

## 4.8 Adaptive Configuration & Governance

### FR-070 — Configuration registry
**Priority:** P0

Sebagai admin, saya ingin konfigurasi workspace tersimpan terstruktur dan berversi agar perubahan tidak memerlukan modifikasi kode.

Acceptance criteria:
1. Registry hanya menerima schema yang terdaftar.
2. Setiap config memiliki owner, scope, version, status, created_by, approved_by, effective_at.
3. Config invalid tidak dapat aktif.
4. Config lama tetap dapat dilihat.
5. Rollback menghasilkan version event baru dan tidak menghapus sejarah.

### FR-071 — SOP ingestion and extraction
**Priority:** P1

Acceptance criteria:
1. Admin dapat upload PDF/DOCX/TXT yang diizinkan.
2. Sistem mencatat document version dan classification.
3. AI mengidentifikasi candidate rules dengan citation ke sumber.
4. Ambiguitas ditandai sebagai unresolved; AI tidak mengarang nilai yang hilang.
5. User dapat mengedit draft hasil ekstraksi.
6. SOP extraction tidak mengubah active policy.

### FR-072 — AI configuration draft builder
**Priority:** P1

Acceptance criteria:
1. AI hanya menghasilkan JSON yang cocok dengan schema registry.
2. Setiap field penting menyertakan source reference atau alasan.
3. Nilai yang tidak diketahui dibiarkan unresolved, bukan diisi tebakan.
4. Draft menampilkan diff terhadap konfigurasi aktif.
5. Draft tidak dapat diaktifkan langsung oleh model.
6. Prompt injection dalam SOP tidak dapat menambah privilege atau mengubah schema.

### FR-073 — Policy validation
**Priority:** P0 for approval policies; P1 for SOP-driven builder

Acceptance criteria:
1. Validator memeriksa schema, required fields, ranges, overlaps, gaps, role existence, route completeness, and permission invariants.
2. Conflict menghasilkan error/warning dengan lokasi yang jelas.
3. Validator bersifat deterministic.
4. Validator memiliki automated tests.
5. Config dengan critical error tidak dapat disimulasikan sebagai ready-to-activate.

### FR-074 — Policy simulation and dry-run
**Priority:** P1

Acceptance criteria:
1. Admin dapat menguji draft terhadap synthetic/historical test cases yang diizinkan.
2. Simulation tidak mengubah production data.
3. Hasil menampilkan matched rule, expected approver, and exception.
4. Test cases dan result disimpan.
5. Policy baru tidak dapat diaktifkan bila critical scenarios gagal.

### FR-075 — Approval, versioning, activation, rollback
**Priority:** P0 for critical config

Acceptance criteria:
1. Critical config memerlukan approver berbeda dari pembuat jika segregation-of-duties policy aktif.
2. Activation memakai effective date.
3. Activation bersifat atomic.
4. Transaksi baru menggunakan policy version aktif.
5. Transaksi historis tetap menyimpan versi sebelumnya.
6. Rollback tidak menghapus history.
7. Semua event masuk audit.

### FR-076 — Schema-driven UI and saved views
**Priority:** P1

Acceptance criteria:
1. UI hanya menggunakan component registry.
2. Widget hanya mengakses approved data source/metric.
3. Action card hanya memanggil registered API action.
4. Permission diperiksa pada backend.
5. Schema UI divalidasi sebelum publish.
6. User dapat menyimpan view sesuai role.
7. Invalid UI schema tidak menggantikan view aktif.

### FR-077 — Custom fields and metadata
**Priority:** P1

Acceptance criteria:
1. Admin dapat menambahkan metadata dari tipe yang diizinkan: text, number, date, enum, boolean.
2. Custom field memiliki scope entity dan permission.
3. Custom field tidak mengubah core financial invariants.
4. Field yang sudah berisi data tidak dapat dihapus tanpa migration/deprecation flow.
5. Metadata dapat dipakai pada approved reports jika diindeks secara aman.

## 4.9 Workflow, Approval, Notification

### FR-080 — Approval engine
**Priority:** P0

Acceptance criteria:
1. Approval matrix mendukung threshold, role, department, branch, and transaction type.
2. Rule precedence jelas dan tidak tumpang tindih.
3. Tidak ada approval route yang buntu.
4. Approver tidak dapat menyetujui permintaan sendiri jika segregation-of-duties aktif.
5. Decision menyimpan actor, timestamp, comment, policy version, and evidence.
6. Rejected/returned requests memiliki reason.
7. Auto-approval hanya boleh untuk kasus low-risk yang secara eksplisit diizinkan policy dan tidak melanggar aturan hukum/keuangan.

### FR-081 — Work inbox
**Priority:** P0

Acceptance criteria:
1. User melihat pekerjaan sesuai assignment/permission.
2. Filter status, due date, module, and owner tersedia.
3. Status change mengikuti state machine.
4. SLA breach menghasilkan event.
5. Work inbox tidak menggantikan modul transaksi; transaksi tetap menjadi record of truth.

### FR-082 — Notification center
**Priority:** P1

Acceptance criteria:
1. Notifikasi dibuat dari event terdaftar.
2. Delivery status dicatat.
3. Duplicate notifications dicegah dengan idempotency key.
4. User dapat mengatur preference non-critical.
5. Critical security/approval notices tidak dapat dimatikan oleh user biasa.
6. External messaging channel adalah adapter opsional dan tidak menjadi dependency transaksi.

## 4.10 Documents and Integration

### FR-090 — Document management
**Priority:** P0

Acceptance criteria:
1. Upload, metadata, version, classification, and access control.
2. File checksum dan file type validation.
3. Malware scanning bila tersedia dalam deployment.
4. Attachment dapat ditautkan ke transaksi.
5. Delete mengikuti retention/legal hold policy.
6. Audit download/view untuk dokumen restricted.

### FR-091 — CSV import/export
**Priority:** P0

Acceptance criteria:
1. Template dan field mapping jelas.
2. Preview sebelum commit.
3. Per-row validation.
4. Duplicate detection dan idempotency.
5. Error report dapat diunduh.
6. Import tidak mengubah data sampai pengguna mengonfirmasi commit.

### FR-092 — Integration gateway
**Priority:** P1

Acceptance criteria:
1. Konektor menggunakan credential terpisah dan least privilege.
2. Mapping source fields ke canonical fields tersimpan dan berversi.
3. Sync job idempotent.
4. Conflict dan retry terlihat.
5. External system outage tidak merusak data ERP.
6. Semua integrasi dicatat di audit/monitoring.

## 4.11 Audit, Health, Backup, Licensing

### FR-100 — Audit trail
**Priority:** P0

Acceptance criteria:
1. Catat create/update/submit/approve/reject/post/reverse/export/config change/login/security events.
2. Record memuat actor, action, entity, entity ID, timestamp, before/after summary, reason, request ID, and source.
3. User biasa tidak dapat menghapus audit.
4. Audit dapat dicari oleh role berwenang.
5. Sensitive fields dimasking pada tampilan audit.

### FR-101 — System health
**Priority:** P0

Acceptance criteria:
1. Health page menampilkan database, storage, queue, AI runtime, cloud connection, backup, license, and version status.
2. Health status membedakan degraded dari down.
3. Diagnostic export tidak menyertakan secrets.
4. Alert critical diteruskan ke admin.

### FR-102 — Backup and restore
**Priority:** P0

Acceptance criteria:
1. Backup terjadwal dan dienkripsi.
2. Admin dapat melihat waktu backup terakhir dan status.
3. Restore diuji pada environment terisolasi.
4. Restore drill mencatat durasi dan hasil.
5. Dokumen, database, config registry, dan encryption key recovery direncanakan.
6. Backup tidak dianggap berhasil sampai verification lulus.

### FR-103 — License and entitlement
**Priority:** P1

Acceptance criteria:
1. License mengikat workspace/instance dan tier.
2. Entitlement mencakup module, user limit, storage/usage limit, support tier, and expiry.
3. Offline license token memiliki expiry dan grace period.
4. Control plane outage tidak langsung menghentikan transaksi lokal.
5. License renewal/replacement instance memiliki proses transfer yang diaudit.
6. AI credits dimeter terpisah dari lisensi ERP.

---

# 5. User Stories and Acceptance Criteria

## Epic E01 — Executive Control Center

### US-001 — Melihat ringkasan kondisi bisnis
**As a** Owner/Director  
**I want** melihat ringkasan penjualan, pembelian, kas, piutang, utang, stok, dan exception  
**So that** saya mengetahui kondisi bisnis tanpa menunggu rekap manual.

Acceptance:
- KPI hanya tampil jika modul dan data sumber tersedia.
- Setiap KPI menampilkan periode/as-of time dan currency.
- Klik KPI membuka detail yang sama dengan sumber report.
- Nilai dashboard cocok dengan report service untuk filter yang sama.
- Data yang tidak tersedia ditampilkan “belum tersedia”.

### US-002 — Membandingkan periode
**As a** Owner  
**I want** membandingkan performa periode sekarang dan sebelumnya  
**So that** saya dapat melihat perubahan bisnis.

Acceptance:
- User memilih periode dan pembanding.
- Sistem menggunakan definisi metric yang sama.
- Perubahan absolut dan persentase dihitung deterministik.
- Periode tidak sebanding diberi peringatan.
- Drill-down tersedia.

### US-003 — Memantau exception
**As a** Manager  
**I want** melihat transaksi yang terlambat, tidak lengkap, atau melewati threshold  
**So that** saya dapat mengambil tindakan lebih cepat.

Acceptance:
- Exception berasal dari rule/data service.
- Setiap exception memiliki severity, source, owner, and next step.
- AI boleh merangkum, tetapi tidak mengubah status exception.

## Epic E02 — Purchasing to Inventory

### US-010 — Membuat purchase order
**As a** Purchasing Staff  
**I want** membuat PO dengan supplier dan item yang valid  
**So that** pembelian dapat dikontrol.

Acceptance:
- Supplier/item harus aktif.
- Quantity dan price tervalidasi.
- Approval sesuai policy.
- Nomor PO unik.
- Perubahan setelah approval menjadi revision.

### US-011 — Menerima barang parsial
**As a** Warehouse Staff  
**I want** menerima sebagian barang dari PO  
**So that** stok bertambah sesuai barang yang benar-benar diterima.

Acceptance:
- Receipt mereferensikan PO.
- Partial receipt didukung.
- Over receipt mengikuti policy.
- Stock ledger bertambah sesuai quantity posted.
- Duplicate submit tidak menambah stok dua kali.

### US-012 — Menelusuri pergerakan stok
**As a** Warehouse Manager  
**I want** melihat riwayat masuk/keluar per item dan gudang  
**So that** saya dapat menelusuri selisih stok.

Acceptance:
- Ledger menampilkan tanggal, reference, type, quantity, actor, warehouse.
- Saldo awal + movement = saldo akhir.
- Posted movement tidak dapat dihapus.
- Filter menghasilkan total yang konsisten.

### US-013 — Melakukan stock count
**As a** Warehouse Manager  
**I want** membandingkan stok fisik dengan stok sistem  
**So that** selisih dapat dikoreksi secara terkendali.

Acceptance:
- Count snapshot tersimpan.
- Variance terlihat sebelum adjustment.
- Reason dan approval wajib sesuai threshold.
- Adjustment menghasilkan ledger event baru.

## Epic E03 — Sales to Receivables

### US-020 — Membuat sales order
**As a** Sales Admin  
**I want** membuat order customer  
**So that** permintaan customer dapat diproses gudang.

Acceptance:
- Customer/item aktif.
- Harga dan diskon mengikuti policy.
- Credit hold ditampilkan.
- Stok availability ditampilkan sesuai warehouse.
- Approval berlaku sesuai threshold.

### US-021 — Mengirim barang
**As a** Warehouse Staff  
**I want** membuat delivery dari sales order  
**So that** barang keluar sesuai order yang disetujui.

Acceptance:
- Delivery referensi SO.
- Partial delivery didukung.
- Stock issue tercatat sekali.
- Delivery note dapat dicetak.
- Insufficient stock menolak posting atau mengikuti backorder policy.

### US-022 — Membuat invoice dan memantau piutang
**As a** Finance Staff  
**I want** membuat invoice dan melihat outstanding per customer  
**So that** penagihan dapat dikendalikan.

Acceptance:
- Invoice referensi SO/delivery.
- Due date dihitung dari payment terms.
- AR aging dapat ditelusuri ke invoice.
- Receipt allocation mengurangi outstanding secara benar.
- Reversal/credit note menjaga audit trail.

## Epic E04 — Finance Control

### US-030 — Memantau kas dan bank
**As a** Finance Manager  
**I want** melihat saldo kas/bank berdasarkan transaksi posted  
**So that** saya mengetahui posisi likuiditas.

Acceptance:
- Saldo berasal dari posted events.
- Filter tanggal dan account konsisten.
- Manual adjustment memerlukan reason/permission.
- Report dapat direkonsiliasi.

### US-031 — Memantau piutang jatuh tempo
**As a** Owner  
**I want** melihat customer dan invoice yang overdue  
**So that** saya dapat memprioritaskan penagihan.

Acceptance:
- Aging memakai due date dan as-of date.
- Nilai sama dengan AR subledger.
- Klik membuka invoice dan customer.
- AI summary menyebut sumber dan periode.

### US-032 — Memantau utang supplier
**As a** Finance Manager  
**I want** melihat kewajiban supplier dan jatuh tempo  
**So that** pembayaran dapat direncanakan.

Acceptance:
- AP berasal dari supplier invoices dan payment allocations.
- Tidak ada over-allocation.
- Aging dapat ditelusuri ke dokumen.
- AI tidak boleh mengubah outstanding.

## Epic E05 — AI Business Assistant

### US-040 — Bertanya tentang data bisnis
**As a** Owner  
**I want** bertanya dengan bahasa natural tentang penjualan, stok, piutang, dan pembelian  
**So that** saya tidak perlu membuat query atau membuka banyak laporan.

Acceptance:
- Pertanyaan dipetakan ke approved metric/data tools.
- Jawaban angka cocok dengan report service.
- Jawaban menyertakan sumber dan periode.
- Jika tidak cukup data, AI menyatakan keterbatasan.
- Permission pengguna tetap berlaku.

### US-041 — Meminta analisis perubahan penjualan
**As a** Sales Manager  
**I want** AI menjelaskan perubahan penjualan dibanding periode sebelumnya  
**So that** saya dapat menemukan area yang perlu diperiksa.

Acceptance:
- AI menampilkan perubahan numerik dari query resmi.
- Kontributor ditampilkan berdasarkan grouping yang tersedia.
- AI tidak menyatakan sebab-akibat tanpa bukti.
- Rekomendasi dipisahkan dari fakta.

### US-042 — Mendapat rekomendasi stok
**As a** Purchasing Manager  
**I want** mengetahui item yang berisiko kehabisan stok  
**So that** saya dapat merencanakan pembelian.

Acceptance:
- Perhitungan on-hand berasal dari inventory service.
- Forecast menggunakan history yang tersedia.
- Model menampilkan horizon dan asumsi.
- Data history tidak cukup menghasilkan warning.
- Tidak ada PO otomatis.

### US-043 — Meminta ringkasan manajemen
**As a** Director  
**I want** ringkasan harian/mingguan dengan prioritas masalah  
**So that** saya dapat fokus pada exception yang penting.

Acceptance:
- Ringkasan menyertakan sumber dan waktu data.
- Maksimal N insight sesuai konfigurasi.
- Insight dipisahkan menjadi fact, interpretation, recommendation.
- User dapat membuka data sumber.
- Tidak ada angka tanpa sumber.

## Epic E06 — AI-Adaptive Configuration

### US-050 — Upload SOP
**As a** Company Admin  
**I want** mengunggah SOP dan kebijakan perusahaan  
**So that** AI dapat membantu mengubahnya menjadi konfigurasi sistem.

Acceptance:
- File divalidasi dan diklasifikasikan.
- Version dokumen tersimpan.
- AI mengekstrak candidate rules dengan citation.
- Ambiguitas ditandai.
- Active configuration tidak berubah.

### US-051 — Membuat draft approval policy
**As a** Company Admin  
**I want** AI menyusun draft approval matrix dari SOP  
**So that** saya tidak perlu memasukkan semua threshold secara manual.

Acceptance:
- Draft mengikuti schema.
- Setiap rule memiliki source citation.
- Missing role/threshold ditandai.
- Validator mendeteksi gap dan overlap.
- Draft tidak aktif sebelum approval.

### US-052 — Simulasi policy
**As a** Admin/Approver  
**I want** menguji policy dengan contoh transaksi  
**So that** saya mengetahui dampaknya sebelum diaktifkan.

Acceptance:
- Simulation tidak menulis ke production.
- Hasil menampilkan route dan rule match.
- Critical failures memblokir activation.
- Test result tersimpan.

### US-053 — Menyetujui dan mengaktifkan policy
**As a** Authorized Approver  
**I want** menyetujui versi policy yang sudah divalidasi  
**So that** perubahan berlaku secara terkendali.

Acceptance:
- Approver melihat source, diff, validation, simulation.
- Approval identity dan timestamp tersimpan.
- Effective date ditentukan.
- Transaksi baru memakai versi aktif.
- Historical transactions tetap menyimpan versi lama.
- Rollback dapat dilakukan dengan audit.

### US-054 — Menyesuaikan dashboard dengan bahasa natural
**As a** Manager  
**I want** meminta dashboard yang menampilkan KPI tertentu  
**So that** tampilan kerja sesuai kebutuhan peran saya.

Acceptance:
- AI hanya memilih approved widgets dan metrics.
- UI schema divalidasi.
- Permission berlaku pada widget dan drill-down.
- Invalid schema tidak dipublish.
- Saved view dapat dibagikan sesuai role policy.

### US-055 — Menambahkan field metadata
**As a** Admin  
**I want** menambahkan field tambahan pada entity yang didukung  
**So that** istilah dan atribut lokal perusahaan dapat ditampung tanpa fork database.

Acceptance:
- Field memakai tipe yang diizinkan.
- Scope entity dan permission jelas.
- Tidak dapat mengubah invariant transaksi.
- Deprecation tidak menghapus historical values.
- Field dapat dipakai di form/report yang diizinkan.

## Epic E07 — Hybrid AI and Smart Office

### US-060 — Menjalankan AI lokal
**As a** IT Admin  
**I want** mengaktifkan model lokal sesuai kapasitas server  
**So that** tugas AI tertentu dapat diproses di lingkungan kantor.

Acceptance:
- Model/runtime terdaftar dan terversi.
- Health dan resource usage terlihat.
- Jika model tidak tersedia, fallback sesuai policy atau antrean.
- Model tidak diberi akses DB langsung.
- Benchmark dicatat per hardware/model.

### US-061 — Mengatur cloud AI policy
**As a** IT/Security Admin  
**I want** menentukan kategori data dan tugas yang boleh memakai cloud AI  
**So that** data sensitif tidak keluar tanpa kontrol.

Acceptance:
- Policy per data classification/task.
- Masking rules diterapkan sebelum outbound.
- User melihat jika task dieskalasi cloud sesuai UX policy.
- Provider error ditangani tanpa kehilangan transaksi.
- Usage/cost tercatat.

### US-062 — Operasi saat internet terputus
**As a** User  
**I want** fungsi ERP lokal yang didukung tetap dapat digunakan  
**So that** pekerjaan inti tidak berhenti karena koneksi internet.

Acceptance:
- Local deployment tetap melayani transaksi lokal jika LAN/server sehat.
- Cloud-dependent AI menunjukkan unavailable/queued.
- Job queue idempotent.
- Reconnect tidak membuat transaksi ganda.
- Sistem tidak mengklaim fitur cloud tetap berjalan.

### US-063 — Provisioning Smart Office Box
**As a** Deployment Engineer  
**I want** memasang image standar dan menginjeksi identitas unik klien  
**So that** instalasi dapat diulang tanpa membawa secrets antar pelanggan.

Acceptance:
- Golden image tidak mengandung customer credentials.
- Provisioning menghasilkan unique instance ID.
- Secrets diinjeksikan melalui secure channel.
- Update signature diverifikasi.
- Restore dan re-provisioning diuji.

## Epic E08 — Governance, Audit, and Reliability

### US-070 — Menelusuri perubahan konfigurasi
**As a** Auditor  
**I want** melihat siapa mengubah konfigurasi, apa perubahannya, dan kapan berlaku  
**So that** perubahan dapat dipertanggungjawabkan.

Acceptance:
- Before/after diff tersedia.
- Source SOP dan approver dapat ditelusuri.
- Policy version terhubung ke transaksi.
- Audit tidak dapat dihapus oleh admin biasa.

### US-071 — Melihat audit transaksi
**As a** Auditor  
**I want** menelusuri lifecycle transaksi  
**So that** setiap perubahan dan keputusan memiliki bukti.

Acceptance:
- Create/submit/approve/post/reverse tercatat.
- Actor, timestamp, source, and reference tersedia.
- Audit export dibatasi permission.
- Sensitive fields dimasking.

### US-072 — Memulihkan dari backup
**As a** IT Admin  
**I want** memulihkan database, dokumen, dan konfigurasi dari backup  
**So that** kegagalan perangkat tidak menghilangkan data.

Acceptance:
- Restore dilakukan di environment terisolasi.
- Integrity checks lulus.
- RPO/RTO aktual dicatat.
- Key recovery procedure diuji.
- Hasil restore drill tersimpan.

---

# 6. UX and Navigation Requirements

## 6.1 Main navigation

1. Dashboard
2. Sales
3. Purchasing
4. Inventory & Warehouse
5. Finance
6. Operations / Work Inbox
7. Reports & Analytics
8. AI Assistant
9. Approval Center
10. Documents
11. Administration / Settings

Menu ditampilkan berdasarkan modul aktif dan permission.

## 6.2 Executive dashboard

Komponen:
- KPI cards: revenue, cash/bank, AR, AP, inventory (jika valuation tersedia).
- Sales and purchase trends.
- AR/AP aging.
- Inventory alerts.
- Order fulfillment.
- Operational exceptions.
- AI Business Insight panel.
- Quick actions.

Tidak boleh menampilkan angka demo pada workspace produksi. Data demo harus diberi label visual yang jelas.

## 6.3 Contextual AI

AI Assistant harus dapat dibuka dari halaman modul dengan context yang aman:
- dari invoice: ringkas invoice, jelaskan status, tampilkan related PO/delivery;
- dari item: analisis pergerakan stok;
- dari customer: ringkas order dan AR yang diizinkan;
- dari dashboard: jelaskan KPI dan perubahan.

Context tidak boleh memperluas hak akses pengguna.

## 6.4 Responsive behavior

- Desktop untuk administrasi, transaksi kompleks, dan laporan.
- Tablet untuk operasi gudang dan approval.
- Mobile untuk dashboard ringkas, approval, notifikasi, dan AI Q&A.
- Transaksi kompleks tidak boleh dipaksa menjadi mobile-only.

---

# 7. Non-Functional Requirements

## 7.1 Security
- Authorization server-side untuk semua endpoint.
- Tenant isolation automated tests.
- Secrets tidak masuk source control atau logs.
- TLS untuk network transport.
- Encryption at rest sesuai deployment.
- Audit append-only/tamper-evident.
- MFA untuk privileged roles.
- Dependency and container vulnerability scanning.
- Secure update and rollback.

## 7.2 Performance
Target awal untuk diuji, bukan jaminan:
- Standard CRUD/report interaction: p95 < 2.5s pada test dataset dan hardware yang ditentukan.
- Dashboard initial load: p95 < 4s dengan cache/read models yang sesuai.
- AI response target dipisahkan antara time-to-first-token dan completion.
- Transaction throughput diuji dengan concurrency profile.
- Local LLM performance dilaporkan tokens/sec, latency, memory, and concurrent requests.

Semua target harus memiliki environment, dataset, hardware, concurrency, dan test method yang terdokumentasi.

## 7.3 Reliability
- Transaction APIs idempotent.
- Queue retry dengan dead-letter handling.
- Database migration memiliki backup dan rollback strategy.
- No partial policy activation.
- Backup verification dan restore drill.
- Health checks dan structured logs.

## 7.4 Scalability
- Capacity berdasarkan benchmark, bukan jumlah karyawan semata.
- Reporting workload tidak boleh mengunci transaksi OLTP.
- AI inference dipisahkan dari critical transaction resources bila diperlukan.
- Multi-branch/multi-company scale diuji sebelum klaim enterprise.

## 7.5 Accessibility and usability
- Form validation jelas dan spesifik.
- Status transaksi konsisten lintas modul.
- Empty/loading/error states tersedia.
- Bahasa Indonesia sebagai bahasa UI awal; struktur siap untuk lokalisasi.
- Currency, date, timezone, and number formatting mengikuti company locale.

## 7.6 Observability
- Correlation/request ID.
- Structured application logs.
- Metrics untuk API, database, queue, AI, storage, backup.
- AI usage and cost metering.
- Redaction untuk secrets dan sensitive payloads.

---

# 8. Data Model — Logical Entities

| Domain | Entities |
|---|---|
| Tenant | Workspace, Company, Branch |
| Identity | User, Role, Permission, Membership, Session |
| Master | Item, Customer, Supplier, UOM, Warehouse, TaxCode, Currency |
| Purchasing | PurchaseRequest, SupplierQuotation, PurchaseOrder, GoodsReceipt, SupplierInvoice |
| Inventory | StockLedger, StockBalance, StockTransfer, StockCount, StockAdjustment |
| Sales | Quotation, SalesOrder, Delivery, SalesInvoice, CustomerReceipt, CreditNote |
| Finance | Account, Journal, JournalLine, CashBankTransaction, AR/AP allocation, FinancialPeriod |
| Documents | Document, DocumentVersion, Attachment, ExtractedField, Classification |
| Governance | Policy, PolicyVersion, ConfigSchema, ConfigDraft, ValidationRun, SimulationRun |
| AI | AIRequest, ToolInvocation, EvidenceReference, ModelRun, UsageRecord |
| Workflow | ApprovalRequest, ApprovalStep, Task, Notification |
| Audit | AuditEvent, SecurityEvent |
| Platform | License, Instance, BackupRun, HealthMetric, IntegrationConnection, SyncJob |

Logical entities are not a mandate to create one table per row. Physical schema is decided in SAD/ADR.

---

# 9. Business Rules and State Machines

## 9.1 Generic transaction lifecycle

`DRAFT → SUBMITTED → UNDER_REVIEW → APPROVED → POSTED → CLOSED`

Possible branches:
- `REJECTED`
- `NEEDS_REVISION`
- `CANCELLED`
- `REVERSED`

Exact lifecycle is domain-specific. A posted transaction is not silently edited.

## 9.2 Approval policy invariants

- No overlapping threshold ranges.
- No uncovered range unless explicitly configured as “no approval required”.
- Every required role resolves to at least one eligible active user.
- Self-approval prohibited where segregation-of-duties applies.
- Policy version stored on request.
- Policy activation is atomic.

## 9.3 Inventory invariants

- Every posted movement has a source reference or approved opening balance.
- Ledger movement cannot be deleted.
- Quantity precision and UOM conversion are explicit.
- Negative stock is blocked by default.
- Balance must reconcile to ledger.

## 9.4 Finance invariants

- Debit equals credit for posted journals.
- Posted entries immutable.
- Closed period controls posting.
- Currency and exchange rate source/date recorded where applicable.
- AR/AP allocations cannot exceed open amount.
- Subledger and GL reconciliation is mandatory before “complete accounting” claims.

## 9.5 AI evidence contract

AI answer payload (logical):
- `answer_text`
- `answer_type`: fact / inference / recommendation
- `metric_refs`
- `record_refs`
- `document_refs`
- `filters`
- `period`
- `as_of`
- `data_freshness`
- `limitations`
- `model/provider`
- `policy_decision`
- `usage_cost`

The exact API schema is defined in the technical design.

---

# 10. Acceptance Test Strategy

## 10.1 Critical test suites

1. Tenant isolation and RBAC.
2. Purchase-to-stock end-to-end.
3. Sales-to-AR end-to-end.
4. Stock ledger reconciliation.
5. AR/AP allocation and aging.
6. Financial journal balancing and period lock.
7. Approval policy boundary and conflict.
8. Configuration simulation/version/rollback.
9. AI answer groundedness against golden dataset.
10. RAG permission filtering and prompt injection.
11. Cloud data masking and routing.
12. Offline queue/idempotency.
13. Backup restore and appliance re-provisioning.
14. Load/concurrency and resource benchmark.

## 10.2 Golden dataset for AI

Create a fixed test workspace containing:
- known sales totals by period;
- known customer AR aging;
- known supplier AP aging;
- known stock movement and balances;
- known purchase order receipt status;
- known document snippets with permission classes.

Expected answers are generated by deterministic report services. AI responses are evaluated for:
- numeric correctness;
- correct filters/period;
- evidence coverage;
- permission compliance;
- uncertainty behavior;
- no invented facts.

## 10.3 Release gates

A release cannot be considered production-ready if:
- tenant isolation tests fail;
- a critical permission bypass exists;
- stock ledger does not reconcile;
- financial posting is unbalanced;
- audit events can be silently deleted;
- AI can write directly to production DB;
- configuration can activate despite critical validation errors;
- backup restore has not been tested;
- critical transactions are not idempotent.

---

# 11. MVP Release Plan

## Release R0 — Foundation
- Workspace, auth, roles, permissions.
- Master data.
- Audit.
- Document storage.
- Configuration registry.
- Deployment and backup.
- Health.

## Release R1 — Distribution Core
- Purchase order and goods receipt.
- Inventory ledger.
- Sales order and delivery.
- Sales invoice, AR, supplier invoice, AP.
- Cash/bank basic.
- Approval.
- Executive dashboard and standard reports.

## Release R2 — AI Intelligence
- Grounded ERP Q&A.
- AI report assistant.
- Document extraction.
- RAG with ACL.
- Business insight.
- Local/cloud routing and usage metering.

## Release R3 — Adaptive Governance
- SOP ingestion.
- AI config draft.
- Validation and simulation.
- Approval/version/rollback.
- Schema-driven dashboard and forms.

## Release R4 — Expansion
- Advanced accounting.
- Multi-company.
- HR/payroll.
- Manufacturing/project modules.
- Enterprise SSO, HA/DR, SLA, advanced integration.

---

# 12. Risks and Mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Scope too broad | Delayed release | Distribution vertical first; strict release gates |
| Accounting mistakes | Financial/legal impact | Domain review, deterministic posting, reconciliation |
| AI hallucination | Wrong decisions | Grounded tools, evidence, no AI authority over transactions |
| Poor data quality | Wrong reports | Import validation, data quality dashboard |
| Local AI too slow | Poor UX | Benchmark, smaller models, cloud fallback, async queue |
| Hardware undersized | Instability | Workload sizing and repeatable benchmark |
| Customization creep | Maintenance burden | Configuration registry and product governance |
| Permission leakage in RAG | Data exposure | Pre-retrieval ACL and adversarial tests |
| Offline sync duplicates | Data corruption | Idempotency and conflict handling |
| Vendor/cloud dependence | Cost/availability | Provider abstraction and local fallback where feasible |

---

# 13. Open Decisions Before Engineering Lock

The following decisions require product owner/domain expert approval:
1. Accounting scope for first commercial release: AR/AP/cash management only or GL included.
2. Costing method: moving average, FIFO, or another policy; do not ship costing until selected and tested.
3. Tax handling and localization requirements for Indonesia.
4. Multi-company and intercompany scope.
5. Opening balance and data migration process.
6. Whether negative stock is always blocked or policy-controlled.
7. Approval segregation-of-duties policy.
8. Local model/runtime choices after hardware benchmark.
9. Backup RPO/RTO per package.
10. Licensing dimensions and offline grace period.
11. First customer vertical and pilot data set.
12. Exact hardware SKUs and warranty/maintenance model.

These are explicit decision gates, not blanks for AI or developer to guess.

---

# 14. Traceability Matrix

| Blueprint principle | PRD coverage |
|---|---|
| ERP-first, AI-powered | FR-010 to FR-052 |
| Deterministic transaction core | Global rules, FR-013, FR-021, FR-034, FR-043 |
| AI grounded in enterprise data | FR-060 to FR-064 |
| Adaptive configuration | FR-070 to FR-077 |
| Hybrid Smart Office | FR-060, FR-061, FR-102, FR-103; FR-060 to FR-063 in E07 |
| Security and audit | FR-001 to FR-003, FR-090, FR-100 to FR-103 |
| One Core, One Standard | Configuration governance and product rules |
| Modular rollout | Release R0–R4 |

---

# 15. Change Log

## v2.0 — 26 Desember 2026
- Mengganti fokus PRD dari workflow-centric menjadi ERP-first.
- Menambahkan domain distribusi/perdagangan end-to-end.
- Menambahkan Finance, Sales, Purchasing, Inventory, Dashboard, Reporting.
- Menambahkan AI Assistant berbasis data ERP dengan evidence.
- Menambahkan AI-Adaptive Configuration & Governance.
- Menambahkan Hybrid AI, Smart Office Box, offline behavior, dan control requirements.
- Menetapkan ulang user stories, acceptance criteria, test suites, release gates, dan open decisions.
- Mempertahankan approval, workflow, documents, RAG, audit, notification sebagai kemampuan platform.

---

**KERJAI — Smart ERP. Hybrid AI. Your Own Smart Office.**
