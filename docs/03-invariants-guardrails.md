# 03 — Invariants & Guardrails (Katalog Invarian)

> Sumber: Blueprint v2.2 (§5, §6, §9.4, §10, §15-16, §24-25), PRD v2.0 (§3, §9, §10.3), ARD v1.1 (§5-8, §10, §14). Katalog ini = versi operasional untuk agent; teks kanonis tetap di dokumen sumber. ID `INV-xx` dipakai untuk sitasi di kode/review.

## A. Transaksi & data (INV-01 … INV-11)

| ID | Invarian | Sumber |
|---|---|---|
| INV-01 | Setiap transaksi menyimpan: ID, workspace/company scope, status, timestamps, actor, source, referensi silang | Blueprint §15.1 |
| INV-02 | Uang = `NUMERIC(p,s)` + currency eksplisit; dilarang binary float; quantity + UOM conversion precision eksplisit | Blueprint §15.2; ARD §6.2 |
| INV-03 | Record finansial/inventori yang sudah posted immutable; koreksi hanya reversal/adjustment sebagai event baru | PRD §3.2; INV ledger |
| INV-04 | Stock ledger & journal append-only; saldo on-hand wajib rekonsiliasi ke ledger (saldo awal + movement = saldo akhir) | PRD §9.3-9.4; US-012 |
| INV-05 | Negative stock ditolak default; pengecualian policy-gated dan diaudit | PRD FR-021 AC-5 |
| INV-06 | Posting atomik (satu DB transaction) + idempotency key; duplicate submission tidak boleh menduplikasi PO/receipt/invoice/movement | PRD §3.2; FR-012/013; ARD §6.4 |
| INV-07 | Nomor dokumen unik dalam uniqueness scope yang jelas (per workspace/company + tipe dokumen) | Blueprint §15.2 |
| INV-08 | Periode keuangan yang ditutup menolak posting; reopen = permission elevated + reason + audit | FR-043/044 |
| INV-09 | AR/AP allocation tidak boleh melebihi outstanding; over-allocation ditolak | FR-035/042 |
| INV-10 | Journal posted: total debit = total kredit; journal lines memuat account, side, dimensions, source ref, posting date | FR-043 |
| INV-11 | Transisi status mengikuti state machine domain; tidak ada endpoint update-status generik | PRD §9.1; ARD §11 |

Lifecycle generik: `DRAFT → SUBMITTED → UNDER_REVIEW → APPROVED → POSTED → CLOSED` + cabang `REJECTED / NEEDS_REVISION / CANCELLED / REVERSED`. Label final = state machine domain masing-masing.

## B. Approval & configuration governance (INV-12 … INV-17)

| ID | Invarian | Sumber |
|---|---|---|
| INV-12 | Approval matrix: tidak ada threshold overlap, tidak ada jalur buntu; setiap role resolve ke ≥1 user aktif | PRD §9.2; FR-080 |
| INV-13 | Self-approval dilarang bila segregation-of-duties berlaku; keputusan menyimpan actor, timestamp, comment, policy version, evidence | FR-080 AC-4/5 |
| INV-14 | Lifecycle config: `DRAFT → VALIDATING → SIMULATED → PENDING_APPROVAL → APPROVED → SCHEDULED/ACTIVE → SUPERSEDED/ROLLED_BACK`; config invalid tidak dapat diaktifkan; aktivasi atomik; rollback = version event baru | Blueprint §10.5; FR-070/075 |
| INV-15 | Transaksi menyimpan versi policy/config yang berlaku saat diproses; perubahan policy tidak menulis ulang transaksi historis | Blueprint §25.6; FR-075 |
| INV-16 | Zona terkunci AI (tidak boleh diubah AI secara mandiri): schema DB inti, formula debit/kredit, posting rules, inventory valuation/costing, tax engine, financial close, numbering invariants, authorization model, encryption/secrets, audit retention | Blueprint §10.3 |
| INV-17 | Hasil ekstraksi AI (dokumen/SOP) selalu draft + citation; tidak mengubah active policy; nilai yang tidak diketahui = unresolved, bukan tebakan | FR-062/071/072 |

## C. AI guardrails (INV-18 … INV-24)

| ID | Invarian | Sumber |
|---|---|---|
| INV-18 | AI tanpa direct DB write; tanpa arbitrary SQL; tanpa bypass authorization | PRD §3.3; Blueprint §9.4 |
| INV-19 | Jawaban angka berasal dari approved metric/data services; AI tidak menghitung ulang angka finansial | FR-052/061; Blueprint §11.1 |
| INV-20 | Output berlabel fact / inference / recommendation; menyertakan evidence/source; menyebut periode, filter, waktu data; abstain bila bukti kurang | PRD §3.3, §9.5; Blueprint §9.2 |
| INV-21 | Permission filtering SEBELUM retrieval/konteks masuk prompt; dokumen tanpa ACL tidak masuk index; prompt injection = untrusted input | FR-063; Blueprint §16.2 |
| INV-22 | Tool calls: allowlist + schema validation + authorization server-side; tidak ada tool shell/Python/SQL/filesystem bebas di production | PRD §3.3; ARD §8.6 |
| INV-23 | Cloud routing: klasifikasi data → policy → minimize/masking → provider disetujui → log usage; tidak ada silent fallback kirim data sensitif ke cloud | ARD §8.4; US-061 |
| INV-24 | Draft buatan AI masuk alur ERP normal (review + submit); AI tidak mem-posting invoice/receipt/journal/stock movement | FR-062 AC-8; Sitemap §5 |

AI answer payload kanonik (PRD §9.5): `answer_text, answer_type, metric_refs, record_refs, document_refs, filters, period, as_of, data_freshness, limitations, model/provider, policy_decision, usage_cost`.

## D. Security & tenancy (INV-25 … INV-29)

| ID | Invarian | Sumber |
|---|---|---|
| INV-25 | Tenant scope diambil dari authenticated session, tidak pernah dari request body; cross-tenant default deny | ARD §6.3; PRD §3.1 |
| INV-26 | Setiap endpoint memvalidasi otorisasi server-side; UI hiding bukan kontrol keamanan; hidden menu ≠ permission | PRD §3.1; Sitemap §1.4 |
| INV-27 | Audit append-oriented: actor, action, entity, entity ID, timestamp, before/after, reason, request ID, source; user biasa tidak dapat menghapus audit; sensitive field dimasking | FR-100 |
| INV-28 | Secrets tidak pernah di repo/log; TLS in transit; encryption at rest sesuai deployment; MFA untuk role sensitif | PRD §7.1; ARD §10 |
| INV-29 | File upload: validasi MIME/size/checksum/malware; disajikan via endpoint terautentikasi, bukan path publik | FR-090; ARD §9.1 |

## E. Process guardrails untuk coding agent (INV-30 … INV-35)

| ID | Guardrail | Sumber |
|---|---|---|
| INV-30 | Agent boleh scaffold/implement approved requirements/tests; dilarang mengarang rule akuntansi/pajak/costing, melonggarkan authorization, bypass service layer, membuat schema fork per klien, auto-merge/deploy tanpa review | ARD §14 |
| INV-31 | Tugas yang menyentuh open decision `OPEN` → `TODO-DECISION(OD-xx)` + stop untuk bagian itu (lihat docs/04) | ARD §18; PRD §13 |
| INV-32 | Dependensi production di-pin exact version/digest; dilarang `latest`/nightly/canary; cek lisensi sebelum bundling | ARD preamble; ADR-013 |
| INV-33 | Dilarang klaim performa/kapasitas/offline/accounting-compliant tanpa benchmark/review terdokumentasi | Blueprint §24 |
| INV-34 | Demo data berlabel `Data Demo`, dipisah dari produksi; tidak boleh tampil di workspace produksi | PRD §6.2; Sitemap §1.4 |
| INV-35 | Pekerjaan engineering berjalan via ECC workflow; kode fitur di luar workflow memerlukan persetujuan eksplisit + catatan di laporan | docs/07; AGENTS.md §5 |

## F. Release gates (PRD §10.3) — rilis tidak boleh dianggap production-ready bila:

- tenant isolation test gagal;
- ada critical permission bypass;
- stock ledger tidak rekonsiliasi;
- financial posting tidak seimbang;
- audit event bisa dihapus diam-diam;
- AI bisa menulis langsung ke production DB;
- config bisa aktif meski validation error kritis;
- backup restore belum diuji;
- transaksi kritis tidak idempotent.

## G. Definition of Done ringkas

Test lulus + permission/tenant test untuk endpoint baru + audit event + migration bersih + lint/type/scan lulus + sitasi ID + dokumen diperbarui bila perlu + `/ecc-review` APPROVE + `/ecc-laporan` selesai. Detail: `AGENTS.md §6`.
