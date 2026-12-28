# 00 — Document Map & Reading Order

> Dipakai oleh manusia dan agent. Agent: baca file ini sebelum dokumen lain; jangan memuat seluruh SSoT ke konteks kalau guide 01-07 sudah cukup untuk tugas tersebut.

## 1. Peta dokumen kanonis

| Layer | Dokumen | Path di repo | Versi | Status | Kapan dibaca agent |
|---|---|---|---|---|---|
| 1. SSoT | KERJAI Blueprint | `docs/ssot/KERJAI_Blueprint_SSoT_v2.2.md` | 2.2 | Proposed baseline (menunggu approval PO) | Saat mempertanyakan "mengapa"/batas produk/prinsip |
| 2 | PRD & User Stories | `docs/prd/KERJAI_PRD_User_Stories_v2.0.md` | 2.0 | Draft baseline | Saat implementasi FR/US, acceptance criteria, test strategy |
| 3 | ARD/Tech Stack | `docs/ard/KERJAI_ARD_Tech_Stack_v1.1.md` | 1.1 | Reviewed baseline (menunggu approval) | Saat memilih stack/struktur/pattern teknis |
| 3 | ADR per keputusan | `docs/adr/ADR-00x-<slug>.md` | bertambah | — | Saat menyentuh keputusan terkunci |
| 4 | Sitemap & User Flow | `docs/ux/KERJAI_Sitemap_User_Flow_v1.0.md` | 1.0 | Draft UX baseline | Saat membangun halaman/navigasi/flow |
| 4b | Mockup Stitch registry | `docs/ux/mockups/README.md` | — | dinamis | Saat membangun UI screen (referensi visual + snapshot) |
| 5a | Document Map | `docs/00-document-map.md` | — | aktif | Selalu (pertama) |
| 5b | Context Brief | `docs/01-context-brief.md` | — | aktif | Awal setiap sesi |
| 5c | Requirements Index | `docs/02-requirements-index.md` | — | aktif | Saat cari FR/US/prioritas/release |
| 5d | Invariants & Guardrails | `docs/03-invariants-guardrails.md` | — | aktif | Sebelum menulis/mereview kode |
| 5e | Open Decisions Register | `docs/04-open-decisions-register.md` | — | aktif | Saat tugas menyentuh area keputusan |
| 5f | API Conventions | `docs/05-api-conventions.md` | — | aktif | Saat membuat/mengubah endpoint |
| 5g | Testing Strategy | `docs/06-testing-strategy.md` | — | aktif | Saat menulis test/CI |
| 5h | ECC Workflow | `docs/07-ecc-workflow.md` | — | aktif | Saat menjalankan command /ecc-* |
| 5i | ECC Templates | `docs/ecc-templates/00-brief.md`, `01-plan.md`, `02-review.md`, `03-laporan.md` | — | aktif | Saat mengisi artefak ECC |
| 5j | Execution Roadmap | `docs/08-execution-roadmap.md` | 1.0 | aktif | Saat memulai/menjadwalkan task per modul/screen (pilih task card + stage UI/API/INT) |
| 6 | Review ARD | `docs/reviews/KERJAI_ARD_Review_v1.0.md` | 1.0 | final | Saat mempertanyakan keputusan ARD |
| 7 | Artefak ECC per tugas | `docs/ecc/<task-id>/` | — | dinamis | Saat melanjutkan tugas yang sama |
| 8 | Lessons learned | `docs/ecc/lessons.md` | — | dinamis | Awal sesi (append-only) |

## 2. Aturan precedence

1. Layer lebih tinggi menang: SSoT > PRD > ARD/ADR > UX > guides > kode.
2. Antar dokumen di layer sama: versi lebih baru menang untuk topik yang sama.
3. Konflik nyata (bukan salah baca): hentikan implementasi bagian itu, catat `CONFLICT` di artefak ECC, usulkan perubahan ke dokumen sumber (Blueprint §0.2: turunan tidak boleh diam-diam mengubah SSoT).
4. Dilarang "memperbaiki" dokumen SSoT langsung dari kode/tugas; perubahan dokumen = proposal tersendiri dengan change log.

## 3. Penempatan file di repo

```text
docs/
├── ssot/    ← Blueprint SSoT v2.2
├── prd/     ← PRD & User Stories v2.0
├── ard/     ← ARD/Tech Stack v1.1 (+ nanti ADR files di docs/adr/)
├── ux/      ← Sitemap & User Flow v1.0 + mockups/ (snapshot Stitch per screen)
├── adr/     ← satu keputusan per file (ARD v1.1 §16)
├── api/     ← konvensi API + snapshot OpenAPI
├── data-dictionary/ ← entitas kanonis (PRD §8) hingga physical schema dikunci
├── runbooks/ ← deployment, backup/restore, incident
├── reviews/ ← record review antar dokumen
├── ecc-templates/ ← template artefak ECC
├── ecc/     ← artefak per tugas + lessons.md
└── 08-execution-roadmap.md ← breakdown task ECC per modul/screen (UI → API → INT)
```

## 4. Change control

- Setiap dokumen punya tabel metadata (versi/tanggal/status) + bagian Change Log.
- Naikkan versi minor untuk perbaikan editorial, major untuk perubahan keputusan.
- Perubahan keputusan layer 1-3 memerlukan: proposal → review PO/teknis → change log → distribusi.
- Kit ini (`AGENTS.md`, `.opencode/`, `docs/00-08`) di-commit ke Git dan diperbarui bersama keputusan yang memengaruhinya.

## 5. Budget konteks agent (praktik)

1. Session baru: baca `AGENTS.md` (auto) + `docs/01-context-brief.md` + `docs/ecc/lessons.md`.
2. Tugas spesifik: baca guide yang relevan (02/03/04/05/06) — bukan seluruh SSoT.
2b. Task per modul/screen: baca `docs/08-execution-roadmap.md` §4-§6 (stage model + registry screen) dan `docs/ux/mockups/README.md` bila screen punya mockup Stitch.
3. Baca SSoT penuh hanya untuk: keputusan arsitektur baru, resolusi konflik, atau review dokumen.
4. Sitasi ID (FR/US/INV/OD/ADR) menggantikan copy-paste panjang dokumen ke konteks.
