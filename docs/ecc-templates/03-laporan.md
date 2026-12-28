# Laporan Task — {{TASK_ID}}

| Field | Nilai |
|---|---|
| Task ID | {{…}} |
| Tanggal selesai | {{…}} |
| Review | APPROVE (03-review.md, {{tanggal}}) |
| Stage | LAPORAN (Gate 2) |
| Status | GATE 2 READY / GATE 2 HOLD |

## 1. Ringkasan
{{4-6 kalimat: apa yang dibangun, untuk requirement apa, hasil akhir}}

## 2. Requirement terpenuhi
| Ref | Acceptance criteria | Bukti (test/file) |
|---|---|---|

## 3. Files changed
| Modul | File | Jenis (new/modify/migration) |
|---|---|---|

## 4. Bukti kualitas
| Item | Hasil |
|---|---|
| Unit test | {{n lulus}} |
| Integration test | {{…}} |
| TS-xx mapping | {{…}} |
| Lint/type check | {{…}} |
| Dependency scan | {{…}} |
| Migration (naik/turun) | {{…}} |

## 5. Deviasi dari plan
| Deviasi | Alasan | Dampak |
|---|---|---|

## 6. TODO-DECISION & open decisions
| OD | Status | Default aman di kode | Perlu keputusan sebelum |
|---|---|---|---|

## 7. Sisa risiko & tindak lanjut
- …

## 8. Lessons (disalin ke docs/ecc/lessons.md)
`{{tanggal}} | {{task-id}} | {{pelajaran}} | {{tindakan}}`

## 9. Gate 2 checklist
- [ ] /ecc-review = APPROVE
- [ ] DoD AGENTS.md §6 lulus (item per item dicentang di bawah)
- [ ] Audit event untuk aksi sensitif ada
- [ ] Dokumen diperbarui bila contract berubah
- [ ] Tidak ada blocking TODO-DECISION untuk merge
- [ ] Menunggu persetujuan manusia untuk commit/PR (no silent approval)
