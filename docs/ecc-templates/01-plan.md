# Implementation Plan — {{TASK_ID}}

| Field | Nilai |
|---|---|
| Task ID | {{…}} |
| Tanggal | {{…}} |
| Brief | docs/ecc/{{task-id}}/00-brief.md |
| Stage | PLAN (Gate 1) |
| Status | MENUNGGU PERSUTUJUAN / DISETUJUI (oleh, tanggal) |

## 1. Ringkasan pendekatan
{{3-5 kalimat: pola yang dipakai, mengapa sesuai ARD}}

## 2. Step plan
| # | Step | File | Test/bukti | Perintah verifikasi |
|---|---|---|---|---|
| 1 | … | … | … | `pytest …` |

## 3. API & data plan
- Endpoint baru/diubah (konvensi docs/05): …
- Migration Alembic: {{naik/turun, rollback}} …
- Perubahan kontrak yang berdampak: …

## 4. Mapping test → TS-xx (docs/06)
| TS | Suite | Bagaimana dipenuhi di task ini |
|---|---|---|

## 5. Invarian yang dijaga (docs/03)
| INV | Cara dijaga/test |
|---|---|

## 6. TODO-DECISION (OD masih OPEN)
| OD | Default aman dipakai | Lokasi kode |
|---|---|---|

## 7. Blast radius & rollback
- Bagian yang terdampak: …
- Rollback: {{git/migration/feature flag}} …

## 8. Gate 1 checklist
- [ ] Semua sitasi FR/US/INV/OD/ADR lengkap
- [ ] OD ditandai TODO-DECISION, bukan diputuskan sendiri
- [ ] Dependency: pin version + lisensi dicek
- [ ] Tidak menyentuh zona terkunci (INV-16)
- [ ] Mapping TS-xx lengkap
- [ ] Rollback terdefinisi
- [ ] Tidak ada scope di luar brief

## 9. Execution Log (diisi saat /ecc-execute)
| Step | Status | File berubah | Test + hasil | Catatan/deviasi |
|---|---|---|---|---|
