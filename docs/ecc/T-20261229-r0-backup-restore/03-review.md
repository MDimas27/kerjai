# Review Report — T-20261229-r0-backup-restore

| Field | Nilai |
|---|---|
| Task ID | T-20261229-r0-backup-restore |
| Tanggal | 29 Desember 2026 |
| Reviewer | ecc-reviewer (fresh context, read-only) |
| Plan | `docs/ecc/T-20261229-r0-backup-restore/01-plan.md` |
| Putaran | Round 1 (BLOCK) → fix (`0f57b28`) → Round 2 (APPROVE) → fix `ca49c25` → Verifikasi lanjutan (APPROVE) |
| Verdict akhir | **APPROVE** |

## 1. Round 1 — Verdict BLOCK

| # | Severity | Temuan | Blocking? |
|---|---|---|---|
| F-01 | HIGH | Restore drill hanya mengecek keberadaan file dump; tidak me-restore/memvalidasi database; klaim `database_restored: true`/`integrity: passed` tidak akurat (TS-13) | **YA** |
| F-02 | MEDIUM | Password PostgreSQL diteruskan via argv `pg_dump` (terbaca proses lain) | Tidak |
| F-03 | LOW | Arsip plaintext tetap tersimpan saat enkripsi belum dikonfigurasi tanpa pembatasan permission | Tidak |
| F-04 | LOW | `get_status` menandai `OK` hanya dari `status == VERIFIED` tanpa syarat `ENCRYPTED` (beda dengan health) | Tidak |
| F-05 | LOW | Replay `Idempotency-Key` tidak terikat scope pemanggil | Tidak |
| F-06 | LOW | Race unique key → 409 `DUPLICATE_CODE`, bukan `IDEMPOTENCY_CONFLICT`/replay | Tidak |
| F-07 | LOW | Tipe manifest tidak valid → exception di luar handler (500) | Tidak |
| F-08 | LOW | Data dictionary §6 masih menyebut `backup` sebagai `NOT_CONFIGURED` tetap | Tidak |
| F-09 | LOW | Mock health stale (`backup: NOT_CONFIGURED`, `alembic_head: 0008_documents`) dan tidak ada contract test handler backup | Tidak |
| F-10 | LOW | Cakupan negatif: 401 restore-drill belum diuji; assertion e2e terlalu generik | Tidak |

## 2. Perbaikan Round 1 (`0f57b28`)

- F-01: `drill.py` memvalidasi database hasil ekstrak (SQLite `PRAGMA integrity_check` read-only; PostgreSQL `pg_restore --list`, fail-closed bila `pg_restore` tidak tersedia); manifest menyimpan `database.{engine,size_bytes,checksum_sha256}`; checksum dump diverifikasi di `verify.py` dan `drill.py`; test negatif dump rusak/checksum salah/tipe manifest salah; `result_summary.database_validation`.
- F-02: `PGPASSWORD` via env, URL tanpa password, `--no-password`, test memastikan password tidak di argv.
- F-03: `chmod` root backup `0700` dan arsip `0600` (best-effort); risiko dicatat runbook.
- F-04: `get_status` `OK` hanya bila `VERIFIED` + `ENCRYPTED`; test ditambahkan.
- F-05: replay terikat `workspace_id`/`company_id` + kind; lintas scope/kind → `409 IDEMPOTENCY_CONFLICT`; test.
- F-06: `IntegrityError` saat insert → rollback + lookup → replay/konflik; test race.
- F-07: validasi tipe manifest defensif + verify dibungkus `try/except` di service.
- F-08/F-09/F-10: docs §6, mock `DEGRADED` + `alembic_head=0009_backup_run`, contract test, 401 restore-drill, assertion e2e spesifik.

## 3. Round 2 — Verdict APPROVE

Seluruh F-01..F-10 terverifikasi diperbaiki; tidak ada regresi; S-6 tetap BLOCKED (OQ1) dan tidak ada dependency baru. Temuan non-blocking:

| # | Severity | Temuan | Status |
|---|---|---|---|
| R2-1 | MEDIUM | URL `pg_dump` mempertahankan scheme SQLAlchemy `postgresql+psycopg://` (libpq menolak) | FIXED `ca49c25` |
| R2-2 | LOW | Nilai `database.file`/`doc.path` manifest belum divalidasi terhadap `..`/absolut | FIXED `ca49c25` |
| R2-3 | LOW | Cabang `pg_restore` belum diuji | FIXED `ca49c25` |
| R2-4 | LOW | `verify` memuat dump penuh ke memori | FIXED `ca49c25` |
| R2-5 | LOW | `checksum_sha256` dump opsional di manifest | FIXED `ca49c25` |
| R2-6 | LOW | Runbook belum menyebut field manifest/`result_summary` baru | FIXED `ca49c25` |
| R2-7 | LOW | Filter `kind`/`status` bebas string (bukan 422) | FIXED `ca49c25` |

## 4. Verifikasi lanjutan `ca49c25`

R2-1..R2-7 terverifikasi FIXED; tidak ada temuan baru CRITICAL/HIGH/MEDIUM; S-6 tetap BLOCKED (OQ1); guard fail-closed aktif (`encryption_status=NONE`, `status=FAILED`, `TODO-DECISION(OQ1)`); tanpa dependency baru (INV-32). Dua nitpick kosmetik LOW non-blocking dicatat: assertion `"user" not in joined` vacuous di test `pg_dump` (N-1); checksum dokumen string kosong tidak ditolak eksplisit tetapi tetap gagal mismatch hash (N-2).

**Verdict akhir: APPROVE** — siap `/ecc-laporan` dengan residual S-6 BLOCKED (OQ1).

## 5. Round 3 — Review S-6 (APPROVE)

- **Verdict:** APPROVE (`1bc90c7` S-6); nol temuan CRITICAL/HIGH; verifikasi independen PyPI untuk `cryptography==51.0.1` (versi, `license_expression = Apache-2.0 OR BSD-3-Clause`, syarat Python, dua sha256 wheel cocok dengan ADR-014 §2.2 dan plan §16).
- **Temuan non-blocking R3-1..R3-8** ditutup di commit `2870637` dan dikonfirmasi APPROVE: pyproject sinkron (R3-1), CI e2e pasang `postgresql-client-18` (R3-2), docs/komentar basi dibersihkan (R3-3), cleanup e2e ter-scope + global teardown (R3-4), mock restore-drill sinkron kontrak (R3-5), drill wajib checksum arsip terenkripsi + plaintext (R3-6), key file atomik 0600 + tolak overwrite (R3-7), unlink plaintext fail-closed (R3-8).
- **Checklist S-6:** dependency pinned + lisensi tercatat; AES-256-GCM AEAD (nonce 12B, tag 16B, AAD, streaming); key di luar `backup_root`; backup `VERIFIED`+`ENCRYPTED`; drill decrypt + validasi DB + audit `decrypt`; key recovery salinan key teruji; ADR-014 + runbook + data dictionary; tanpa klaim RPO/RTO (OD-08/OD-20 tetap OPEN). Verdict akhir: **APPROVE**.

Nitpick non-blocking: baris §8 OQ6 di plan masih menulis formula `VERIFIED→OK` (kode/test `VERIFIED+ENCRYPTED`); dirapikan di laporan. R3-8 belum punya test negatif khusus kegagalan `unlink` (inspeksi kode; opsional follow-up).
