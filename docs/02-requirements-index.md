# 02 — Requirements Index (FR & US)

> Lookup cepat requirement. Kanonik tetap PRD v2.0; tabel ini adalah peta navigasi. Sitasi wajib di kode/laporan: `FR-012 AC-3`, `US-011`, dst.

## 1. Functional Requirements (51 FR)

| FR | Judul | Prioritas | Modul | Release |
|---|---|---|---|---|
| FR-001 | Workspace and company setup | P0 | Foundation | R0 |
| FR-002 | User and role management | P0 | Foundation | R0 |
| FR-003 | Authentication and session security | P0 | Identity | R0 |
| FR-004 | Master data (item/customer/supplier/unit/warehouse/tax) | P0 | Master Data | R0 |
| FR-010 | Purchase request | P1 | Purchasing | R1 (opsional P1) |
| FR-011 | Supplier quotation comparison | P1 | Purchasing | R1+ (P1) |
| FR-012 | Purchase order | P0 | Purchasing | R1 |
| FR-013 | Goods receipt | P0 | Purchasing/Inventory | R1 |
| FR-014 | Supplier invoice and AP | P1 | Purchasing/Finance | R1 |
| FR-020 | Item and warehouse | P0 | Inventory/Master | R0 (master) → R1 (pakai) |
| FR-021 | Stock ledger | P0 | Inventory | R1 |
| FR-022 | Warehouse transfer | P1 | Inventory | R1+ |
| FR-023 | Stock count and adjustment | P1 | Inventory | R1+ |
| FR-024 | Reorder and stock alert | P1 | Inventory | R1+ (prediksi AI → R2) |
| FR-030 | Customer management | P0 | Sales | R1 |
| FR-031 | Quotation | P1 | Sales | R1+ (P1) |
| FR-032 | Sales order | P0 | Sales | R1 |
| FR-033 | Delivery and stock issue | P0 | Sales/Inventory | R1 |
| FR-034 | Sales invoice and AR | P0 | Sales/Finance | R1 |
| FR-035 | Customer receipt | P1 | Finance | R1 |
| FR-040 | Cash and bank accounts | P0 | Finance | R1 |
| FR-041 | Accounts receivable | P0 | Finance | R1 |
| FR-042 | Accounts payable | P0 | Finance | R1 |
| FR-043 | General ledger foundation | P1 (setelah accounting review) | Finance | R1/R2 (gated — OD-01) |
| FR-044 | Financial period close | P2 | Finance | R2+ |
| FR-050 | Executive dashboard | P0 | Reporting | R1 |
| FR-051 | Standard reports | P0 | Reporting | R1 |
| FR-052 | Natural language report request | P1 | Reporting/AI | R2 |
| FR-060 | AI Assistant entry point | P0 | AI | R2 (entry shell R1) |
| FR-061 | Grounded ERP Q&A | P0 | AI | R2 |
| FR-062 | Document extraction | P1 | AI/Documents | R2 |
| FR-063 | RAG knowledge assistant | P1 | AI/Documents | R2 |
| FR-064 | Business insight and anomaly detection | P1 | AI | R2 |
| FR-070 | Configuration registry | P0 | Governance | R0 (registry dasar) → R3 (lifecycle penuh) |
| FR-071 | SOP ingestion and extraction | P1 | Governance | R3 |
| FR-072 | AI configuration draft builder | P1 | Governance/AI | R3 |
| FR-073 | Policy validation | P0 (approval policies) / P1 (SOP-driven) | Governance | R1 / R3 |
| FR-074 | Policy simulation and dry-run | P1 | Governance | R3 |
| FR-075 | Approval, versioning, activation, rollback | P0 (critical config) | Governance | R1 (approval) / R3 (full) |
| FR-076 | Schema-driven UI and saved views | P1 | Governance/UI | R3 |
| FR-077 | Custom fields and metadata | P1 | Governance | R3 |
| FR-080 | Approval engine | P0 | Workflow | R1 |
| FR-081 | Work inbox | P0 | Workflow | R1 |
| FR-082 | Notification center | P1 | Workflow | R1+ |
| FR-090 | Document management | P0 | Documents | R0 (storage) / R1 (attachment transaksi) |
| FR-091 | CSV import/export | P0 | Platform | R0/R1 |
| FR-092 | Integration gateway | P1 | Platform | R2+ |
| FR-100 | Audit trail | P0 | Platform | R0 |
| FR-101 | System health | P0 | Platform | R0 |
| FR-102 | Backup and restore | P0 | Platform | R0 |
| FR-103 | License and entitlement | P1 | Platform | R1/R2 (sebelum pilot komersial) |

**Catatan sinkronisasi P0 vs release:** FR-060/061 berprioritas P0 (wajib untuk MVP komersial) tetapi dijadwalkan R2 pada release plan. Interpretasi resmi: MVP komersial = R1+R2; UI shell AI boleh tampil sejak R1, jawaban grounded penuh baru di R2. Jangan majukan fitur AI di atas R1 tanpa keputusan PO.

## 2. User Stories per Epic (30 US)

| Epic | US | Tema |
|---|---|---|
| E01 Executive Control Center | US-001 Ringkasan kondisi bisnis · US-002 Membandingkan periode · US-003 Memantau exception | Dashboard owner |
| E02 Purchasing to Inventory | US-010 Membuat PO · US-011 Menerima barang parsial · US-012 Menelusuri pergerakan stok · US-013 Stock count | Pembelian→stok |
| E03 Sales to Receivables | US-020 Membuat SO · US-021 Mengirim barang · US-022 Invoice & piutang | Penjualan→AR |
| E04 Finance Control | US-030 Kas & bank · US-031 Piutang jatuh tempo · US-032 Utang supplier | Finance control |
| E05 AI Business Assistant | US-040 Tanya data bisnis · US-041 Analisis perubahan penjualan · US-042 Rekomendasi stok · US-043 Ringkasan manajemen | AI grounded |
| E06 AI-Adaptive Configuration | US-050 Upload SOP · US-051 Draft approval policy · US-052 Simulasi policy · US-053 Setujui & aktifkan · US-054 Dashboard bahasa natural · US-055 Field metadata | Governance |
| E07 Hybrid AI & Smart Office | US-060 AI lokal · US-061 Cloud AI policy · US-062 Internet terputus · US-063 Provisioning Smart Office Box | Hybrid runtime |
| E08 Governance, Audit, Reliability | US-070 Audit konfigurasi · US-071 Audit transaksi · US-072 Restore backup | Auditability |

## 3. Cara pakai index ini

1. Terima tugas → temukan FR/US terkait di tabel → baca acceptance criteria penuh di PRD.
2. Cek release target: fitur belum boleh diimplementasikan di luar release yang sedang dikerjakan tanpa keputusan PO.
3. Cek prioritas: P0 = MVP/keamanan fondasi; P1 = penting; P2 = ekspansi; prioritas tidak mengubah invarian (invarian berlaku sejak R0).
4. Sitasi ID di: commit message, komentar business rule, artefak ECC (brief/plan/laporan), test name bila relevan.
