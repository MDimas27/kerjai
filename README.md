# KERJAI OpenCode Kit — Dokumentasi & Workflow ECC untuk Coding Agent

> Kit ini merapikan dokumen SSoT KERJAI menjadi struktur repo yang siap dikonsumsi **OpenCode** (dan agent lain yang memahami `AGENTS.md`), lengkap dengan workflow **ECC — Everything Claude Code (Affaan Mustafa)** yang diadaptasi ke 5 command OpenCode: `/ecc-prep` → `/ecc-plan` → `/ecc-execute` → `/ecc-review` → `/ecc-laporan`.

## 1. Isi kit

```text
KERJAI-opencode-kit/
├── README.md                     ← file ini (cara pasang & pakai)
├── AGENTS.md                     ← rules otomatis dibaca OpenCode (anti-halusinasi, invarian, DoD)
├── .opencode/
│   ├── commands/
│   │   ├── ecc-prep.md           ← /ecc-prep   : riset konteks + brief (tanpa kode)
│   │   ├── ecc-plan.md           ← /ecc-plan   : plan implementasi (Gate 1)
│   │   ├── ecc-execute.md        ← /ecc-execute: implementasi + test per step
│   │   ├── ecc-review.md         ← /ecc-review : review adversarial fail-closed
│   │   └── ecc-laporan.md        ← /ecc-laporan: laporan akhir + lessons (Gate 2)
│   └── agents/
│       └── ecc-reviewer.md       ← subagent read-only untuk review konteks-baru
└── docs/
    ├── 00-document-map.md        ← peta dokumen + precedence + change control
    ├── 01-context-brief.md       ← konteks proyek 2 menit (untuk tiap sesi)
    ├── 02-requirements-index.md  ← lookup 51 FR + 30 US + release
    ├── 03-invariants-guardrails.md ← katalog 35 invarian + release gates
    ├── 04-open-decisions-register.md ← 24 keputusan terbuka (jangan diisi asumsi)
    ├── 05-api-conventions.md     ← konvensi API/ai contract/error envelope
    ├── 06-testing-strategy.md    ← 14 critical suites + golden dataset + CI
    ├── 07-ecc-workflow.md        ← metodologi ECC versi KERJAI
    ├── 08-execution-roadmap.md   ← breakdown task ECC per modul/screen (stage UI → API → INT + registry screen + wave)
    ├── ecc-templates/            ← 00-brief, 01-plan, 02-review, 03-laporan
    ├── reviews/                  ← KERJAI_ARD_Review_v1.0.md (hasil review ARD)
    ├── ard/                      ← KERJAI_ARD_Tech_Stack_v1.1.md (ARD rapih + revisi review)
    ├── ssot/                     ← Blueprint SSoT v2.2 (kanonis)
    ├── prd/                      ← PRD & User Stories v2.0 (kanonis)
    └── ux/                       ← Sitemap & User Flow v1.0 (kanonis) + mockups/ (registry snapshot mockup Google Stitch)
```

## 2. Cara pasang ke repo

Prasyarat: repo `kerjai/` (masih kosong/awal juga boleh), OpenCode terinstall.

```bash
# dari dalam folder repo kerjai/
cp -r /path/KERJAI-opencode-kit/AGENTS.md .
cp -r /path/KERJAI-opencode-kit/.opencode .
cp -r /path/KERJAI-opencode-kit/docs .
git add AGENTS.md .opencode docs && git commit -m "docs: KERJAI OpenCode kit + ECC workflow"
```

OpenCode otomatis memuat `AGENTS.md` sebagai project rules, menemukan command di `.opencode/commands/`, dan agent di `.opencode/agents/`. (Legacy `.opencode/command/` singular juga didukung, tapi kit ini memakai `commands/` sesuai docs resmi.)

## 3. Cara mulai bekerja (untuk agent & manusia)

1. Session baru → agent baca `AGENTS.md` (otomatis) + `docs/01-context-brief.md` + `docs/ecc/lessons.md` (bila ada).
2. Ajukan tugas melalui ECC:
   - `/ecc-prep buat goods receipt module sesuai FR-013`
   - review brief → `/ecc-plan <task-id>` → setujui plan (Gate 1)
   - `/ecc-execute <task-id>` → `/ecc-review <task-id>` → perbaiki bila BLOCK
   - `/ecc-laporan <task-id>` → Gate 2 → commit/PR manual
3. Aturan emas: **plan disetujui dulu baru kode**; review gagal = fail-closed; keputusan OPEN tidak boleh diisi asumsi (lihat `docs/04`).
4. Pengembangan **per modul/screen** (mis. mulai dari mockup Stitch): pilih screen di `docs/08-execution-roadmap.md` §6 → isi screen task card (§9) → `/ecc-prep` per stage (`-ui` → `-api` → `-int`, masing-masing satu siklus ECC penuh). Mockup Stitch didaftarkan di `docs/ux/mockups/README.md`.

## 4. Hasil review ARD (ringkas)

- Verdict: **SESUAI sebagai baseline** — tidak ada konflik dengan Blueprint/PRD/Sitemap; 12 titik kesesuaian SSoT terpenuhi.
- Klaim versi terverifikasi benar: Next.js 16 Active LTS (17 belum rilis), PostgreSQL 19 rilis 19 Nov 2026 (baseline 18 tetap tepat).
- Revisi diterapkan pada ARD v1.1: lisensi job queue (Valkey BSD vs Redis RSAL/SSPL/AGPL → ADR-013), Python 3.14 (3.13 sudah security-only), AI answer contract diselaraskan ke PRD §9.5, golden dataset + license stub masuk Phase 2, konvensi file ADR, policy mobile & bahasa.
- Detail: `docs/reviews/KERJAI_ARD_Review_v1.0.md`; hasil revisi: `docs/ard/KERJAI_ARD_Tech_Stack_v1.1.md`.

## 5. Pemeliharaan

- Dokumen kanonis (ssot/prd/ard/ux) punya change log masing-masing; naikkan versi saat keputusan berubah.
- `docs/ecc/lessons.md` append-only; pelajaran berulang → naikkan jadi rule/ADR.
- `docs/04-open-decisions-register.md` adalah tabel hidup: saat OD ditutup, tulis keputusan + rujukan ADR + tanggal, lalu sinkronkan dokumen sumber.
- `docs/ux/mockups/README.md` diperbarui setiap menambah/ekspor ulang mockup Stitch; snapshot PNG disimpan per Screen ID.
- Versi dependency selalu diverifikasi ulang ke halaman resmi sebelum release (aturan pinning ARD).

## 6. Sumber metode

- ECC (Everything Claude Code) — Affaan Mustafa: https://github.com/affaan-m/ecc (agents, skills, memory, commands, hooks, rules; dua gerbang approval; fail-closed review). Adaptasi KERJAI: `docs/07-ecc-workflow.md`.
- OpenCode docs: https://opencode.ai/docs/commands · https://opencode.ai/docs/rules · https://opencode.ai/docs/agents
