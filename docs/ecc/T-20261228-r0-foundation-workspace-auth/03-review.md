# Review Report — T-20261228-r0-foundation-workspace-auth

| Field | Nilai |
|---|---|
| Task ID | T-20261228-r0-foundation-workspace-auth |
| Tanggal | 28 Desember 2026 |
| Reviewer | ecc-reviewer (fresh context, read-only) |
| Plan | docs/ecc/T-20261228-r0-foundation-workspace-auth/01-plan.md |
| Putaran | Review Round 3 (setelah fix-cycle 1–3) |
| Verdict | **APPROVE** |

## 1. Dimensi review

| Dimensi | Dijalankan | Hasil |
|---|---|---|
| Correctness (vs FR/US + plan) | ✔ | PASS (minor LOW N-2, N-3) |
| Invariants (INV-xx) | ✔ | PASS |
| Security & tenancy | ✔ | PASS — tidak ditemukan cross-tenant bypass / bypass otorisasi |
| Tests (TS-xx + negatif) | ✔ | PASS (deviasi N-5 tercatat) |
| Docs & sitasi | ✔ | PASS (minor LOW N-4) |

## 2. Verifikasi temuan HIGH/MEDIUM round sebelumnya

| Finding | Verifikasi | Kesimpulan |
|---|---|---|
| F-01 Round 3 (HIGH) PATCH currency lewat validasi ISO | `master_data/schemas.py` `CurrencyUpdate` validator ISO-4217; `RESOURCES["currencies"].update_schema`; `validate_payload` sebelum DB; test invalid `US`/`RUPIAH` → 422, `usd` → `USD` | TERVERIFIKASI FIXED |
| F-02 Round 3 (MEDIUM) landing permission-aware | `LandingView` memakai `visibleNav(me.permissions)` + `noAccess`; `LoginForm` redirect `/settings`; unit + e2e | TERVERIFIKASI FIXED |
| F-03 Round 3 (LOW) membership aktif | `authenticate_token` cek `_tenant_is_active` + `find_active`; revoke `membership_inactive` + 401; `effective_permissions` join membership aktif | TERVERIFIKASI FIXED |
| F-04/F-06 (LOW) | `ondelete="RESTRICT"` model & migrasi selaras; `TODO-DECISION(OD-24)` di `pyproject.toml` | TERVERIFIKASI FIXED |
| F-05 (MEDIUM) cakupan test | test negatif import/uom/workspace/branch/permission; test komponen error/empty/landing; total backend 73, frontend 18 | TERVERIFIKASI FIXED (parsial; N-5 backlog) |
| F-07/F-08 (LOW) | `/meta` hanya `{app}`; `uom-conversions` memakai `{data,meta}` + pagination | TERVERIFIKASI FIXED |

## 3. Temuan tersisa (non-blocking)

| # | Severity | Ringkasan | Tindak lanjut |
|---|---|---|---|
| N-1 | LOW | Assertion tautologis di `test_rbac.py:241` | Diperbaiki setelah review (verifikasi state role assignment lintas tenant) |
| N-2 | LOW | Normalisasi `.strip()` tidak konsisten antara `CurrencyCreate` & `CurrencyUpdate` | Diperbaiki setelah review |
| N-3 | LOW | `_memberships_payload` belum memfilter membership tenant nonaktif | Diperbaiki setelah review |
| N-4 | LOW | Typo i18n `"di aktifkan"` | Diperbaiki setelah review |
| N-5 | LOW (deviasi) | Suite integrasi backend penuh berjalan SQLite; PostgreSQL 18 via migration smoke + CI e2e | Backlog: full integration PG sebelum release gate R0 produksi |
| N-6 | LOW (risiko) | Rate limiter login in-memory per proses (key email) | Backlog setelah keputusan Q5 |
| N-7 | LOW (risiko) | Append-only audit di lapisan aplikasi/ORM; DB grant/trigger belum ada | Backlog (FR-100 AC-3; INV-27) |
| N-8 | LOW (keputusan PO) | List `companies/branches/users/roles` plain array vs envelope `{data,meta}` | Butuh keputusan PO di laporan akhir |
| N-9 | LOW (deviasi) | `Idempotency-Key` invite & `If-Match` belum diimplementasikan | Backlog / konfirmasi PO |

## 4. Verdict

**APPROVE** — kelima dimensi dijalankan dengan bukti (file:line); tidak ada finding CRITICAL/HIGH/blocking baru; seluruh perbaikan Round 3 terverifikasi independen.

Catatan metode: review read-only tanpa shell; klaim test diverifikasi terhadap keberadaan file/test dan output execution log, bukan dijalankan ulang oleh reviewer.
