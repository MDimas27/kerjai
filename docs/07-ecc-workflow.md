# 07 — ECC Workflow (Everything Claude Code, diadaptasi untuk KERJAI × OpenCode)

> Metode: **ECC (Everything Claude Code)** oleh Affaan Mustafa — open-source agent harness (repo `github.com/affaan-m/ecc`) yang mengubah coding agent menjadi "tim engineering" terkoordinasi: specialized agents, skills, persistent memory, slash commands, hooks, rules; filosofi kerja `plan → test → implement → review → verify → remember → improve`. Dokumen ini mendefinisikan **adaptasi resmi KERJAI**: 5 command OpenCode (`/ecc-prep`, `/ecc-plan`, `/ecc-execute`, `/ecc-review`, `/ecc-laporan`) dengan dua gerbang kualitas dan kontrak fail-closed, dipadatkan dengan invarian ERP KERJAI.

## 1. Pipeline

```text
Request (user/PO)
   │
   ├─ /ecc-prep      ── riset konteks, sitasi requirement, cek open decisions
   │    └ artefak: docs/ecc/<task-id>/00-brief.md
   │
   ├─ /ecc-plan      ── [GATE 1] plan disetujui sebelum satu baris kode fitur
   │    └ artefak: 01-plan.md (+ persetujuan user)
   │
   ├─ /ecc-execute   ── implementasi + test sesuai plan; log per step; deviasi dicatat
   │    └ artefak: 02-execution-log.md (di bagian akhir plan file atau file terpisah)
   │
   ├─ /ecc-review    ── review adversarial berbasis evidence; fail-closed
   │    └ artefak: 03-review.md (verdict APPROVE / BLOCK + findings)
   │
   └─ /ecc-laporan   ── [GATE 2] laporan akhir + lessons + status siap commit/PR
        └ artefak: 04-laporan.md + append docs/ecc/lessons.md
```

Task ID konvensi: `T-YYYYMMDD-<slug>` (contoh `T-20261228-goods-receipt`). Satu task = satu folder artefak.

## 2. Peran & pemisahan konteks (role-based agents, inti ECC)

| Peran | Siapa | Konteks | Hak |
|---|---|---|---|
| Orchestrator | Primary agent (build) | Koordinasi, tidak menulis langsung saat mode orchestrasi | Semua |
| Planner | Command `agent: plan` | Read-only repo + docs | Tanpa edit kode |
| Worker | Command ecc-execute (build) | Plan + file terdampak | Edit sesuai plan |
| Reviewer | Subagent `ecc-reviewer` (`.opencode/agents/`) | **Fresh context** + diff + checklist invarian | Read-only (deny edit/shell) |
| Reporter | Command ecc-laporan | Artefak seluruh task | Menulis artefak saja |

Prinsip ECC yang dipertahankan: reviewer berjalan dengan **konteks baru** (fresh context) agar review tidak bias oleh niat implementer; temuan CRITICAL/HIGH diverifikasi independen; review gagal/ragu = **fail-closed** (tidak bisa terlihat lulus bila tidak lengkap); tidak ada silent approval (Gate 1 & Gate 2 butuh persetujuan manusia).

## 3. Kontrak fail-closed (anti-halusinasi)

1. Input tidak lengkap/invalid → status `BLOCKED`, bukan tebakan.
2. Blocker yang tidak dapat diverifikasi → tetap blocking.
3. Refutasi ber-confidence rendah → tetap blocking.
4. Review tidak selesai → tidak boleh ditandai APPROVE.
5. Plan disetujui tanpa bukti checklist → Gate 1 dianggap gagal.
6. Sitasi wajib: setiap klaim/keputusan merujuk `FR/US/INV/OD/ADR`; tanpa sumber = temuan review.

## 4. Artefak & template

| Artefak | Template | Isi minimum |
|---|---|---|
| 00-brief.md | `docs/ecc-templates/00-brief.md` | Task ID, sumber request, FR/US/OD/INV terkait, scope in/out, file terdampak, acceptance criteria, risiko, open questions |
| 01-plan.md | `docs/ecc-templates/01-plan.md` | Step tabel (aksi/file/test), API+migration plan, mapping TS-xx, rollback, blast radius, gate checklist |
| 02-execution | (di plan/log) | Per step: file berubah, test dijalankan + hasil, deviasi |
| 03-review.md | `docs/ecc-templates/02-review.md` | Dimensi (correctness, invariants, security/tenancy, tests, docs), findings (severity + evidence file:line), verification, verdict |
| 04-laporan.md | `docs/ecc-templates/03-laporan.md` | Ringkasan, refs, files changed, bukti test, deviasi, OD terangkat, lessons, sisa risiko, status Gate 2 |
| lessons.md | append-only | Satu entri per pelajaran: konteks → pelajaran → aturan baru/rekomendasi |

## 5. Per-stage rules

### /ecc-prep
- Baca: `01-context-brief` → guide yang relevan (02/03/04) → FR/US di PRD.
- Output brief **harus** memuat: daftar OD terdampak + statusnya; invarian terdampak; batasan release.
- Dilarang menulis kode. Bila task tidak jelas → kembalikan pertanyaan, jangan mengarang scope.

### /ecc-plan
- Plan memecah pekerjaan menjadi step kecil yang bisa diverifikasi; setiap step punya bukti selesai (test/command).
- Gate 1 checklist: semua sitasi ada; OD ditandai bukan diputuskan; migration + rollback ada; test mapping TS-xx lengkap; blast radius disebut.
- User wajib menyetujui plan (jawaban eksplisit) sebelum execute — **no silent approval**.

### /ecc-execute
- Kerjakan sesuai plan; perubahan di luar plan → catat sebagai `DEVIATION` + alasan; deviasi besar = kembali ke plan.
- Jalankan test setiap step (plan → test → implement → verify; filosofi ECC).
- Commit kecil + pesan menyebut task ID + FR/US.
- Dilarang: menonaktifkan test, menambah dependency tanpa cek lisensi/pin, menyentuh zona terkunci (INV-16).

### /ecc-review
- Reviewer fresh context membaca: plan, diff, checklist invarian (docs/03), API checklist (docs/05 §9), test mapping (docs/06).
- Dimensi wajib: correctness, invariants, security/tenancy, tests, docs. Temuan: severity (CRITICAL/HIGH/MEDIUM/LOW) + evidence (file:line) + saran.
- Verdict `APPROVE` hanya bila: semua dimensi dijalankan, tidak ada blocking finding, semua temuan punya evidence. Selain itu `BLOCK` + rekap perbaikan.
- Review dapat mengulang maksimal N siklus fix→review sesuai kesepakatan; tetap gagal = eskalasi ke manusia.

### /ecc-laporan
- Laporan Bahasa Indonesia, padat, berbasis bukti (jumlah test, hasil CI, file).
- Append `lessons.md` (format: tanggal | task | pelajaran | tindakan).
- Gate 2 checklist: review APPROVE, DoD AGENTS.md §6 lulus, dokumen diperbarui, sisa OD tercantum.
- Setelah Gate 2 disetujui manusia → commit/PR; dilarang auto-merge/deploy.

## 6. Memory & akumulasi modal (persistent memory, inti ECC)

- `docs/ecc/lessons.md` = memori lintas sesi; dibaca di awal sesi (lihat `00-document-map.md` §5).
- `docs/ecc/<task-id>/` = rekaman kerja yang dapat diinspeksi task lain.
- Pelajaran yang berulang ≥2× layak naik status: menjadi rule baru di AGENTS.md/guide (dengan change log) atau ADR — jangan biarkan pengetahuan hanya hidup di percakapan.

## 7. Kapan TIDAK memakai ECC

- Pertanyaan read-only / penjelasan kode.
- Perbaikan typo/doc kecil tanpa perubahan perilaku (tetap catat satu baris di laporan berikutnya bila ada).
- User eksplisit meminta melewati ECC untuk operasi terbatas → jalankan, catat di `docs/ecc/waivers.md` dengan alasan + cakupan.
- Semua perubahan pada: transaksi domain, permission, migration, AI tools, config schema → **wajib ECC penuh**.

## 8. Referensi metode

- ECC — Everything Claude Code (Affaan Mustafa): https://github.com/affaan-m/ecc — komponen: agents, skills, memory, commands, hooks, rules; workflow `plan → test → implement → review → verify → remember → improve`; dua gerbang (plan approval, commit/publish approval); fail-closed review.
- Adaptasi KERJAI: nama command, artefak, gate checklist, dan fail-closed contract di dokumen ini disesuaikan dengan invarian ERP (INV-01…35) dan release gates PRD §10.3.
