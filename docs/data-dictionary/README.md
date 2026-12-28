# data-dictionary — Entitas R0 Foundation (T-20261228-r0-foundation-workspace-auth)

> Kanonik logis: PRD §8. Skema fisik R0 ditetapkan lewat Alembic migration `backend/migrations/versions/0001..0007` (ARD §6.2–§6.3). Semua tabel tenant-owned membawa `workspace_id`, `company_id`, dan `branch_id` opsional (struktur siap ekspansi; OD-04 OPEN → single company).

## 1. Tenant & identity (FR-001, FR-002, FR-003)

| Tabel | Kolom kunci | Unique / aturan | Sumber |
|---|---|---|---|
| `workspace` | `id` UUID PK, `name`, `status` (ACTIVE/INACTIVE), timestamps | FR-001 AC-1; deactivate-only (OD-20) | `0002_workspace_company_branch.py` |
| `company` | `id`, `workspace_id` FK, `legal_name`, `display_name`, `base_currency` (3), `timezone`, `address?`, `status` | FR-001 AC-2; currency ISO-4217 divalidasi | `0002` |
| `branch` | `id`, `workspace_id`, `company_id`, `name`, `status` | FR-001; `company_id` harus = scope session | `0002` |
| `app_user` | `id`, `email` (unique global), `display_name`, `password_hash?` (Argon2id), `status` (INVITED/ACTIVE/INACTIVE/LOCKED) | FR-002 AC-1; FR-003 AC-1 | `0003_identity_auth.py` |
| `membership` | `id`, `user_id`, `workspace_id`, `company_id?`, `status` | unique `(user_id, workspace_id, company_id)`; FR-001 AC-4 | `0003` |
| `user_session` | `id`, `user_id`, `workspace_id`, `company_id?`, `branch_id?`, `token_hash` (unique), `csrf_token`, `created_at`, `last_seen_at`, `expires_at`, `revoked_at?`, `revoked_reason?` | FR-003 AC-2; scope tersimpan server-side (INV-25) | `0003` |
| `invite_token` | `id`, `user_id`, `token_hash` (unique), `created_at`, `expires_at`, `used_at?` | FR-002 AC-1; Q6 (link tanpa email) | `0003` |
| `role` | `id`, `code` (unique), `name`, `is_system`, `require_mfa` (default false) | FR-002 AC-2; `require_mfa` = seam OD-22 (tanpa mekanisme faktor) | `0004_rbac.py`, `0007_mfa_seam.py` |
| `role_permission` | `id`, `role_id`, `permission_code` | unique `(role_id, permission_code)`; FR-002 AC-3 (`<resource>.<action>`) | `0004` |
| `role_assignment` | `id`, `user_id`, `role_id`, `workspace_id`, `company_id?`, `created_at` | unique `(user_id, role_id, workspace_id, company_id)`; audit `assign_role` (FR-002 AC-4) | `0004` |

## 2. Master data (FR-004)

Semua entitas di bawah memiliki `id`, `workspace_id`, `company_id`, `branch_id?`, `created_at`, `updated_at` (UTC) dan kode unik komposit `(workspace_id, company_id, code)` (INV-07; Q7 default).

| Tabel | Kolom tambahan | Catatan |
|---|---|---|
| `uom` | `code`, `name`, `status` | Unit of measure |
| `uom_conversion` | `from_uom_id`, `to_uom_id`, `factor NUMERIC(18,6)`, `status` | unique `(workspace_id, company_id, from_uom_id, to_uom_id)`; factor > 0; from ≠ to; unit harus aktif (FR-004 AC-6) |
| `currency` | `code` (3), `name`, `status` | ISO-4217 |
| `warehouse` | `code`, `name`, `address?`, `status` | — |
| `item` | `code`, `name`, `description?`, `base_uom_id` FK, `status` | **Tanpa** field costing/valuation (TODO-DECISION(OD-02)) |
| `customer` | `code`, `name`, `email?`, `phone?`, `address?`, `status` | — |
| `supplier` | `code`, `name`, `email?`, `phone?`, `address?`, `status` | — |
| `tax_code` | `code`, `name`, `status` | **Tanpa** tarif/aturan pajak (TODO-DECISION(OD-03); INV-30) |
| `master_import_batch` | `resource`, `status` (PREVIEWED/COMMITTED), `filename?`, `rows` JSON, `errors` JSON, `duplicate_candidates` JSON, `idempotency_key?`, `payload_hash?`, `result?` JSON, `committed_at?` | unique `(workspace_id, company_id, idempotency_key)`; FR-004 AC-4/5; INV-06 (`0006_master_import.py`) |

## 3. Audit (FR-100)

| Tabel | Kolom | Aturan |
|---|---|---|
| `audit_event` | `id`, `workspace_id?`, `company_id?`, `actor_user_id?`, `actor`, `action`, `entity`, `entity_id?`, `occurred_at`, `before?` JSON, `after?` JSON, `reason?`, `request_id?`, `source`, `created_at` | Append-oriented; tanpa service update/delete; masking sensitive field saat write & read (INV-27); guard ORM `before_update`/`before_delete` |
| `security_event` | `id`, `event_type`, `user_id?`, `actor_email?`, `workspace_id?`, `company_id?`, `details?` JSON, `request_id?`, `occurred_at`, `created_at` | Event login/security (`LOGIN_SUCCESS`, `LOGIN_FAILED`, `LOGOUT`, `SESSION_ROTATED`, `MFA_BYPASS`, `INVITE_ACCEPTED`, `USER_LOCKED`, `BOOTSTRAP_ADMIN_CREATED`, `TENANT_REACTIVATED`, `HEALTH_CRITICAL` — FR-101 AC-4) |

## 4. Catatan deviasi / risiko

- OD-04 (multi-company) & OD-22 (MFA) masih OPEN → struktur/seam saja, bukan perilaku aktif.
- Skema fisik diverifikasi pada SQLite lokal dan (rencana CI) PostgreSQL 18.7; RLS PostgreSQL belum diaktifkan.
- Skema final akan diperbarui di sini saat modul R1 menambah tabel transaksi.

## 5. Documents (FR-090; R0 storage)

| Tabel | Kolom | Aturan |
|---|---|---|
| `document` | `id`, `workspace_id`, `company_id`, `branch_id?`, `name`, `description?`, `mime_type`, `size_bytes`, `checksum_sha256`, `storage_key` (unik; tidak diekspos API), `version`, `status` (ACTIVE/INACTIVE), `classification?`, `malware_scan_status` (default `NOT_SCANNED`), `retention_policy?`, `legal_hold` (default false), `upload_idempotency_key?`, `upload_payload_hash?`, `uploaded_by?`, `source`, `created_at`, `updated_at` | FR-090 AC-1..6; INV-01/06/29; TODO-DECISION(OD-20/OD-21); unik `(workspace_id, company_id, upload_idempotency_key)` |
| `document_version` | `id`, `document_id` FK RESTRICT, `version`, `storage_key` (unik), `size_bytes`, `checksum_sha256`, `mime_type`, `created_by?`, `created_at` | unik `(document_id, version)`; versioning FR-090 AC-1 |
| `document_link` | `id`, `document_id` FK RESTRICT, `workspace_id`, `company_id`, `entity_type`, `entity_id`, `created_at` | seam R1 attachment (FR-090 AC-4); unik `(document_id, entity_type, entity_id)` |

- File fisik disimpan di bawah `KERJAI_DOCUMENT_STORAGE_ROOT` via `LocalDiskStorage` (ARD §9.1) — tidak pernah disajikan via path publik; unduh hanya via `GET /api/v1/documents/{id}/download` (permission `document.export`, audit `download`).
- Batas ukuran & MIME = config placeholder (`TODO-DECISION(Q10)`); malware scanning = seam (`TODO-DECISION` / FR-090 AC-3).

## 6. System Health (FR-101; R0)

- Tidak ada tabel baru: status kesehatan dihitung runtime dari database, storage dokumen, dan versi aplikasi/Python/Alembic; komponen belum tersedia di stack R0 (queue, ai_runtime, cloud_connection, license) dilaporkan `NOT_CONFIGURED` (`TODO-DECISION(OD-07/09/18/23)`; INV-33). Komponen `backup` kini faktual dari `backup_run` terakhir (lihat §7).
- Jejak audit & alert memakai tabel yang sudah ada: `audit_event` (aksi `export` untuk diagnostics, entity `system_health`) dan `security_event` (`HEALTH_CRITICAL` saat komponen DOWN; pengiriman notifikasi menunggu FR-082/R1).
- Diagnostic export ter-redaksi (denylist + mask kredensial URL database; INV-28; FR-101 AC-3).

## 7. Backup & Restore (FR-102; R0)

| Tabel | Kolom | Aturan |
|---|---|---|
| `backup_run` | `id`, `kind` (`BACKUP`/`RESTORE_DRILL`), `status` (`RUNNING`/`VERIFIED`/`FAILED`), `started_at`, `finished_at`, `duration_ms`, `size_bytes`, `checksum_sha256`, `encryption_status` (`NONE`/`ENCRYPTED`), `encryption_algorithm?`, `storage_location?`, `verification_status` (`PENDING`/`PASSED`/`FAILED`), `verification_detail?`, `error_summary?`, `result_summary?` JSON, `idempotency_key?` (unik), `workspace_id?`/`company_id?` (deployment-level — OQ5), `actor_user_id?`, `request_id?`, `source`, `created_at`, `updated_at` | FR-102 AC-2/4/6; US-072; INV-01/06/27; `TODO-DECISION(OD-08)` tanpa angka RPO/RTO; OQ1 = Opsi (a) / ADR-014 (AES-256-GCM `cryptography==51.0.1`, key file di luar `backup_root`, key recovery salinan key) — S-6 dieksekusi; tanpa enkripsi backup tidak pernah `VERIFIED`; `checksum_sha256`/`size_bytes` = arsip terenkripsi `.enc`; `result_summary.archive_checksum_sha256` = checksum arsip plaintext |

- Akses: `/api/v1/backup/status`, `/api/v1/backup/runs` (GET/POST), `/api/v1/backup/restore-drill` (POST, `Idempotency-Key` wajib; permission `backup.view`/`backup.run`).
- Idempotency `Idempotency-Key` bersifat instance-level namun **terikat pada scope pemanggil**: replay dari workspace/company berbeda atau untuk kind berbeda menghasilkan `409 IDEMPOTENCY_CONFLICT` (INV-06).
- Audit entity `backup_run` action `backup`/`restore_drill`/`decrypt` (FR-100 AC-1; INV-27). Tidak ada endpoint DELETE/restore in-place (runbook operator — OQ8).
- `result_summary` drill memuat `decrypted`, `database_restored`, `database_validation`, `documents_restored`, `integrity`, `isolated_environment` (FR-102 AC-3/AC-4; US-072).
- Integrasi System Health (FR-101 AC-1): komponen `backup` = `OK` (backup terakhir `VERIFIED`+`ENCRYPTED`), `DEGRADED` (gagal/belum terverifikasi), `NOT_CONFIGURED` (belum ada run) — tanpa ambang RPO (OD-08).
