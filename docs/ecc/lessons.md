# Lessons Learned (append-only)

Format: YYYY-MM-DD | task-id | pelajaran | tindakan

Dibaca agent di awal sesi (docs/00-document-map.md §5). Jangan edit entri lama.

2026-12-28 | T-20261228-r0-foundation-workspace-auth | Validasi field (mis. ISO currency) wajib ada di skema update, bukan hanya create | Tambahkan test PATCH invalid untuk setiap resource master sebelum review
2026-12-28 | T-20261228-r0-foundation-workspace-auth | Landing setelah login harus permission-aware; role non-admin tidak boleh diarahkan ke halaman yang butuh permission lain | Gunakan visibleNav/permission-based redirect + test e2e per role
2026-12-28 | T-20261228-r0-foundation-workspace-auth | Status membership aktif harus diverifikasi di setiap request auth, bukan hanya saat login | Cek membership + tenant di dependency sesi; tambah test negatif
2026-12-28 | T-20261228-r0-foundation-workspace-auth | Test yang meng-override dependency auth tidak membuktikan jalur HTTP nyata (kasus reaktivasi lolos palsu) | Tambah minimal satu test HTTP penuh tanpa override get_current_scope untuk alur kritis
2026-12-28 | T-20261228-r0-foundation-workspace-auth | Migration drift tersembunyi saat test memakai create_all metadata | Tambah migration smoke test: alembic upgrade head lalu panggil endpoint nyata
2026-12-28 | T-20261228-r0-foundation-workspace-auth | Scope company dalam satu workspace wajib difilter di semua query (company/branch/user/role), bukan hanya workspace_id | Terapkan filter company_id + test negatif lintas company
