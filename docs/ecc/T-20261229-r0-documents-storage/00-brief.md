# Task Brief — T-20261229-r0-documents-storage

| Field | Nilai |
|---|---|
| Task ID | T-20261229-r0-documents-storage |
| Tanggal | 29 Desember 2026 |
| Sumber request | User/PM — lanjutan R0 Foundation: document storage (FR-090) sesuai roadmap `docs/08` Wave 1 (SCR-DOCLIB-01) dan Wave 0 platform (`T-…-phase0-platform` mencakup document storage FR-090) |
| Stage | PREP |
| Status | READY untuk `/ecc-plan` (dengan `TODO-DECISION(OD-20)`, `TODO-DECISION(OD-21)` dan placeholder config ukuran/MIME menunggu PO — lihat §4, §8, §9) |

## 1. Ringkasan tugas

Implementasi **document storage R0** (FR-090, P0, `docs/prd` §4.10): penyimpanan dokumen pada persistent local volume di belakang storage adapter dengan metadata/ACL di PostgreSQL (ARD §9.1), upload/unduh melalui endpoint terautentikasi (bukan path publik), validasi MIME/size/checksum (INV-29), versioning, audit download/view untuk dokumen restricted (FR-100 AC-1; ARD §10.4), dan Document Library UI (`SCR-DOCLIB-01`, R0 storage → R1 attachment; `docs/08` §6.K). Lampiran ke transaksi (FR-090 AC-4) disiapkan sebagai seam skema, UI/pemakaian menyusul di R1 sesuai catatan roadmap. Extraction/OCR/RAG (FR-062/063), integrasi (FR-092), dan CSV import/export (FR-091) di luar scope task ini. Stage ini hanya PREP — tidak menulis kode/migration/test.

## 2. Requirement & sitasi

| Ref | Sumber | Relevansi |
|---|---|---|
| FR-090 AC-1..6 | `docs/prd/KERJAI_PRD_User_Stories_v2.0.md` §4.10 (baris 667–676) | Upload, metadata, version, classification, access control; file checksum & type validation; malware scanning bila tersedia; attachment ditautkan ke transaksi; delete mengikuti retention/legal hold; audit download/view untuk dokumen restricted |
| FR-063 AC-1 | `docs/prd` §4.7 (baris 522) | Konsep dokumen memiliki classification, owner, department, ACL — dasar seam ACL/classification (eksekusi penuh R2) |
| FR-062 AC-6 | `docs/prd` §4.7 (baris 527) | Dokumen dihapus/akses dicabut dikeluarkan dari index (R2) — desain delete/soft-delete harus mendukung |
| FR-102 AC-5 | `docs/prd` §4.11 (baris 729) | "Dokumen, database, config registry, dan encryption key recovery direncanakan" — dokumen termasuk cakupan backup (task FR-102 terpisah) |
| INV-29 | `docs/03-invariants-guardrails.md` §D | File upload: validasi MIME/size/checksum/malware; disajikan via endpoint terautentikasi, bukan path publik |
| INV-01 | `docs/03` §A | Setiap record menyimpan ID, workspace/company scope, status, timestamps, actor, source, referensi silang |
| INV-25, INV-26 | `docs/03` §D | Scope dari session; otorisasi server-side tiap endpoint (unduh dokumen = permintaan terautentikasi) |
| INV-27 | `docs/03` §D | Audit append-oriented (actor, action, entity, entity ID, timestamp, before/after, reason, request ID, source); masking; user biasa tak bisa hapus audit |
| INV-21 | `docs/03` §C | (Dependensi R2) ACL filtering sebelum retrieval — desain ACL/klasifikasi hari ini harus kompatibel |
| INV-32, INV-35 | `docs/03` §E | Dependency baru di-pin + cek lisensi; pekerjaan via ECC |
| INV-16 | `docs/03` §B | Tidak menyentuh zona terkunci (schema inti transaksi/posting tidak berubah; hanya modul documents baru) |
| OD-20 (OPEN) | `docs/04-open-decisions-register.md` | "Retensi/deletion data & lokasi backup" — memblokir FR-090 AC-5 (retention/legal hold/purge) → `TODO-DECISION(OD-20)` |
| OD-21 (OPEN) | `docs/04-open-decisions-register.md` | "Klasifikasi data & policy cloud AI" (kelas data → masking/routing) — menyentuh field classification FR-090 AC-1 → `TODO-DECISION(OD-21)`; policy routing tetap R2 |
| OD-08 (OPEN) | `docs/04-open-decisions-register.md` | Backup RPO/RTO per paket — dependensi lintas task dengan FR-102; dokumen ikut direncanakan backup (FR-102 AC-5), tidak memblokir storage R0 |
| ARD §9.1 | `docs/ard/KERJAI_ARD_Tech_Stack_v1.1.md` (baris 426–428) | "Persistent local volume behind a storage adapter; add S3-compatible object storage when needed. Keep metadata/ACL in PostgreSQL. Validate MIME type, size, checksum and malware status. Serve files through authenticated endpoints, never public filesystem paths." |
| ARD §10.2, §10.4 | `docs/ard` (baris 460–468, 484–488) | "document ACL protects sensitive files"; audit events mencakup "sensitive export/download" |
| ARD §5.2, §14 | `docs/ard` | Modul `documents/` (models, schemas, repository, service, router, permissions, tests); schema hanya via Alembic |
| Sitemap §2.2 (Documents), §3, §1.4 | `docs/ux/KERJAI_Sitemap_User_Flow_v1.0.md` (baris 292–299, 352–365, 56–64) | Domain Documents (Document Library, Transaction Attachments, Document Access & Retention); role: Auditor read-only Documents, Finance/Sales/Purchasing memiliki akses Documents; deep-link wajib cek workspace/company/branch + permission |
| Sitemap §8.1 Flow N | `docs/ux` (baris 859–877) | Batas R2: extraction tidak mem-posting; R0 hanya menyediakan storage/upload dasar (cek access, malware, file limits ada di Flow N step C) |
| Sitemap §10.3, §12.1 | `docs/ux` | Empty/loading/error/permission state; navigasi acceptance |
| docs/05 §2, §5, §7, §9 | `docs/05-api-conventions.md` | Header `Idempotency-Key`/`X-Correlation-ID`; error envelope tanpa bocor; audit commit bersama transaksi; checklist endpoint baru |
| docs/06 §2 TS-01, §4 | `docs/06-testing-strategy.md` | TS-01 gate (tenant isolation & RBAC); test negatif per endpoint/invarian |
| docs/08 §6.K, §7 Wave 1 | `docs/08-execution-roadmap.md` (baris 245–249, 293) | `SCR-DOCLIB-01` R0 storage → R1 attachment; catatan "Upload rules INV-29 (MIME/size/checksum, endpoint terautentikasi)"; urutan Wave 1: … SCR-DOCLIB-01 → SCR-AUD-01 … |
| PRD §8 | `docs/prd` (baris 1230) | Logical entities Documents: Document, DocumentVersion, Attachment, ExtractedField, Classification (R0: Document + DocumentVersion + link seam) |

## 3. Scope

- **In scope (untuk `/ecc-plan` dan implementasi berikutnya):**
  - **Storage adapter** (ARD §9.1): `LocalDiskStorage` pada persistent local volume (path via config), protocol adapter agar S3-compatible dapat ditambahkan kemudian; metadata/ACL di PostgreSQL; file **tidak** disajikan via path publik — hanya endpoint terautentikasi.
  - **Model & migration** (`0008_documents.py`): `document` (UUID, scope tenant `workspace_id`/`company_id`/`branch_id?`, name, description?, mime_type, size_bytes, checksum (SHA-256 — keputusan teknis dari ARD §9.1 "checksum"), storage_key, version (current), status (ACTIVE/INACTIVE), classification? (metadata; `TODO-DECISION(OD-21)`), timestamps/actor/source per INV-01); `document_version` (riwayat versi: version, storage_key, size, checksum, mime, actor, created_at); `document_link` (seam R1: document_id, entity_type, entity_id — FR-090 AC-4); kolom retention/legal-hold sebagai seam (`TODO-DECISION(OD-20)`).
  - **API** (`/api/v1/documents`, docs/05): upload (multipart, `Idempotency-Key`), list/detail (pagination `{data,meta}`), download (stream via endpoint terautentikasi), update metadata, `POST /{id}/deactivate` (command; tanpa DELETE — FR-090 AC-5 + OD-20), version list. Permission codes resource `document` (`document.view/create/update/export/admin`) ditambahkan ke registry (FR-002 AC-3).
  - **Audit** (FR-100 AC-1; ARD §10.4): upload/version/deactivate/download tercatat; audit download untuk dokumen restricted — default aman: **semua download** diaudit (keputusan final di §8); event commit bersama transaksi (docs/05 §7).
  - **Validasi upload** (INV-29): MIME allowlist + max size (nilai = **config placeholder menunggu PO**, seperti Q5), checksum dihitung server-side, `malware_scan_status` seam (`NOT_SCANNED`) + config flag `MALWARE_SCAN_ENABLED` (FR-090 AC-3 "bila tersedia dalam deployment" — engine TIDAK DITEMUKAN di stack ARD §1.1).
  - **UI `SCR-DOCLIB-01`**: Document Library (list + upload + detail/version + download + deactivate), permission-aware, i18n Bahasa Indonesia, state loading/empty/error/permission (Sitemap §10.3), tanpa mockup → pola Sitemap §4 + registry `TANPA MOCKUP`.
  - **Tests**: unit (adapter, checksum, validator), integration (upload/download/list/deactivate; permission 403; cross-tenant 404; MIME/size invalid; audit download;INV-29 negatif), komponen Vitest; e2e happy path upload→download; OpenAPI snapshot & data dictionary diperbarui.
- **Out of scope:**
  - OCR/extraction/RAG: FR-062/FR-063, `SCR-DOCIN-01`, `SCR-EXTREV-01`, `SCR-KB-01` (R2; `docs/08` §6.K).
  - Attachment UI ke transaksi (FR-090 AC-4 penuh) — R1 (`docs/08` §6.K "R0 storage → R1 attachment"); hanya seam `document_link`.
  - CSV import/export (FR-091) dan Integration gateway (FR-092) — task terpisah.
  - Backup/restore dokumen (FR-102) dan retention schedule/purge job — task FR-102 + keputusan OD-20/OD-08.
  - S3-compatible adapter, malware scanning engine (AV) — keputusan §8; seam saja.
  - ACL enforcement per-dokumen penuh (FR-063 AC-1) — R1/R2 bersama INV-21; R0 memakai permission codes + skema seam.
- **Release target:** **R0 Foundation** (`docs/01-context-brief.md` §4; `docs/08` §7 Wave 1).

## 4. Open decisions terdampak

| OD | Status | Dampak jika OPEN | Default aman sementara |
|---|---|---|---|
| OD-20 | OPEN | FR-090 AC-5 (delete mengikuti retention/legal hold) & FR-090 AC-1 (access control penuh) | Tidak ada DELETE endpoint; `POST /{id}/deactivate` (soft) + kolom seam `retention_policy?`/`legal_hold` tanpa purge job; `TODO-DECISION(OD-20)` di model/service |
| OD-21 | OPEN | FR-090 AC-1 field classification & kebijakan kelas data (routing/masking R2) | `classification` hanya metadata opsional (tanpa preset kebijakan); tidak dipakai untuk routing; `TODO-DECISION(OD-21)` |
| OD-08 | OPEN | Backup RPO/RTO (FR-102 AC-5 menyebut dokumen direncanakan) | Storage root = path config; compose volume; tidak membuat backup di task ini |
| Batas ukuran file & daftar MIME (TIDAK DITEMUKAN angka/daftar di dokumen — PRD FR-090 AC-2 hanya "validation") | — | INV-29 butuh nilai konkret | Config placeholder (`MAX_UPLOAD_BYTES`, `ALLOWED_UPLOAD_MIMES`) — **wajib keputusan PO sebelum produksi** (pola Q5); test memakai nilai fixture eksplisit |
| Malware scanning (FR-090 AC-3 "bila tersedia") | — | Engine AV TIDAK DITEMUKAN di stack (ARD §1.1) | `malware_scan_status = NOT_SCANNED` + flag `MALWARE_SCAN_ENABLED=false`; tanpa dependency AV baru (INV-32) |

Catatan: OD-18 (offline scope) tidak menyentuh R0 storage; OD-21 policy routing tetap R2 (INV-23/US-061). Semua OD di atas **tidak diputuskan** agent (INV-31; AGENTS §4).

## 5. File/struktur terdampak

Repo saat ini sudah berisi fondasi R0 (`backend/app/modules/{workspace,identity,master_data,audit}`, migration `0001`–`0007`, frontend settings pages). Modul `documents` **belum ada**. Struktur target:

```text
backend/
├── app/
│   ├── core/config.py                      # + DOCUMENT_STORAGE_ROOT, MAX_UPLOAD_BYTES, ALLOWED_UPLOAD_MIMES, MALWARE_SCAN_ENABLED
│   ├── modules/documents/
│   │   ├── models.py  schemas.py  repository.py
│   │   ├── service.py  router.py  permissions.py
│   │   ├── storage.py                      # StorageAdapter protocol + LocalDiskStorage (ARD §9.1)
│   │   └── import? (tidak ada — CSV terpisah)
│   └── modules/identity/permission_registry.py   # + resource "document" & seed role (Q9 skeleton)
├── migrations/versions/0008_documents.py   # document, document_version, document_link
├── tests/unit/test_documents_storage.py
├── tests/integration/test_documents.py
frontend/
├── app/(workspace)/documents/page.tsx       # SCR-DOCLIB-01
├── features/documents/DocumentsView.tsx
├── lib/{i18n.ts,types.ts,mocks/handlers.ts} # + kontrak dokumen
├── tests/components/DocumentsView.test.tsx
├── tests/e2e/r0-documents.spec.ts
docs/
├── api/openapi-r0.json (diperbarui)  ·  api/README.md
├── data-dictionary/README.md               # + Document/DocumentVersion/document_link
├── ux/mockups/README.md                    # + baris SCR-DOCLIB-01 = TANPA MOCKUP
infra/compose/docker-compose.dev.yml        # + volume untuk storage root backend
```

Registry screen: `SCR-DOCLIB-01` (FR/US: FR-090; OD: — di registry, namun menyentuh OD-20/OD-21 → `TODO-DECISION`; Rilis: R0 storage → R1 attachment; Mockup: TANPA MOCKUP) — `docs/08` §6.K. Urutan stage: default UI→API→INT atau API-first (storage berisiko keamanan; rekomendasi API-core dulu, keputusan di `/ecc-plan` — `docs/08` §4.2).

## 6. Acceptance criteria (dari PRD, diringkas + ID)

**FR-090 — Document management** (`docs/prd` §4.10)
1. Upload, metadata, version, classification, dan access control (FR-090 AC-1) → R0: upload + metadata + version + classification metadata (OD-21 seam) + access control via permission `document.*` (ACL per-dokumen = seam, eksekusi R1/R2 per FR-063 AC-1/INV-21).
2. File checksum dan file type validation (FR-090 AC-2; INV-29) → SHA-256 server-side + MIME allowlist + max size (nilai = config placeholder menunggu PO).
3. Malware scanning bila tersedia dalam deployment (FR-090 AC-3) → `malware_scan_status` seam `NOT_SCANNED` + flag config; tanpa engine (TIDAK DITEMUKAN di ARD §1.1).
4. Attachment dapat ditautkan ke transaksi (FR-090 AC-4) → seam `document_link` (R1 untuk UI/pemakaian; `docs/08` §6.K).
5. Delete mengikuti retention/legal hold policy (FR-090 AC-5) → tanpa DELETE; deactivate + seam retention/legal-hold; `TODO-DECISION(OD-20)`.
6. Audit download/view untuk dokumen restricted (FR-090 AC-6; FR-100 AC-1; ARD §10.4) → audit event `download` (default aman: semua download) + `view` detail; commit bersama transaksi.

**Kriteria proses/fondasi (AGENTS §6; docs/06 §4):**
7. Permission/tenant-scope test untuk endpoint dokumen; TS-01 lulus (INV-25/26) — termasuk download lintas tenant ditolak.
8. Test negatif INV-29: MIME tidak diizinkan, ukuran melebihi batas (fixture), file tanpa checksum cocok.
9. Audit event `upload/version/deactivate/download/view` lengkap field (FR-100 AC-2; INV-27); tidak ada jalur hapus audit.
10. Migration `0008` naik/turun bersih; tidak ada tabel di luar migration (AGENTS §7).
11. OpenAPI snapshot + data dictionary + mockups registry diperbarui; business rule menyebut ID sumber (AGENTS §4).
12. `/ecc-review` APPROVE; `/ecc-laporan` selesai + lessons dicatat (INV-35).

## 7. Risiko & ketergantungan

- **Nilai keamanan belum dikunci:** max upload size & MIME allowlist TIDAK DITEMUKAN di dokumen → config placeholder + keputusan PO (pola Q5); jangan hardcode sebagai rule bisnis (AGENTS §4).
- **OD-20/OD-21 OPEN** menyentuh langsung AC-5 dan classification → seam + `TODO-DECISION`; jangan implementasi retention policy/purge.
- **Storage lokal vs S3:** ARD §9.1 memilih local volume dulu; adapter protocol wajib agar perpindahan S3 tidak mengubah kontrak API (risiko lock-in mitigasi oleh adapter).
- **Malware scanning:** tanpa engine, `malware_scan_status=NOT_SCANNED` — status keamanan upload lemah; flag harus terlihat di UI/audit agar tidak menimbulkan klaim "aman" (INV-33).
- **Ketergantungan task lain:** FR-102 (backup) harus mencakup storage root (FR-102 AC-5); R2 (FR-062/063) mengonsumsi classification/ACL — desain seam harus kompatibel INV-21; R1 attachment menggunakan `document_link`.
- **Konflik potensial registry:** `docs/08` §6.K menandai OD registry `—` untuk SCR-DOCLIB-01, tetapi implementasi menyentuh OD-20/OD-21 → catat di brief/plan (bukan perubahan dokumen roadmap tanpa change log; `docs/08` §10).
- **Ukuran task:** backend storage + API + UI cukup besar; `/ecc-plan` disarankan memecah Lane Suci (migration/adapter/API) dan Lane Aman (UI/e2e) — prinsip ≤±15 file (`docs/08` §2 poin 7).

## 8. Open questions

| Pertanyaan | Opsi | Rekomendasi | Dampak |
|---|---|---|---|
| Storage adapter R0: local volume saja atau + S3? | (a) local volume + protocol adapter (ARD §9.1); (b) tambah S3 adapter sekarang | (a) — ARD menyatakan "add S3-compatible when needed" | Infra compose volume, config, test adapter |
| Malware scanning (FR-090 AC-3): seam atau integrasi AV (mis. ClamAV)? | (a) seam `malware_scan_status` + flag config; (b) integrasi engine sekarang | (a) — "bila tersedia dalam deployment"; tanpa dependency AV (INV-32) | Status keamanan upload; kolom + audit |
| ACL per-dokumen (FR-090 AC-1; ARD §10.2; FR-063 AC-1): enforcement sekarang atau seam? | (a) permission `document.*` saja + tabel ACL seam; (b) ACL enforcement penuh sekarang | (a) — enforcement ACL penuh digabung dengan RAG/ACL R2 (INV-21) | Skema, test keamanan, UI |
| Classification (FR-090 AC-1; OD-21 OPEN): free-text vs enum preset vs defer? | (a) metadata opsional free-text; (b) enum preset; (c) defer kolom | (a) + `TODO-DECISION(OD-21)`; enum kebijakan menunggu kelas data OD-21 | Skema, filter UI, R2 routing |
| Delete/retention (FR-090 AC-5; OD-20 OPEN): soft-delete + seam retention vs implement schedule? | (a) deactivate + kolom `retention_policy?`/`legal_hold` tanpa purge; (b) purge job sekarang | (a) + `TODO-DECISION(OD-20)` | API (tanpa DELETE), audit, R2 index removal (FR-062 AC-6) |
| Batas ukuran file & MIME allowlist (TIDAK DITEMUKAN di dokumen): nilai dari mana? | (a) config placeholder + keputusan PO sebelum produksi (pola Q5); (b) PO menetapkan sekarang | (a)/(b) — minta PO menetapkan; test memakai fixture eksplisit | Validasi upload (INV-29), test, UI pesan error |
| Audit download/view (FR-090 AC-6 "restricted"): audit semua download atau hanya restricted? | (a) audit semua download + view detail (default aman); (b) hanya dokumen restricted (butuh definisi restricted = ACL/classification → OD-21) | (a) sampai definisi "restricted" ada; catat `TODO-DECISION(OD-21)`-related | Volume audit event, test, UI badge |

## 9. Status kesiapan

`READY untuk /ecc-plan` — dengan syarat eksplisit:

1. OD OPEN terkait (OD-20, OD-21) wajib diperlakukan sebagai seam + default aman + `TODO-DECISION`; agent tidak memutuskan (INV-31; AGENTS §4).
2. Nilai batas upload (size/MIME) = config placeholder; **PO wajib menetapkan nilai produksi sebelum pilot** (pola Q5; AGENTS §4 melarang mengarang angka).
3. `/ecc-plan` disarankan memecah: Lane Suci serial (migration `0008` → storage adapter → API + permission registry → audit download) dan Lane Aman paralel (UI `SCR-DOCLIB-01`, komponen test, e2e, docs update) — sync point setelah Lane Suci.
4. Bila PO menolak default aman di atas (mis. ingin ACL penuh atau purge sekarang) → bagian terkait berubah `BLOCKED`/`TODO-DECISION` sampai keputusan tertulis.
