# Lessons Learned (append-only)

Format: YYYY-MM-DD | task-id | pelajaran | tindakan

Dibaca agent di awal sesi (docs/00-document-map.md §5). Jangan edit entri lama.

2026-12-28 | T-20261228-r0-foundation-workspace-auth | Validasi field (mis. ISO currency) wajib ada di skema update, bukan hanya create | Tambahkan test PATCH invalid untuk setiap resource master sebelum review
2026-12-28 | T-20261228-r0-foundation-workspace-auth | Landing setelah login harus permission-aware; role non-admin tidak boleh diarahkan ke halaman yang butuh permission lain | Gunakan visibleNav/permission-based redirect + test e2e per role
2026-12-28 | T-20261228-r0-foundation-workspace-auth | Status membership aktif harus diverifikasi di setiap request auth, bukan hanya saat login | Cek membership + tenant di dependency sesi; tambah test negatif
2026-12-28 | T-20261228-r0-foundation-workspace-auth | Test yang meng-override dependency auth tidak membuktikan jalur HTTP nyata (kasus reaktivasi lolos palsu) | Tambah minimal satu test HTTP penuh tanpa override get_current_scope untuk alur kritis
2026-12-28 | T-20261228-r0-foundation-workspace-auth | Migration drift tersembunyi saat test memakai create_all metadata | Tambah migration smoke test: alembic upgrade head lalu panggil endpoint nyata
2026-12-28 | T-20261228-r0-foundation-workspace-auth | Scope company dalam satu workspace wajib difilter di semua query (company/branch/user/role), bukan hanya workspace_id | Terapkan filter company_id + test negatif lintas company

2026-12-29 | T-20261229-r0-documents-storage | Upload file wajib bounded read/streaming dengan batas dari config; download gunakan StreamingResponse | Jangan read() tanpa batas pada upload; pakai pola bounded read seperti import CSV
2026-12-29 | T-20261229-r0-documents-storage | Idempotency payload hash harus mencakup seluruh field input dan cleanup file harus commit-aware | Hash canonical semua field form; hapus file hanya bila transaksi belum commit
2026-12-29 | T-20261229-r0-documents-storage | Validasi whitespace/length field harus eksplisit di service sebelum DB (PostgreSQL 500 jika panjang berlebih) | Tambah test negatif whitespace dan max_length untuk field teks/header
2026-12-29 | T-20261229-r0-documents-storage | Test permission/cross-tenant harus mencakup semua endpoint (termasuk versions & deactivate) | Buat matriks endpoint x aksi (403) + endpoint x tenant (404) di test
2026-12-29 | T-20261229-r0-documents-storage | Config keamanan baru (Q10) harus masuk production guard dan mock kontrak frontend harus sinkron dengan seed permission | Perbarui PRODUCTION_REQUIRED_ENV + mocks/contract test setiap menambah config/permission

2026-12-29 | T-20261229-r0-system-health | Health check harus tetap mengembalikan status DOWN saat DB/session gagal; penulisan audit/alert best-effort dengan rollback agar tidak menjadi 500 | Bungkus evaluator + penulisan alert dengan try/except + safe rollback; test session rusak
2026-12-29 | T-20261229-r0-system-health | Redaksi kredensial URL DB harus mencakup query string dan seluruh parsing dibungkus fail-closed | Mask query keys sensitif + try/except seluruh masking; test URL query credentials
2026-12-29 | T-20261229-r0-system-health | Komponen sistem yang belum ada di stack harus dilaporkan NOT_CONFIGURED, bukan OK (INV-33) | Gunakan enum status eksplisit + detail OD terkait
2026-12-29 | T-20261229-r0-system-health | State UI (loading/empty/error/permission) wajib ada test-nya sesuai docs/06 §4.4 | Tambah test loading/empty/error/permission per view
2026-12-29 | T-20261229-r0-system-health | E2E harus memverifikasi seluruh komponen/field yang dijanjikan step plan, bukan hanya sebagian | Loop seluruh komponen + assertion field redaksi

2026-12-29 | T-20261229-r0-backup-restore | Restore drill tidak boleh mengklaim database_restored/integrity tanpa memvalidasi dump (SQLite PRAGMA integrity_check; PostgreSQL pg_restore --list) | Validasi DB nyata + test dump rusak; jangan set field sukses hanya dari keberadaan file
2026-12-29 | T-20261229-r0-backup-restore | Kredensial pg_dump tidak boleh di argv; gunakan PGPASSWORD + URL tanpa password; libpq butuh skema postgresql:// (bukan postgresql+psycopg://) | Normalkan scheme + sanitasi kredensial; test argv tidak memuat password
2026-12-29 | T-20261229-r0-backup-restore | Nilai path dari manifest arsip tetap input tidak tepercaya; validasi terhadap .. dan path absolut sebelum dipakai | Guard PurePosixPath untuk database.file/doc.path + test traversal
2026-12-29 | T-20261229-r0-backup-restore | Replay Idempotency-Key pada resource deployment-level harus terikat scope pemanggil dan tahan race unique constraint | Bandingkan scope+kind; tangkap IntegrityError → replay/409 IDEMPOTENCY_CONFLICT
2026-12-29 | T-20261229-r0-backup-restore | Fitur dengan TODO-DECISION blocking (enkripsi OQ1) harus fail-closed: status gagal jujur + alasan ter-redaksi, dan Gate 2 ditandai HOLD bukan selesai | Guard fail-closed + catat residual; jangan menandai VERIFIED sebelum syarat keamanan terpenuhi

2026-12-29 | T-20261229-r0-backup-restore | Keputusan PO dapat diberikan saat Gate 2 dan mengubah status OQ dari OPEN menjadi DECIDED tanpa implementasi menyusul otomatis | Catat keputusan di plan/laporan + buka follow-up eksplisit; jangan klaim acceptance criteria yang belum diimplementasikan

2026-12-29 | T-20261229-r0-backup-restore | Enkripsi arsip backup wajib AEAD dengan nonce unik, tag terautentikasi, dan pembersihan plaintext fail-closed; default tidak terkonfigurasi harus menolak VERIFIED | Format MAGIC+nonce+tag, streaming, unlink plaintext dalam try, wajib checksum saat drill; test negatif key salah/tampered/config invalid
2026-12-29 | T-20261229-r0-backup-restore | Pin dependency kripto harus sinkron di seluruh manifest (requirements.txt + pyproject.toml) dan tool native (pg_dump) tersedia di CI | Verifikasi versi/lisensi/wheel digest dari sumber resmi; sinkronkan manifest + CI; reviewer memeriksa keduanya
