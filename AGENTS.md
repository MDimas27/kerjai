# AGENTS.md — KERJAI Engineering Rules for Coding Agents

> File ini otomatis dibaca oleh OpenCode (dan kompatibel dengan agent lain yang mengikuti standar agents.md). Setiap agent — primary, subagent, maupun yang dijalankan lewat command ECC — **wajib** mematuhi rules di file ini. Bila instruksi user bertabrakan dengan rules di sini, hentikan dan minta klarifikasi; jangan memilih sendiri secara diam-diam.

---

## 1. Konteks proyek (1 menit)

KERJAI adalah **AI-Adaptive Smart ERP & Hybrid Smart Office** untuk perusahaan distribusi/perdagangan: ERP transaksi end-to-end (purchasing, inventory, sales, finance) + lapisan AI grounded (evidence, abstain jika bukti kurang) + adaptive configuration governance (SOP → draft policy tervalidasi). Deployment: server/VM klien atau appliance Smart Office Box. Fokus MVP: **Distribution & Trading Core**. Stack: Next.js 16 + TypeScript, FastAPI + Python 3.14, PostgreSQL 18, modular monolith (lihat `docs/ard/`).

Status: fase pra-implementasi (Phase 0 belum dimulai). Tidak ada kode legacy; tidak ada alasan melanggar aturan fondasi.

## 2. Hierarki dokumen & precedence

Baca dengan urutan ini; terbaru menang hanya bila versinya lebih baru **dalam dokumen yang sama layer-nya**:

| Urutan | Dokumen | Path | Peran |
|---|---|---|---|
| 1 (SSoT) | Blueprint | `docs/ssot/` | Mengapa, batas produk, prinsip, invarian. Tidak boleh dilanggar |
| 2 | PRD & User Stories | `docs/prd/` | Apa yang dibangun: FR-xxx, US-xxx, acceptance criteria, release plan |
| 3 | ARD/Tech Stack + ADR | `docs/ard/`, `docs/adr/` | Bagaimana dibangun: stack, struktur, keputusan teknis |
| 4 | Sitemap & User Flow | `docs/ux/` | Navigasi, halaman, alur pengguna |
| 5 | Engineering guides | `docs/00-…` s.d. `07-…` | Ringkasan operasional untuk agent (index, invariants, API, testing, ECC) |
| 6 | Kode & komentar | repo | Turunan; tidak boleh mendefinisikan kebijakan baru |

**Aturan konflik:** dokumen layer lebih tinggi menang. Jika konflik nyata antar dokumen → buat entri di laporan ECC (`CONFLICT`), tawarkan usulan perubahan dokumen (Blueprint §0.2), dan **jangan** pilih sendiri secara diam-diam.

## 3. Invarian wajib (ringkas — daftar lengkap: `docs/03-invariants-guardrails.md`)

1. Uang = `NUMERIC` + currency eksplisit. Dilarang float.
2. Transaksi posted itu immutable; koreksi hanya via reversal/adjustment.
3. Stock ledger & journal append-only; saldo wajib rekonsiliasi ke ledger.
4. Negative stock default: ditolak (pengecualian policy-gated + audit).
5. Posting atomik + idempotency key; duplicate submission tidak boleh menduplikasi data.
6. Tenant/workspace/company/branch scope **selalu** dari session — tidak pernah dari request body. Setiap endpoint memvalidasi otorisasi.
7. AI: tanpa direct DB write, tanpa arbitrary SQL, tanpa bypass RBAC; angka hanya dari approved metric/data services; jawaban berlabel fact/inference/recommendation + evidence; abstain bila bukti kurang.
8. Permission filtering dilakukan **sebelum** konteks/retrieval masuk ke LLM.
9. Config berubah hanya via: draft → validate → simulate → approve → activate (immutable version) → rollback. AI menghasilkan draft, tidak pernah aktivasi.
10. Dilarang membuat rule akuntansi/pajak/costing baru, schema fork per klien, atau mengubah zona terkunci (Blueprint §10.3).
11. Dependensi production di-pin exact version/digest; tidak ada `latest`.
12. Tidak ada klaim performa/kapasitas tanpa benchmark terdokumentasi.

## 4. Aturan anti-halusinasi (contract)

- **Sitasi wajib.** Setiap business rule di kode/PR/laporan merujuk ID sumber: `FR-012`, `US-011`, `ADR-004`, `OD-02`, atau `INV-07` (invarian). Rule tanpa sumber = bug review.
- **Jangan mengarang keputusan.** Bila tugas menyentuh area di `docs/04-open-decisions-register.md` yang masih `OPEN` → tulis `TODO-DECISION(OD-xx)` di kode, catat di artefak ECC, dan **jangan mengimplementasikan pilihan bisnis** sendiri. Implementasi hanya boleh menyiapkan seam/konfigurasi default yang aman.
- **Jangan mengarang angka.** Nilai akuntansi, pajak, costing, threshold, spesifikasi hardware, dan kapasitas hanya boleh berasal dari dokumen SSoT atau keputusan tertulis. Tidak ada → tanya.
- **Verifikasi versi.** Sebelum menaikkan/menetapkan versi dependency, cek halaman resmi (jangan dari ingatan) dan catat linknya di ADR/laporan.
- **Fail-closed.** Bila konteks tidak cukup untuk melanjutkan dengan aman (incomplete input, unverifiable blocker, review tidak selesai), berhenti dengan status BLOCKED — jangan menebak dan jangan menandai selesai.
- **No silent approval.** Jangan pernah menandai plan/review/lulus produksi tanpa checklist yang benar-benar dijalankan.

## 5. Workflow wajib: ECC

Semua pekerjaan engineering (fitur, bug, refactor) berjalan melalui command OpenCode:

```
/ecc-prep <deskripsi|task-id>   → artefak 00-brief (konteks + sitasi + cek open decisions)
/ecc-plan <task-id>            → artefak 01-plan (Gate 1: plan disetujui sebelum kode)
/ecc-execute <task-id>         → implementasi + test sesuai plan, log eksekusi
/ecc-review <task-id>          → review adversarial berbasis evidence (blokir bila gagal)
/ecc-laporan <task-id>         → laporan akhir + lessons + Gate 2 (siap commit/PR)
```

Artefak tersimpan di `docs/ecc/<task-id>/`. Aturan lengkap: `docs/07-ecc-workflow.md`. Breakdown task **per modul/screen** (stage UI → API → INT, registry screen, urutan wave): `docs/08-execution-roadmap.md`. Dilarang menulis kode fitur di luar workflow ini kecuali: perbaikan typo, penjelasan/read-only, atau perintah eksplisit user yang menyatakan melewati ECC (catat di laporan).

## 6. Definition of Done (setiap tugas fitur/transaksi)

- [ ] Kode sesuai plan yang disetujui; deviasi tercatat di laporan.
- [ ] Unit test + integration test lulus; transaksi baru punya test state transition + idempotency.
- [ ] Permission/tenant-scope test ada untuk endpoint baru.
- [ ] Audit event ditulis untuk aksi sensitif (FR-100).
- [ ] Migration Alembic bersih (naik & turun / forward-only policy diikuti).
- [ ] Lint + type check + scan dependensi lulus di CI.
- [ ] Business rule baru menyebut ID sumber (FR/US/INV/OD/ADR).
- [ ] Dokumen diperbarui bila keputusan/contract berubah (dengan change log).
- [ ] `/ecc-review` berstatus APPROVE (tidak ada blocking finding).
- [ ] `/ecc-laporan` selesai + lessons dicatat.

## 7. Larangan mutlak (never list)

- Mengubah/menghapus posted transactions, stock ledger, journal, audit events.
- Menulis SQL dinamis dari input user atau dari output LLM.
- Memanggil provider AI (SDK) langsung dari modul fitur — hanya AI Gateway.
- Membuat tabel/kolom di luar Alembic migration, atau membuat per-customer schema.
- Meng-commit secret/credential; menaruh data produksi di environment dev.
- Menonaktifkan/melonggarkan test tenant-isolation, permission, atau idempotency untuk membuat test hijau.
- Meng-klaim "offline 100%", "akuntansi lengkap", "X concurrent users" di kode/docs/marketing.
- Menginstall dependency non-BSD/permissive tanpa cek lisensi (lihat kasus Redis → ADR-013).
- Auto-merge/deploy ke produksi tanpa review manusia.

## 8. Bahasa

- UI string: **Bahasa Indonesia** (struktur i18n-ready; PRD §7.5).
- Kode, identifier, komentar teknis: English.
- Dokumen: Indonesia atau English, konsisten per dokumen; never mix dalam satu kalimat user-facing.
- Laporan ECC untuk manusia: Bahasa Indonesia.

## 9. Struktur repo penting

```text
frontend/  app/(workspace)/{dashboard,sales,purchasing,inventory,finance,operations,reports,documents,ai,settings}
backend/   app/core/ · app/modules/{identity,workspace,master_data,sales,purchasing,inventory,finance,workflow,documents,reporting,ai,adaptive_config,audit,licensing} · app/shared/ · app/workers/ · migrations/ · tests/
docs/      ssot/ prd/ ard/ ux/(+ mockups/) adr/ api/ data-dictionary/ runbooks/ reviews/ ecc-templates/ ecc/ · 00..08 guides
.opencode/ commands/ (ecc-*) · agents/ (ecc-reviewer)
```

Modul backend: setiap module memiliki models, schemas, repository, service (use case), router, permissions, tests. Cross-module write hanya via public service interface (ARD §5.2).

## 10. Cara bertanya (escalation contract)

Bila membutuhkan keputusan yang tidak ada di dokumen:
1. Cek `docs/04-open-decisions-register.md` — bila OD terkait OPEN, tandai `TODO-DECISION(OD-xx)` dan stop untuk bagian itu.
2. Bila bukan OD: ajukan pertanyaan spesifik di artefak ECC (`OPEN QUESTIONS`) dengan opsi + rekomendasi + dampak, lalu lanjutkan bagian yang tidak diblokir.
3. Bila instruksi user meminta melanggar §3/§7: tolak dengan menyebut rule yang dilanggar dan tawarkan jalur sesuai aturan (mis. reversal, ADR baru, perubahan dokumen).
