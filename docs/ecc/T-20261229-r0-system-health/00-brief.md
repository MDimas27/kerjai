# Task Brief — T-20261229-r0-system-health

| Field | Nilai |
|---|---|
| Task ID | T-20261229-r0-system-health |
| Tanggal | 29 Desember 2026 |
| Sumber request | User/PLANNER — lanjutan R0 Foundation: System Health (FR-101, P0) sesuai roadmap `docs/08` §6.L (`SCR-HEALTH-01`, R0) dan Wave 1 |
| Stage | PREP |
| Status | READY untuk `/ecc-plan` (dengan `TODO-DECISION(OD-07/OD-08/OD-09/OD-18/OD-23)` dan OPEN QUESTIONS model status/alert/permission — lihat §4, §8, §9) |

## 1. Ringkasan tugas

Implementasi **System Health R0** (FR-101, P0, `docs/prd` §4.11): halaman/status kesehatan sistem yang menampilkan status komponen (database, storage, queue, AI runtime, cloud connection, backup, license, version), membedakan **degraded** dari **down** (FR-101 AC-2), diagnostic export **tanpa secrets** (FR-101 AC-3; INV-28), dan penanganan alert critical (FR-101 AC-4). R0 faktanya hanya memiliki database dan storage dokumen yang nyata; queue, AI runtime, cloud connection, backup, license **belum ada** di stack R0 — statusnya dilaporkan jujur sebagai **`NOT_CONFIGURED`** (tanpa klaim, INV-33), bukan dianggap sehat. Alert critical pada R0 dibatasi audit/security event + tampilan halaman; mekanisme pengiriman (email/notification center) menunggu FR-082 (R1). Stage ini hanya PREP — tidak menulis kode/migration/test.

## 2. Requirement & sitasi

| Ref | Sumber | Relevansi |
|---|---|---|
| FR-101 AC-1..4 | `docs/prd/KERJAI_PRD_User_Stories_v2.0.md` §4.11 (baris 712–720) | AC-1 health page menampilkan database, storage, queue, AI runtime, cloud connection, backup, license, version status; AC-2 membedakan degraded dari down; AC-3 diagnostic export tanpa secrets; AC-4 alert critical diteruskan ke admin |
| FR-102 AC-1..6 | `docs/prd` §4.11 (baris 721–731) | Komponen "backup" pada health bergantung task Backup & Restore (FR-102) — R0 melaporkan `NOT_CONFIGURED`; AC-5 menyebut dokumen ikut direncanakan backup |
| FR-103 AC-2 | `docs/prd` §4.11 (baris 732–742) | Komponen "license" bergantung FR-103 (R1/R2; offline stub sebelum pilot) — R0 `NOT_CONFIGURED` |
| FR-082 | `docs/prd` §4.9; `docs/02-requirements-index.md` | Notification center R1+ — mekanisme pengiriman alert belum ada di R0 |
| FR-100 AC-1; INV-27 | `docs/prd` §4.11; `docs/03` §D | Diagnostic export adalah aksi `export` → wajib audit (actor, action, entity, timestamp, request ID, source); audit append-oriented |
| INV-28 | `docs/03` §D | Secrets tidak pernah masuk log/diagnostik (FR-101 AC-3) |
| INV-33 | `docs/03` §E | Dilarang klaim performa/kapasitas/offline tanpa bukti — status komponen harus faktual, bukan "sehat" semu |
| INV-35, INV-16 | `docs/03` §E/§B | Pekerjaan via ECC; tidak menyentuh zona terkunci (health hanya membaca status, tidak mengubah schema inti/auth model) |
| INV-25/26 | `docs/03` §D | Endpoint health tetap terautentikasi + permission server-side (bukan publik) |
| Sitemap §2.3 | `docs/ux/KERJAI_Sitemap_User_Flow_v1.0.md` (baris 338, 346) | R0: Dashboard/Operations "Basic system status"; Administration = "Identity, security, health, backup" |
| Sitemap §2.2, §3 | `docs/ux` (baris 326, 364) | `SCR-HEALTH-01` ada di Administration; role **IT Admin** melihat System Health (Company Admin ≠ IT Admin — Sitemap §3.1) |
| docs/08 §6.L, §7 Wave 1 | `docs/08-execution-roadmap.md` (baris 272–273, 293) | Registry `SCR-HEALTH-01` (FR-101, R0); urutan Wave 1: … SCR-AUD-01 → **SCR-HEALTH-01** → SCR-BACKUP-01 … |
| docs/02 | `docs/02-requirements-index.md` (baris 58) | FR-101 "System health", P0, Modul Platform, R0 |
| docs/05 §2/§5/§7/§9 | `docs/05-api-conventions.md` | Endpoint `/api/v1` + envelope + header `X-Correlation-ID`; checklist endpoint baru; audit untuk aksi sensitif (diagnostic export) |
| docs/06 §4 | `docs/06-testing-strategy.md` | Test negatif per endpoint (permission denied); TS-01 tetap berlaku untuk endpoint baru; FR-101 bukan bagian TS-01..14 khusus |
| ARD §5.2, §10.4, §15 | `docs/ard/KERJAI_ARD_Tech_Stack_v1.1.md` | Pola modul (service/router/permissions/tests); audit events mencakup system administration; Phase 0/1 tidak mencantumkan queue/AI runtime sebelum waktunya |
| AGENTS §4/§6/§7 | `AGENTS.md` | Sitasi ID sumber; DoD; dilarang klaim tanpa bukti; tanpa secret di repo/log |
| OD-07 (BLOCKED-by-benchmark) | `docs/04-open-decisions-register.md` | AI runtime/model lokal menunggu benchmark → status `NOT_CONFIGURED`, `TODO-DECISION(OD-07)` |
| OD-08 (OPEN) | `docs/04` | Backup RPO/RTO per paket menunggu PO → komponen backup `NOT_CONFIGURED`, `TODO-DECISION(OD-08)` |
| OD-09 (OPEN) | `docs/04` | Entitlement lisensi menunggu PO → komponen license `NOT_CONFIGURED`, `TODO-DECISION(OD-09)` |
| OD-18 (OPEN) | `docs/04` | Scope offline/cloud connection menunggu keputusan → komponen cloud `NOT_CONFIGURED`, `TODO-DECISION(OD-18)` |
| OD-23 (OPEN) | `docs/04` | Runtime job queue (PostgreSQL vs Valkey/Redis, ADR-013) menunggu → komponen queue `NOT_CONFIGURED`, `TODO-DECISION(OD-23)` |
| OD-24 (OPEN) | `docs/04` | Versi Python — health menampilkan versi runtime secara faktual (informasi, bukan klaim) |
| Q9 (CONFLICT, dari task R0 sebelumnya) | `docs/ecc/T-20261228-r0-foundation-workspace-auth/00-brief.md` §7 | Role IT Admin terpisah dari Admin belum diputuskan — pemetaan permission `system.view/export` sementara ke Owner/Admin (skeleton) |

## 3. Scope

- **In scope (untuk `/ecc-plan` dan implementasi berikutnya):**
  - **Backend modul system health** (`backend/app/modules/system_health/`): evaluator status per komponen + router + permission; **tanpa tabel baru** (status dihitung runtime; riwayat/alert via `audit_event`/`security_event` yang sudah ada — INV-27).
  - **Status model** (FR-101 AC-2 + INV-33): `OK` / `DEGRADED` / `DOWN` / `NOT_CONFIGURED` (perluasan eksplisit; dikonfirmasi PO di §8).
  - **Komponen R0 faktual:**
    - `database`: cek koneksi/`SELECT 1` via engine yang ada → `OK`/`DOWN`.
    - `storage`: root dokumen (`KERJAI_DOCUMENT_STORAGE_ROOT`) ada & writable → `OK`/`DEGRADED`/`DOWN`; `NOT_CONFIGURED` bila root belum diset (Q10).
    - `version`: versi aplikasi + migrasi Alembic head + versi Python (faktual; OD-24 informasional).
  - **Komponen belum ada di R0 (faktual, tanpa klaim):** `queue`, `ai_runtime`, `cloud_connection`, `backup`, `license` → `NOT_CONFIGURED` dengan catatan OD terkait (`TODO-DECISION(OD-07/08/09/18/23)`).
  - **API** (`/api/v1/system`, docs/05): `GET /health` (agregat + daftar komponen; permission `system.view`), `GET /health/diagnostics` (snapshot JSON ter-redaksi; permission `system.export`; audit `export`). Tanpa endpoint status generik (INV-11 tidak terkait status transaksi).
  - **Redaksi secrets** (FR-101 AC-3; INV-28): daftar denylist (password/token/secret/key/cookie/connection string) + redaksi `database_url` (mask credential) sebelum diserialisasi; test memastikan tidak ada secret bocor.
  - **Alert critical R0** (FR-101 AC-4): status `DOWN` pada komponen inti (database/storage) → ditulis sebagai `security_event` (tipe `HEALTH_CRITICAL`) + tersedia di halaman; **tanpa** mekanisme kirim email/notifikasi (FR-082 R1) — deferral dicatat.
  - **UI `SCR-HEALTH-01`**: halaman Administration → System Health (daftar komponen + status badge + tombol "Unduh Diagnostik" permission `system.export`), permission-aware, i18n Indonesia, state loading/empty/error/permission (Sitemap §10.3); registry `TANPA MOCKUP`.
  - **Permission**: resource `system` (`system.view`, `system.export`) di registry + seed skeleton (Owner/Admin; pemetaan IT Admin menunggu **Q9**).
  - **Tests**: unit evaluator per komponen (DB down/disconnected, storage unwritable, redaksi secrets), integration endpoint (403 tanpa permission; 401 tanpa session; export teraudit & bebas secret), komponen Vitest, e2e admin melihat health & mengunduh diagnostik.
  - **Docs**: OpenAPI snapshot, data dictionary (tanpa tabel baru — cukup catatan), mockups registry `TANPA MOCKUP`.
- **Out of scope:**
  - Backup/restore nyata (FR-102) — task terpisah; health hanya melaporkan status.
  - Licensing/entitlement nyata (FR-103) — R1/R2.
  - Queue/worker nyata (PostgreSQL-backed job table Phase 1; OD-23/ADR-013).
  - AI runtime & cloud routing nyata (FR-060/061, R2; OD-07/OD-18/OD-21).
  - Notification center/pengiriman alert (FR-082, R1+).
  - Metrik performa/latensi/klaim kapasitas (INV-33; TS-14 tidak berlaku).
  - Perubahan pada modul transaksi/auth model (INV-16 aman).

## 4. Open decisions terdampak

| OD | Status | Dampak jika OPEN | Default aman sementara |
|---|---|---|---|
| OD-07 | BLOCKED-by-benchmark | Komponen `ai_runtime` tidak boleh diklaim berjalan | `NOT_CONFIGURED` + `TODO-DECISION(OD-07)` |
| OD-08 | OPEN | Komponen `backup` (RPO/RTO, jadwal) menunggu PO | `NOT_CONFIGURED` + `TODO-DECISION(OD-08)` |
| OD-09 | OPEN | Komponen `license` (entitlement) menunggu PO | `NOT_CONFIGURED` + `TODO-DECISION(OD-09)` |
| OD-18 | OPEN | Semantik `cloud_connection` (offline scope) menunggu keputusan | `NOT_CONFIGURED` + `TODO-DECISION(OD-18)` |
| OD-23 | OPEN | Runtime `queue` menunggu ADR-013/keputusan | `NOT_CONFIGURED` + `TODO-DECISION(OD-23)` |
| OD-24 | OPEN | Versi Python ditampilkan faktual; tidak memutuskan pin baru | Info versi runtime; fallback tetap sesuai keputusan OD-24 |
| Q9 (role IT Admin) | CONFLICT (terbuka) | Siapa yang berhak `system.view/export` | Skeleton: Owner/Admin; pemetaan IT Admin menunggu PO |

Catatan: OD-20/OD-21/Q10 dari task Documents **tidak** disentuh task ini (hanya membaca konfigurasi/storage, tidak mengubah perilaku).

## 5. File/struktur terdampak

Repo saat ini: fondasi R0 ada (`backend/app/modules/{workspace,identity,master_data,audit,documents}`, migration `0001`–`0008`, frontend settings + documents). Modul system health **belum ada**. Struktur target:

```text
backend/
├── app/modules/system_health/
│   ├── __init__.py
│   ├── schemas.py          # HealthStatus enum, ComponentHealth, HealthReport, DiagnosticSnapshot
│   ├── service.py          # evaluator per komponen + redaksi secrets + alert critical (security_event)
│   ├── router.py           # GET /api/v1/system/health; GET /api/v1/system/health/diagnostics
│   └── permissions.py      # guard system.view / system.export
├── app/modules/identity/permission_registry.py   # + resource "system" & seed skeleton (Q9)
├── tests/unit/test_system_health_service.py
├── tests/integration/test_system_health.py
frontend/
├── app/(workspace)/settings/system-health/page.tsx   # SCR-HEALTH-01
├── features/system-health/SystemHealthView.tsx
├── lib/{types,i18n,permissions,mocks/handlers}.ts    # + kontrak health
├── tests/components/SystemHealthView.test.tsx
├── tests/e2e/r0-system-health.spec.ts
docs/
├── api/openapi-r0.json (diperbarui) · api/README.md
├── ux/mockups/README.md                    # + SCR-HEALTH-01 = TANPA MOCKUP
docs/ecc/T-20261229-r0-system-health/00-brief.md (file ini)
```

Tanpa migration baru (tidak ada tabel). `infra/compose` tidak berubah. Registry screen: `SCR-HEALTH-01` (FR-101; R0; Modul Administration/Platform) — `docs/08` §6.L; urutan stage default UI→API→INT atau API-first (evaluator dulu; keputusan di `/ecc-plan`).

## 6. Acceptance criteria (dari PRD, diringkas + ID)

**FR-101 — System health** (`docs/prd` §4.11)
1. Health page menampilkan database, storage, queue, AI runtime, cloud connection, backup, license, dan version status (FR-101 AC-1) → R0: komponen faktual dievaluasi; komponen yang belum ada dilaporkan `NOT_CONFIGURED` (INV-33).
2. Health status membedakan degraded dari down (FR-101 AC-2) → enum `OK/DEGRADED/DOWN/NOT_CONFIGURED`; `DEGRADED` dipakai untuk kondisi parsial (mis. storage root ada tapi tidak writable).
3. Diagnostic export tidak menyertakan secrets (FR-101 AC-3; INV-28) → snapshot JSON ter-redaksi (denylist + mask credential `database_url`); test negatif secret.
4. Alert critical diteruskan ke admin (FR-101 AC-4) → R0: `security_event HEALTH_CRITICAL` + tampilan halaman; pengiriman notifikasi menunggu FR-082 (R1) — deferral tercatat.

**Kriteria proses/fondasi (AGENTS §6; docs/06 §4):**
5. Permission/tenant test untuk endpoint baru: 401 tanpa session; 403 tanpa `system.view`/`system.export` (INV-25/26). Catatan: health bersifat deployment-level (bukan per-tenant) — perilaku ini ditegaskan di plan.
6. Diagnostic export teraudit (FR-100 AC-1 `export`; INV-27) dan bebas secret (test).
7. Tanpa klaim kapasitas/performa (INV-33); status komponen faktual.
8. Lint/type/test lulus; OpenAPI + mockups registry diperbarui; `/ecc-review` APPROVE; `/ecc-laporan` selesai (INV-35).

## 7. Risiko & ketergantungan

- **Model status diperluas** (`NOT_CONFIGURED`) di luar bunyi literal FR-101 AC-2 (degraded vs down) — diperlukan agar R0 jujur (INV-33); perlu konfirmasi PO (§8).
- **Alert "diteruskan ke admin" belum bisa penuh** di R0 tanpa notification center (FR-082 R1) — deferral eksplisit; risiko: admin tidak menerima notifikasi proaktif.
- **Komponen backup/license/queue/AI/cloud** akan berubah status saat task FR-102/FR-103/OD-23/OD-07 selesai — evaluator harus mudah diperluas (registry komponen).
- **Secrets di diagnostic** — risiko utama; redaksi wajib + test (INV-28; FR-101 AC-3).
- **Q9**: role IT Admin belum ada; sementara Owner/Admin memegang `system.*` — tidak mengurangi keamanan (least privilege tetap), menunggu keputusan PO.
- **Ketergantungan task lain:** FR-102 (backup), FR-103 (license), OD-23 (queue), OD-07/OD-18 (AI/cloud) — status akan diperbarui oleh task masing-masing.
- **Ukuran task kecil–sedang**; Lane Suci (backend evaluator+API) lalu Lane Aman (UI/e2e/docs) di `/ecc-plan`.

## 8. Open questions

| Pertanyaan | Opsi | Rekomendasi | Dampak |
|---|---|---|---|
| Penempatan modul backend: `modules/system_health` atau `modules/platform`? | (a) `system_health` (nama fitur); (b) `platform` (sesuai kelompok docs/02) | (a) — eksplisit dan tidak bentrok dengan modul lain; docs/02 "Platform" adalah kelompok, bukan nama modul ARD §5.2 | Struktur folder & import |
| Model status: cukup `OK/DEGRADED/DOWN` (literal AC-2) atau + `NOT_CONFIGURED`? | (a) literal saja; (b) + `NOT_CONFIGURED` untuk komponen belum ada | (b) — jujur (INV-33); `NOT_CONFIGURED` bukan "degraded" | Kontrak API, UI badge, test |
| Alert critical R0: audit/security event + halaman saja, atau butuh mekanisme kirim? | (a) event + halaman (defer FR-082); (b) email/webhook sekarang | (a) — FR-082 R1; tanpa infra email di stack | Deferral AC-4; dokumentasi |
| Diagnostic export format? | (a) JSON; (b) JSON + teks; (c) CSV | (a) JSON ter-redaksi | Kontrak endpoint, test redaksi |
| Permission `system.view/export`: siapa pemegang awal? | (a) Owner/Admin (skeleton Q9); (b) role baru `it_admin` sekarang | (a) — Q9 belum diputuskan; tambah role baru = memutuskan taksonomi | Registry seed, UI nav, test RBAC |
| Health bersifat deployment-level (tidak per-tenant)? | (a) ya, endpoint terautentikasi tanpa filter tenant; (b) filter per workspace | (a) — health menyentuh infrastruktur bersama; scope per-tenant tidak bermakna untuk DB/storage global | Kontrak API & test |
| Ambang DEGRADED vs DOWN (mis. latensi)? | (a) berdasarkan keterjangkauan saja (tanpa ambang latensi); (b) ambang latensi config | (a) — TIDAK DITEMUKAN ambang di dokumen; hindari mengarang angka (AGENTS §4) | Evaluator & test |

## 9. Status kesiapan

`READY untuk /ecc-plan` — dengan syarat:

1. OD-07/OD-08/OD-09/OD-18/OD-23 diperlakukan sebagai seam status `NOT_CONFIGURED` + `TODO-DECISION`; agent tidak memutuskan (INV-31; AGENTS §4).
2. Model status `NOT_CONFIGURED` dan deferral alert (FR-082) dikonfirmasi PO di `/ecc-plan` (open questions §8); bila PO menolak, bagian terkait `BLOCKED`.
3. Permission `system.*` skeleton Owner/Admin menunggu Q9 — tidak menutup kemungkinan role IT Admin nanti.
4. Tidak ada migration/tabel baru; bila PO menginginkan persistensi riwayat health, kembali ke `/ecc-prep` (scope bertambah).
