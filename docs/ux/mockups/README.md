# Mockup Stitch — Registry & Snapshot Konvensi

> Mockup UI proyek KERJAI dibuat di **Google Stitch**. File ini adalah **registry resmi**: setiap screen yang punya mockup didaftarkan di sini, dengan snapshot yang disimpan di folder ini. Aturan pakai lengkap: `docs/08-execution-roadmap.md` §5. Precedence: mockup **di bawah** Sitemap & User Flow v1.0 (`docs/ux/KERJAI_Sitemap_User_Flow_v1.0.md`).

## 1. Struktur folder

```text
docs/ux/mockups/
├── README.md                  ← file ini (index + aturan ringkas)
├── SCR-SHELL-01/
│   ├── stitch.png             ← snapshot PNG (wajib)
│   └── stitch.html            ← export HTML (opsional, bila Stitch menyediakan)
├── SCR-PO-02/
│   ├── stitch.png
│   └── notes.md               ← catatan deviasi keputusan desain (opsional)
└── …                          ← satu folder per Screen ID (lihat registry docs/08 §6)
```

Aturan file:

- Nama folder = Screen ID persis seperti di `docs/08-execution-roadmap.md` §6 (contoh `SCR-PO-02`).
- Snapshot wajib meskipun Stitch terhubung langsung ke OpenCode/integrasi: reviewer `/ecc-review` (fresh context) dan Gate 2 memerlukan bukti visual yang tidak berubah; URL Stitch bisa berubah atau hilang.
- Export ulang mockup = commit ulang snapshot + update kolom tanggal di index di bawah.
- Screen tanpa mockup tidak membuat folder; cukup status `TANPA MOCKUP` di index — pengerjaan mengikuti pola halaman Sitemap §4.1-§4.4.

## 2. Index mockup (perbarui setiap menambah screen)

| Screen ID | Screen (Sitemap §2.2) | URL Stitch | Snapshot | Status | Terakhir sinkron | Catatan |
|---|---|---|---|---|---|---|
| SCR-SHELL-02 | Login & workspace selection | TIDAK DICATAT | `SCR-SHELL-02/stitch.png` | SIAP | 2026-12-28 | Disalin dari snapshot legacy `scr_shell_02_login_workspace_selection/screen.png` (ECC T-20261228-r0-foundation-workspace-auth A-9); MFA tidak ditampilkan (TODO-DECISION(OD-22)) |
| SCR-SHELL-01 | Global shell & role-based navigation | TIDAK DICATAT | `SCR-SHELL-01/stitch.png` | SIAP | 2026-12-28 | Snapshot legacy mobile `scr_shell_01_mobile_global_shell_module_directory`; desktop mengikuti pola Sitemap §4 |
| SCR-WS-01 | Workspace & Company | — | — | TANPA MOCKUP | 2026-12-28 | Ikuti pola Sitemap §4; single company (OD-04) |
| SCR-WS-02 | Branches / Locations | — | — | TANPA MOCKUP | 2026-12-28 | Struktur siap ekspansi (OD-04) |
| SCR-USR-01 | Users | — | — | TANPA MOCKUP | 2026-12-28 | Undangan tanpa email (Q6) |
| SCR-ROLE-01 | Roles & Permissions | — | — | TANPA MOCKUP | 2026-12-28 | Matriks final menunggu Q9 |
| SCR-ITEM-01 | Item List | — | — | TANPA MOCKUP | 2026-12-28 | — |
| SCR-ITEM-02 | Create / Edit Item | — | — | TANPA MOCKUP | 2026-12-28 | Tanpa field costing (OD-02) |
| SCR-CUST-01 | Customer List | — | — | TANPA MOCKUP | 2026-12-28 | — |
| SCR-SUPP-01 | Supplier List | — | — | TANPA MOCKUP | 2026-12-28 | — |
| SCR-WHS-01 | Warehouse List & Detail | — | — | TANPA MOCKUP | 2026-12-28 | Single branch tampil (OD-04) |
| SCR-MSET-01 | Master Data Settings & Numbering Templates | — | — | TANPA MOCKUP | 2026-12-28 | Kode pajak referensi saja (OD-03) |
| SCR-AUD-01 | Audit & Security Logs | — | — | TANPA MOCKUP | 2026-12-28 | Masking sensitive field (INV-27) |
| SCR-DOCLIB-01 | Document Library & Transaction Attachments | — | — | TANPA MOCKUP | 2026-12-29 | R0 storage: upload/download/deactivate; upload rules INV-29; attachment transaksi R1 |
| SCR-HEALTH-01 | System Health | — | — | TANPA MOCKUP | 2026-12-29 | FR-101: 8 komponen; komponen belum ada = NOT_CONFIGURED (INV-33) |
| SCR-BACKUP-01 | Backup & Restore | — | — | TANPA MOCKUP | 2026-12-29 | FR-102; US-072; restore drill terisolasi; enkripsi AES-256-GCM + key recovery (ADR-014; OQ1 Opsi (a)); default fail-closed bila belum dikonfigurasi |

Status:
- `SIAP` — snapshot tersimpan, siap dipakai sebagai referensi stage UI.
- `DRAFT` — mockup ada di Stitch tetapi belum diekspor/disinkronkan; stage UI untuk screen ini belum boleh menyatakan "sesuai mockup".
- `TANPA MOCKUP` — kerjakan dari pola halaman Sitemap §4.

## 3. Aturan ringkas (detail: docs/08 §5)

1. **Referensi visual saja.** Mockup bukan sumber business rule, permission, ataupun keputusan teknis. Layer menang: SSoT > PRD > ARD > Sitemap v1.0 > mockup > preferensi agent.
2. **Bahasa Indonesia.** Teks placeholder mockup tidak disalin ke kode; semua UI string lewat resource i18n (AGENTS §8).
3. **Permission-aware wajib.** Mockup tidak menggambarkan otorisasi; tampilan per role tetap mengikuti Sitemap §3 dan INV-26.
4. **Angka dummy.** Nilai di mockup adalah dummy; angka nyata hanya dari API (INV-02/19); dilarang menulis logika perhitungan di client untuk meniru mockup.
5. **Jangan copy kode mentah.** Bangun ulang dengan Tailwind + shadcn/ui sesuai ARD §4; dependency baru harus di-pin dan dicek lisensinya (INV-32).
6. **State & responsive tetap wajib** meskipun mockup hanya menampilkan satu kondisi (Sitemap §10.3, §11).
7. **Konflik mockup vs Sitemap** → ikuti Sitemap, catat `CONFLICT` di artefak ECC, usulkan revisi mockup.

## 4. Alur kerja per screen (ringkas)

```text
Export dari Stitch (PNG ± HTML)
  → simpan docs/ux/mockups/<SCR-ID>/
  → tambah/update baris index (§2)
  → isi screen task card (docs/08 §9)
  → /ecc-prep <task-id> menyebut Screen ID + path mockup
```
