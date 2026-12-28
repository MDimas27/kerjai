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
