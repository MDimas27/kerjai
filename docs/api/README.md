# api — OpenAPI Snapshots & Conventions

- Konvensi API: `docs/05-api-conventions.md` (base path `/api/v1`, error envelope, header wajib, idempotency).
- Snapshot OpenAPI R0: **`docs/api/openapi-r0.json`** (59 path; FastAPI `app.openapi()` — sumber kebenaran kontrak runtime).
- Regenerasi snapshot:

```powershell
cd backend
.\.venv\Scripts\python -c "import json; from app.main import create_app; open('../docs/api/openapi-r0.json','w',encoding='utf-8').write(json.dumps(create_app().openapi(), indent=2, ensure_ascii=False))"
```

Cakupan R0: auth/session (`/auth/*`), workspace/company/branch, identity users/roles/permissions, master data + CSV import, audit query/export/security events, documents (`/documents`: upload, list, detail, versions, download, update, deactivate), system health (`/system/health`, `/system/health/diagnostics`), backup (`/backup`: status, runs, restore-drill). Modul transaksi R1 akan menambah snapshot per release.
