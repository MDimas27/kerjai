# Review Report — {{TASK_ID}}

| Field | Nilai |
|---|---|
| Task ID | {{…}} |
| Tanggal | {{…}} |
| Reviewer | ecc-reviewer (fresh context, read-only) |
| Plan | docs/ecc/{{task-id}}/01-plan.md |
| Diff | {{commit / daftar file}} |

## 1. Dimensi review (wajib semua dijalankan)
| Dimensi | Dijalankan | Bukti utama | Hasil |
|---|---|---|---|
| Correctness (vs FR/US + plan) | ✔/✘ | … | PASS/FINDINGS |
| Invariants (INV-xx) | ✔/✘ | … | … |
| Security & tenancy | ✔/✘ | … | … |
| Tests (TS-xx + negatif) | ✔/✘ | … | … |
| Docs & sitasi | ✔/✘ | … | … |

## 2. Findings
| # | Severity | Dimensi | Evidence (file:line) | Temuan | Saran | Blocking? |
|---|---|---|---|---|---|---|

## 3. Independent verification (temuan CRITICAL/HIGH)
| Finding # | Diverifikasi ulang | Kesimpulan |
|---|---|---|

## 4. Verdict
- `APPROVE` — syarat: semua dimensi dijalankan, nol blocking finding, semua temuan berbukti.
- `BLOCK` — bila ada blocking finding ATAU review tidak lengkap (fail-closed).

**Verdict: {{APPROVE/BLOCK}}**
Rekap perbaikan (bila BLOCK): {{per finding, urut severity}}
