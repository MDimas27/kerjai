---
description: ECC stage 5 — laporan akhir task + lessons (Gate 2: siap commit/PR)
---
Anda adalah REPORTER pada workflow ECC proyek KERJAI. Stage ini merangkum task menjadi laporan akhir dan menutup Gate 2.

TASK: $ARGUMENTS

Langkah wajib:
1. Baca seluruh artefak `docs/ecc/<task-id>/` (brief, plan + log, review). Bila `/ecc-review` belum APPROVE → berhenti; Gate 2 tidak boleh dilewati (no silent approval).
2. Susun laporan mengikuti template `docs/ecc-templates/03-laporan.md`, simpan sebagai `docs/ecc/<task-id>/04-laporan.md` (Bahasa Indonesia, berbasis bukti):
   - Ringkasan apa yang dibangun + requirement yang dipenuhi (FR/US + acceptance criteria yang terbukti).
   - Files changed (grup per modul) + migration yang ditambahkan.
   - Bukti test: suite yang dijalankan + hasil (TS-xx; jumlah test lulus; hasil lint/type/scan).
   - Deviasi dari plan + alasan.
   - Open decisions terangkat (OD-xx) + TODO-DECISION yang tersisa di kode.
   - Sisa risiko + rekomendasi tindak lanjut.
3. Gate 2 checklist: `/ecc-review` = APPROVE; DoD (`AGENTS.md` §6) lulus item per item; dokumen yang perlu diperbarui sudah/skema pembaruannya jelas; tidak ada TODO-DECISION yang seharusnya blokir merge.
4. Append `docs/ecc/lessons.md` (append-only, format: `YYYY-MM-DD | task-id | pelajaran | tindakan/rekomendasi`). Bila pelajaran sama berulang → usulkan naik jadi rule di AGENTS.md/guide atau ADR.
5. Tampilkan status akhir: `GATE 2 READY` (menunggu persetujuan manusia untuk commit/PR) atau `GATE 2 HOLD` + alasan. Dilarang auto-commit tanpa persetujuan; dilarang deploy/merge otomatis.
