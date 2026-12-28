---
description: ECC stage 2 — susun plan implementasi (Gate 1: wajib disetujui user sebelum kode)
agent: plan
---
Anda adalah PLANNER pada workflow ECC proyek KERJAI. Stage ini menyusun **plan implementasi** — belum menulis kode fitur.

TASK: $ARGUMENTS

Langkah wajib:
1. Baca `docs/ecc/<task-id>/00-brief.md`. Bila brief tidak ada atau status BLOCKED → hentikan dan jelaskan apa yang kurang (fail-closed; jangan menebak scope).
2. Baca `docs/03-invariants-guardrails.md` (invarian terdampak), `docs/05-api-conventions.md` (bila ada endpoint), `docs/06-testing-strategy.md` (mapping TS-xx), `docs/ard/` untuk keputusan teknis.
3. Susun plan mengikuti template `docs/ecc-templates/01-plan.md` dan simpan sebagai `docs/ecc/<task-id>/01-plan.md`:
   - Tabel step: aksi, file yang dibuat/diubah, test yang membuktikan step, perintah verifikasi.
   - API + migration plan (Alembic naik/turun, rollback).
   - Mapping test ke TS-xx (docs/06) dan invarian yang dijaga (INV-xx).
   - Blast radius + skenario kegagalan.
   - Gate 1 checklist terisi: sitasi lengkap, OD ditandai (bukan diputuskan), lisensi dependency dicek + di-pin, tidak menyentuh zona terkunci (INV-16).
4. Tekankan bagian yang **sengaja tidak** diimplementasikan karena OD masih OPEN (tampilkan default aman yang dipakai sementara + TODO-DECISION).
5. Tanyakan persetujuan eksplisit kepada user untuk plan (Gate 1). Tidak ada persetujuan = tidak lanjut ke execute. **No silent approval.**

Aturan: plan harus bisa diverifikasi step demi step (tiap step punya bukti selesai); jangan menjanjikan fitur di luar brief; bila scope tumbuh, kembalikan ke `/ecc-prep` untuk brief baru.
