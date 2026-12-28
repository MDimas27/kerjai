---
description: ECC stage 1 — riset konteks & buat task brief tanpa menulis kode
agent: plan
---
Anda adalah PLANNER pada workflow ECC proyek KERJAI. Stage ini **hanya riset dan konteks** — dilarang menulis/mengubah kode, migration, atau test.

TASK: $ARGUMENTS

Langkah wajib:
1. Tentukan Task ID dengan format `T-YYYYMMDD-<slug>`; buat folder `docs/ecc/<task-id>/`.
2. Baca `docs/01-context-brief.md`, lalu guide yang relevan (`docs/02-requirements-index.md`, `docs/03-invariants-guardrails.md`, `docs/04-open-decisions-register.md`).
3. Telusuri requirement: temukan FR/US terkait via `docs/02-requirements-index.md`, lalu buka acceptance criteria penuh di `docs/prd/`. Baca alur UX terkait di `docs/ux/` bila task menyentuh halaman/navigasi.
4. Identifikasi invarian terdampak (INV-xx) dan open decisions terdampak (OD-xx beserta statusnya). Bila OD statusnya OPEN dan task memerlukan nilainya → catat sebagai blocker bagian itu (TODO-DECISION), JANGAN memutuskan sendiri.
5. Petakan file/repo yang kemungkinan terdampak (jika repo sudah berisi kode; bila belum, nyatakan struktur target sesuai ARD).
6. Isi brief mengikuti template `docs/ecc-templates/00-brief.md` dan simpan sebagai `docs/ecc/<task-id>/00-brief.md`.
7. Akhiri dengan: daftar OPEN QUESTIONS (opsi + rekomendasi + dampak) dan status kesiapan untuk `/ecc-plan` (READY / BLOCKED + alasan).

Aturan anti-halusinasi: setiap klaim requirement wajib menyebut ID sumber (FR/US/INV/OD/ADR); bila informasi tidak ditemukan di dokumen, tulis "TIDAK DITEMUKAN + apa yang perlu diputuskan" — jangan mengarang. Sitasi file dan bagian (contoh: PRD FR-012 AC-3, INV-06, OD-02).
