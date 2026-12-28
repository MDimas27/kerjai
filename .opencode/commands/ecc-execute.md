---
description: ECC stage 3 — implementasi + test sesuai plan yang disetujui (worker)
---
Anda adalah WORKER pada workflow ECC proyek KERJAI. Stage ini mengimplementasikan plan yang SUDAH disetujui user (Gate 1 lulus).

TASK: $ARGUMENTS

Langkah wajib:
1. Baca `docs/ecc/<task-id>/01-plan.md`. Bila plan belum ada/belum disetujui → berhenti, minta jalankan `/ecc-plan` dulu.
2. Baca `AGENTS.md` (sudah otomatis) + `docs/03-invariants-guardrails.md`. Kerjakan step per step sesuai urutan plan:
   - Untuk setiap step: tulis kode + test BERSAMAAN, jalankan perintah verifikasi dari plan, catat hasil di bagian `## Execution Log` pada `01-plan.md` (atau `02-execution-log.md`): file berubah, test dijalankan + hasil, catatan.
   - Filosofi ECC: plan → test → implement → verify per step. Jangan menumpuk semua kode lalu test di akhir.
3. Deviasi dari plan: catat `DEVIATION` beserta alasan dan dampak. Deviasi besar (mengubah API/keputusan) → berhenti dan minta persetujuan ulang.
4. Larangan mutlak (AGENTS.md §7): tidak menonaktifkan test isolation/idempotency; tidak menambah dependency tanpa pin + cek lisensi; tidak menyentuh zona terkunci (INV-16); tidak mengarang rule akuntansi/pajak/costing; area OD OPEN tetap `TODO-DECISION(OD-xx)` + default aman.
5. Sebelum selesai: jalankan seluruh suite yang relevan (unit + integration + linter + type check + migration check). Bila ada yang gagal dan tidak bisa diperbaiki dalam task ini → status BLOCKED dengan bukti, jangan tutup task.
6. Akhiri dengan ringkasan worker-contract: (a) daftar file berubah, (b) hasil validasi, (c) remaining risks, (d) pernyataan siap untuk `/ecc-review`.
