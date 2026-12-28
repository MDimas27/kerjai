# KERJAI — Review ARD/Tech Stack v1.0

| Atribut | Nilai |
|---|---|
| Dokumen | Review dokumen KERJAI_ARD_Tech_Stack_v1.0.md |
| Versi | 1.0 |
| Tanggal | 27 Desember 2026 |
| Objek review | KERJAI ARD/Tech Stack v1.0 (743 baris, 21 bagian) |
| Acuan | Blueprint SSoT v2.2 · PRD & User Stories v2.0 · Sitemap & User Flow v1.0 |
| Metode | Cross-check kesesuaian SSoT + verifikasi fakta versi teknologi ke sumber resmi |
| Verdict | **SESUAI sebagai baseline — setujui dengan revisi minor menjadi v1.1 (3 temuan Medium, 5 temuan Low, sisanya info/konfirmasi)** |

---

## 1. Ringkasan Verdict

ARD v1.0 adalah baseline arsitektur yang **sangat selaras** dengan Blueprint SSoT v2.2, PRD v2.0, dan Sitemap v1.0. Tidak ditemukan konflik arsitektural dengan keputusan SSoT. Verifikasi versi teknologi ke sumber resmi menunjukkan klaim utama dokumen **akurat** (Next.js 16 Active LTS, PostgreSQL 19 sudah rilis). Temuan utama bukan kesalahan arah, melainkan: (a) jebakan lisensi Redis untuk appliance komersial, (b) target Python minor yang bisa ditingkatkan, dan (c) beberapa gap kelengkapan kecil (AI evidence payload, golden dataset, lisensi FR-103, konvensi file ADR).

| Aspek | Penilaian | Catatan |
|---|---|---|
| Kesesuaian Blueprint SSoT v2.2 | Sangat baik | Deterministic core, AI rules, governance lifecycle, hybrid deployment semua tercermin |
| Kesesuaian PRD v2.0 | Sangat baik | FR/invarian/release gates direspon; 2 gap kecil (payload AI, golden dataset) |
| Kesesuaian Sitemap v1.0 | Baik | Struktur frontend match domain sitemap; 1 gap kecil (mobile strategy) |
| Akurasi fakta versi teknologi | Baik | 3 klaim diverifikasi benar; 2 rekomendasi diperbarui (Python minor, Redis lisensi) |
| Kelengkapan untuk coding agent | Baik | Perlu kit guardrail terpisah (disiapkan di kit ini) |
| Kesiapan menjadi baseline v1.1 | Ya | Semua temuan dapat diperbaiki tanpa mengubah keputusan arsitektur |

---

## 2. Matriks Kesesuaian terhadap SSoT (12 titik)

| # | Prinsip SSoT | Lokasi SSoT | Respons ARD v1.0 | Status |
|---|---|---|---|---|
| 1 | ERP Core = source of truth; deterministic transaction core | Blueprint §5.4, §25.1-4 | ARD §1, §5.3, §6.4, §7 — domain use case backend, atomic posting, decimal money | Selaras |
| 2 | AI tanpa direct DB write / arbitrary SQL | Blueprint §9.4, §25.2-3; PRD §3.3 | ARD §8.1, §8.6, §6.5 — no unrestricted SQL/shell tools, approved metric catalog | Selaras |
| 3 | Grounded AI: evidence, abstention, fact/inference/recommendation | Blueprint §9.2; PRD FR-061, §9.5 | ARD §8.5, §11 (AI response structure) | Selaras — payload perlu diselaraskan ke daftar field PRD §9.5 (F-05) |
| 4 | Config: draft → validate → simulate → approve → version → activate | Blueprint §10.4-10.5; FR-070-075 | ARD §8.7 — 9 langkah SOP-to-policy + rollback | Selaras (versi ringkas dari 11 langkah Blueprint; semua kontrol hadir) |
| 5 | Zona terkunci AI (costing, tax, posting rules, auth model, dst.) | Blueprint §10.3 | ARD §8.7 paragraf penutup + §7 aturan domain | Selaras |
| 6 | Tenant/workspace isolation + server-side authorization | Blueprint §16.1; PRD §3.1 | ARD §6.3, §10.2 — scope dari session, RLS defense-in-depth, test lintas tenant | Selaras |
| 7 | Immutable ledger + koreksi reversal/adjustment | Blueprint §15.2; PRD §9.3-9.4 | ARD §6.2, §7.1-7.2 | Selaras |
| 8 | Modular monolith + ekspansi bertahap; no microservices/K8s prematur | Blueprint §12, §21 | ARD §1, §1.2, §3, §15 Phase 0-4 | Selaras (Phase 0-4 ≈ Blueprint Phase 0-4 ≈ PRD R0-R4) |
| 9 | Hybrid deployment: server klien / Smart Office Box; offline graceful | Blueprint §12-13 | ARD §3.2, §12, §13 — Compose single node, benchmark-first | Selaras — ARD menolak klaim kapasitas tanpa benchmark (match Blueprint §24) |
| 10 | Permission-aware AI; retrieval filter sebelum prompt | Blueprint §16.2; PRD FR-063 | ARD §8.5, §6.6 — permission filtering **before** retrieval ke LLM context | Selaras |
| 11 | Open decisions tidak boleh diisi asumsi oleh agent | Blueprint §0.3; PRD §13; ARD §18 | ARD §18 + "Coding agents must not fill these gaps" | Selaras — diperkuat lewat Open Decisions Register (docs/04) |
| 12 | Metric catalog vs LLM math | Blueprint §11.1; PRD FR-051/052 | ARD §6.5 — approved metric/report catalog, no AI-generated SQL di production | Selaras |

**Kesimpulan matriks:** tidak ada pelanggaran SSoT. ADR-001 s.d. ADR-012 di ARD §16 konsisten satu-satu dengan prinsip Blueprint.

---

## 3. Verifikasi Fakta Versi Teknologi (per 27 Desember 2026)

Verifikasi dilakukan ke sumber resmi, bukan dari ingatan. Hasil:

| Klaim ARD v1.0 | Fakta terverifikasi | Sumber | Penilaian |
|---|---|---|---|
| Next.js 16 = Active LTS | Benar. Next.js 16.x rilis 21 Okt 2025 dan berstatus Active LTS; Next.js 17 **belum rilis**; rilis stabil terbaru 16.3 (3 Agu 2026); 15.x Maintenance LTS diperpanjang s.d. 31 Jan 2027 | nextjs.org/support-policy; liputan rilis Des 2026 | Klaim benar. Tetap wajib pin exact minor dan cek ulang policy saat Next.js 17 rilis |
| PostgreSQL 19 telah rilis per tanggal dokumen | Benar. PostgreSQL 19 rilis **19 November 2026** (±5 minggu sebelum tanggal ARD) | Pengumuman resmi postgresql.org (19 Nov 2026); roadmap | Klaim benar. Keputusan baseline PG 18 (rilis 25 Sep 2025, EOL ±Nov 2030) konservatif dan tepat untuk production awal |
| RQ + Redis 7.x "when needed" | **Jebakan lisensi.** Redis 7.4+ berlisensi RSALv2/SSPLv1 (bukan BSD); Redis 8 tri-license RSALv2/SSPLv1/AGPLv3; hanya 7.2.x yang BSD. Valkey (fork Linux Foundation dari Redis 7.2.4) = BSD-3-Clause, kompatibel protokol | redis.io/legal/licenses; dokumentasi Valkey; artikel lisensi 2026 | Perlu keputusan lisensi eksplisit sebelum bundling di appliance komersial → F-02 |
| Python 3.13 | Python 3.14 stabil sejak **7 Oktober 2025**; 3.15 memasuki rilis Okt 2026 (rc2 Sep 2026). 3.13 kini berada di fase security-only | docs.python.org/3/whatsnew/3.14; jadwal rilis Python | Rekomendasi minor diperbarui → F-03 |
| Ollama sebagai runtime lokal awal | Reasonable sebagai prototype; ARD sudah mensyaratkan benchmark, pin versi + checksum, dan menunda vLLM | Konsisten dengan Blueprint §13.3 (benchmark-first) | Benar, tanpa perubahan |

---

## 4. Temuan (Findings)

### F-01 — (INFO / Konfirmasi) Next.js 16 Active LTS — klaim valid
- **Bukti:** halaman resmi Next.js Support Policy memuat "16.x (Active LTS) Oct. 21, 2025"; per Desember 2026 Next.js 17 belum dirilis dan versi stabil terbaru adalah 16.3.
- **Tindakan (v1.1):** pertahankan keputusan; tambah kewajiban pin exact minor + cek ulang support phase saat Next.js 17 rilis.

### F-02 — (MEDIUM) Redis 7.x memiliki jebakan lisensi untuk appliance komersial
- **Masalah:** ARD §1.1 menulis "RQ + Redis 7.x". Redis 7.4 ke atas bukan lagi BSD (RSALv2/SSPLv1). KERJAI didistribusikan sebagai appliance/paket di lingkungan klien — bundling komponen non-BSD tanpa keputusan lisensi adalah risiko komersial dan hukum.
- **Opsi:** (1) **Valkey 8.x** (BSD-3, Linux Foundation, drop-in untuk RQ); (2) Redis 7.2.x (versi BSD terakhir); (3) Redis 8 dengan memilih AGPLv3 dan review copyleft; (4) default PostgreSQL-backed job table (ARD sudah mengizinkan) dan tunda Redis/Valkey.
- **Tindakan (v1.1):** ubah baris Jobs + tambah ADR-013 (PENDING) + masukkan ke §18 Decisions Required.

### F-03 — (MEDIUM) Target Python minor bisa dinaikkan ke 3.14
- **Masalah:** untuk project baru yang mulai Phase 0 (Des 2026-Jan 2027), Python 3.13 sudah masuk security-only (3.14 stabil sejak 7 Okt 2025). Memulai di 3.13 berarti upgrade minor cepat atau terkurung.
- **Tindakan (v1.1):** rekomendasi Python 3.14.x (pin minor), fallback eksplisit ke 3.13.x hanya bila dependensi kritikal belum kompatibel; keputusan final di ADR.

### F-04 — (INFO / Konfirmasi) PostgreSQL 18 baseline + PG 19 sudah rilis — klaim valid
- **Bukti:** PG 19 rilis 19 Nov 2026 (pengumuman resmi). ARD tetap memilih 18 sebagai baseline production pertama — tepat, karena PG 19 baru berumur ±5 minggu.
- **Tindakan (v1.1):** pertahankan; tambahkan kewajiban kualifikasi pgvector + ekstensi di staging sebelum upgrade ke 19.

### F-05 — (MEDIUM) AI evidence payload ARD ⊂ PRD §9.5
- **Masalah:** ARD §11 merangkum struktur jawaban AI (answer, answer type, evidence refs, data timestamp, limitation) — subset dari kontrak PRD §9.5 yang menambah `metric_refs, record_refs, document_refs, filters, period, as_of, data_freshness, model/provider, policy_decision, usage_cost`. Dua dokumen dengan field list berbeda = sumber konflik implementasi.
- **Tindakan (v1.1):** ARD merujuk PRD §9.5 sebagai kanonik dan memuat daftar field lengkap pada endpoint AI.

### F-06 — (MEDIUM) Golden dataset & permission-leak suite belum masuk exit criteria Phase 2
- **Masalah:** PRD §10.1/10.2 menetapkan 14 critical test suites + golden dataset AI. ARD §15 Phase 2 exit menyebut evidence/permission/abstention tetapi tidak eksplisit golden dataset regression dan adversarial prompt-injection test.
- **Tindakan (v1.1):** tambahkan pada Phase 2 (deliverable + exit criteria) dan §12.3 CI.

### F-07 — (LOW) FR-103 License & Entitlement tidak muncul di fase implementasi
- **Masalah:** Blueprint §14 (control plane, offline grace) dan FR-103 P1 penting sebelum pilot komersial, tetapi tidak ada di ARD §15.
- **Tindakan (v1.1):** tambahkan "license/entitlement offline stub (FR-103)" pada Phase 2 (sebelum pilot komersial).

### F-08 — (LOW) Konvensi file ADR belum didefinisikan
- **Masalah:** §16 hanya tabel indeks ADR; §14 menyebut "record material technical decisions as ADRs" tanpa lokasi/format file. Blueprint §0.2 menempatkan SAD/ADR sebagai layer 3.
- **Tindakan (v1.1):** nyatakan ADR disimpan per file `docs/adr/ADR-00x-<slug>.md`; tabel §16 = indeks.

### F-09 — (LOW) Strategi mobile/responsive belum dinyatakan
- **Masalah:** Sitemap §11 + PRD §6.4 menuntut responsive (desktop-first, tablet gudang, mobile approval/AI). ARD frontend tidak menyebut strategi.
- **Tindakan (v1.1):** tambahkan kebijakan eksplisit di §4: responsive web, tanpa native app di MVP.

### F-10 — (LOW) Bahasa dokumen & UI tidak dideklarasikan
- **Masalah:** Blueprint/PRD berbahasa Indonesia, ARD Inggris, UI wajib Bahasa Indonesia (PRD §7.5). Tanpa deklarasi, agent bisa mencampur bahasa UI dan komentar.
- **Tindakan (v1.1):** tambah kebijakan bahasa: dokumen teknis boleh EN; seluruh UI string Bahasa Indonesia + i18n-ready; komentar kode EN.

### F-11 — (INFO) Nama "ARD" vs "SAD/ADR" pada hierarki Blueprint §0.2
- **Masalah:** Blueprint menyebut layer 3 sebagai "SAD/ADR"; dokumen ini bernama ARD. Secara isi sudah setara (arsitektur + keputusan).
- **Tindakan:** v1.1 mendeklarasikan ARD = dokumen SAD + log ADR sesuai hierarki Blueprint. Keputusan rename diserahkan ke product owner.

### F-12 — (INFO / Konfirmasi) Rujukan parent docs dan struktur frontend
- Parent docs ARD = Blueprint v2.2, PRD v2.0, Sitemap v1.0 — konsisten dengan kit dokumen yang ada. Struktur `app/(workspace)/dashboard/ sales/ ...` match domain primary navigation Sitemap §2.2. Tidak ada tindakan.

---

## 5. Yang Tidak Perlu Diubah (sudah tepat)

1. Modular monolith + larangan awal microservices/K8s/Kafka/second DB (§1.2).
2. Aturan domain service 7 langkah (§5.3) — cocok untuk idempotency + audit.
3. Multi-tenancy shared-schema + scope dari session + RLS defense-in-depth (§6.3).
4. Transactional outbox + idempotency key (§6.4).
5. AI Gateway tunggal; modul dilarang memanggil provider SDK langsung (§8.2).
6. Ollama private-network-only + pin model + benchmark (§8.3).
7. Larangan arbitrary AI SQL; natural language → approved metrics (§6.5).
8. Compose single-node; hanya proxy publik; pin tags (§12).
9. Siklus backup/restore drill; "backup never restored is not a proven recovery plan" (§12.4).
10. Sikap anti-klaim kapasitas hardware (§13) — selaras dengan Blueprint §24.
11. Daftar larangan coding agent (§14 akhir) — menjadi dasar guardrail kit.
12. Daftar 10 decisions required (§18) — konsisten dengan PRD §13.

---

## 6. Keputusan yang Diminta dari Product Owner

1. Setujui ARD v1.1 sebagai baseline (perubahan: F-02, F-03, F-05, F-06, F-07, F-08, F-09, F-10).
2. Pilih opsi job queue: Valkey (BSD) vs Redis 7.2.x BSD vs PostgreSQL-backed queue dulu → ADR-013.
3. Tetapkan Python minor: 3.14.x (rekomendasi) atau 3.13.x.
4. Keputusan F-11: pertahankan nama ARD atau rename ke SAD.

---

## 7. Daftar Sumber Verifikasi

- Next.js Support Policy — https://nextjs.org/support-policy (Active/Maintenance LTS 16.x).
- PostgreSQL 19 release announcement, 19 Nov 2026 — https://www.postgresql.org/about/news/ (dan roadmap developer).
- PostgreSQL versioning policy — https://www.postgresql.org/support/versioning/.
- Python 3.14 What's New (rilis 7 Okt 2025) — https://docs.python.org/3/whatsnew/3.14.html.
- Redis Licensing — https://redis.io/legal/licenses (tri-license Redis 8: RSALv2/SSPLv1/AGPLv3).
- Valkey (BSD-3-Clause, Linux Foundation, fork Redis 7.2.4) — https://github.com/valkey-io/valkey.
- ECC — Everything Claude Code, Affaan Mustafa — https://github.com/affaan-m/ecc (metode workflow, bukan bagian dari stack KERJAI).

> Catatan integritas: nomor versi minor terbaru selalu diverifikasi ulang ke halaman resmi pada waktu release (aturan pinning pada preamble ARD tetap berlaku).
