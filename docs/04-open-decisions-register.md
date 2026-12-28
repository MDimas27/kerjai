# 04 — Open Decisions Register (Register Keputusan Terbuka)

> Gabungan keputusan terbuka dari PRD §13, ARD §18, dan Sitemap §15 — dedup dan diberi ID stabil. **Aturan utama:** agent yang tugasnya menyentuh area dengan status `OPEN` wajib menandai `TODO-DECISION(OD-xx)`, tidak mengimplementasikan pilihan bisnis, dan melapor di artefak ECC. Keputusan baru/berubah: perbarui tabel + change log + dokumen terkait (ADR bila teknis).

Status: `OPEN` (belum diputuskan) · `DECIDED` (isi keputusan + rujukan ADR/dokumen) · `BLOCKED-by-benchmark` (menunggu data uji).

| ID | Keputusan | Pilihan/ruang | Sumber asal | Modul | Blokir | Status |
|---|---|---|---|---|---|---|
| OD-01 | Cakupan GL MVP: subledger-only vs full GL + jurnal otomatis + laporan formal | AR/AP/cash dulu; atau GL foundation (FR-043) dengan accounting review | PRD §13.1; ARD §18.1; Sitemap §15.3 | Finance | Kedalaman R1/R2 finance; klaim "accounting lengkap" | OPEN |
| OD-02 | Metode costing (FIFO / moving average / lain) + policy negative stock | FIFO; moving avg; negative stock always-block vs policy-gated | PRD §13.2/13.6; ARD §18.2; Sitemap §15.4 | Inventory | Stock valuation, margin, COGS | OPEN |
| OD-03 | Aturan pajak & penomoran faktur Indonesia | Kebutuhan reviewed oleh ahli pajak; tanpa tax filing otomatis | PRD §13.3; ARD §18.3 | Finance/Sales | Perhitungan pajak di invoice | OPEN |
| OD-04 | Multi-company/branch: aktif di MVP atau single-company siap ekspansi | Single company + struktur siap; atau multi aktif sejak R0 | PRD §13.4; Sitemap §15.5 | Foundation | Model data & UI switcher | OPEN |
| OD-05 | Proses opening balance & migrasi data historis | Wizard terpisah + rekonsiliasi; bukan CSV biasa | PRD §13.5; Sitemap Flow A | Foundation/Finance | Onboarding pilot | OPEN |
| OD-06 | Approval defaults & segregation-of-duties | Approver default PO/discount/adjustment/payment; SoD aktif global? | PRD §13.7; Sitemap §15.8 | Workflow | FR-080/075 default config | OPEN |
| OD-07 | Pilihan model/runtime lokal setelah benchmark | Model + quantization per tier hardware | PRD §13.8; ARD §18.8 | AI | R2 local AI claims | BLOCKED-by-benchmark |
| OD-08 | Backup RPO/RTO per paket | Target per service tier + drill schedule | PRD §13.9; ARD §18.10 | Platform | R0 sign-off paket | OPEN |
| OD-09 | Dimensi lisensi & offline grace period | Module/user/storage limits; token expiry; grace | PRD §13.10; ARD §18.9 | Platform | FR-103; komersialisasi | OPEN |
| OD-10 | Vertikal pilot & dataset pertama | Distribusi/trading mana; dataset pilot | PRD §13.11 | Product | Pilot R1 | OPEN |
| OD-11 | SKU hardware & model warranty/maintenance | SKU final + benchmark + dukungan lokal | PRD §13.12; ARD §18.8 | Appliance | Klaim kapasitas Smart Office Box | BLOCKED-by-benchmark |
| OD-12 | Purchase Request wajib atau opsional (PO boleh langsung?) | PO langsung diperbolehkan; atau PR → PO wajib | Sitemap §15.1 (PRD FR-010 P1) | Purchasing | Flow & form R1 | OPEN |
| OD-13 | Quotation customer & supplier masuk MVP atau tidak | Keduanya; hanya SO/PO dasar; quotation kemudian | Sitemap §15.2 (FR-031/FR-011 P1) | Sales/Purchasing | Scope R1 | OPEN |
| OD-14 | Sales/purchase returns: R1 atau fase lanjutan | Return full; atau return minimal; atau fase lanjutan | Sitemap §15.6 | Sales/Purchasing/Inventory | Ledger event return | OPEN |
| OD-15 | Payment execution: pencatatan manual dulu vs integrasi bank | Manual record; atau bank feed/connector awal | Sitemap §15.7 | Finance | AP payment queue | OPEN |
| OD-16 | Visibilitas AI per role (entitlement/limit) | Semua role; atau entitlement per role + quota | Sitemap §15.9 | AI/Governance | UX AI R2; metering | OPEN |
| OD-17 | Scan barcode/QR gudang di MVP atau tahap berikutnya | MVP; atau tahap berikutnya | Sitemap §15.10 | Warehouse UX | Mobile warehouse flow | OPEN |
| OD-18 | Scope offline: transaksi mana yang boleh berjalan saat internet putus | Daftar fitur lokal; sync/conflict policy | Sitemap §15.11; US-062; Blueprint §12.4 | Platform/AI | Klaim offline appliance; SAD/ADR offline | OPEN |
| OD-19 | Batas custom field (tipe & jumlah tanpa extension) | text/number/date/enum/boolean; quota per entity | Sitemap §15.12; FR-077 | Governance | R3 schema-driven UI | OPEN |
| OD-20 | Retensi/deletion data & lokasi backup | Retention schedule; legal hold; offsite policy | ARD §18.5 | Platform | R0 backup design; FR-090 delete | OPEN |
| OD-21 | Klasifikasi data & policy cloud AI | Kelas data → local/cloud; masking rules | ARD §18.6; Blueprint §16.3 | AI/Security | R2 routing; US-061 | OPEN |
| OD-22 | Kebijakan MFA & remote support access | Role yang wajib MFA; mekanisme akses sementara | ARD §18.7 | Security | R0 security baseline | OPEN |
| OD-23 | Runtime job queue & lisensi | Valkey (BSD) vs Redis 7.2.x (BSD) vs Redis 8 (AGPL) vs PostgreSQL-only | ARD Review F-02; ADR-013 | Platform | Worker Phase 1 | OPEN |
| OD-24 | Target minor Python (3.14 vs 3.13 fallback) | 3.14.x pinned; fallback jika dependensi blokir | ARD Review F-03 | Backend | Phase 0 scaffold | OPEN |

## Aturan penggunaan

1. **Cek sebelum implementasi.** Saat `/ecc-prep`, daftar OD yang terdampak wajib muncul di brief.
2. **Jangan isi asumsi.** Bila implementasi memerlukan nilai dari OD yang OPEN: buat seam/konfigurasi dengan default paling aman (mis. negative stock = blocked; SoD = aktif) dan tandai `TODO-DECISION(OD-xx)`.
3. **Default aman yang sudah dikunci dokumen** (bukan OD, boleh langsung dipakai): posted immutable; audit wajib; idempotency wajib; UI Bahasa Indonesia; scope dari session; decimal money.
4. **Menutup OD:** keputusan PO/teknis → ubah status jadi `DECIDED` + isi rujukan (ADR/dokumen/tanggal) → sinkronkan dokumen sumber → tambah change log.
5. OD baru yang ditemukan saat kerja: tambahkan baris dengan sumber tugas ECC + tanggal; jangan simpan di file pribadi.
