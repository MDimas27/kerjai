// MSW handlers follow the draft API contract (docs/05; docs/08 §2 point 3).
// Payload shapes mirror the FastAPI schemas in backend/app/modules.
import { http, HttpResponse } from "msw";

const now = "2026-12-28T00:00:00Z";

const demoUser = {
  id: "00000000-0000-0000-0000-000000000001",
  email: "admin@example.com",
  display_name: "Admin",
  status: "ACTIVE",
  created_at: now,
  updated_at: now,
};

const demoMembership = {
  workspace_id: "00000000-0000-0000-0000-000000000010",
  workspace_name: "Workspace Demo",
  company_id: "00000000-0000-0000-0000-000000000100",
  company_display_name: "Demo",
  status: "ACTIVE",
};

const ownerPermissions = [
  "workspace.view",
  "workspace.update",
  "workspace.admin",
  "company.view",
  "company.create",
  "company.update",
  "company.admin",
  "branch.view",
  "branch.create",
  "branch.update",
  "user.view",
  "user.create",
  "user.update",
  "user.admin",
  "role.view",
  "role.admin",
  "master_data.view",
  "master_data.create",
  "master_data.update",
  "master_data.admin",
  "master_data.export",
  "audit.view",
  "audit.export",
  "document.view",
  "document.create",
  "document.update",
  "document.admin",
  "document.export",
  "system.view",
  "system.export",
  "backup.view",
  "backup.run",
];

export const demoRoles = [
  { code: "owner", name: "Owner", permissions: ownerPermissions },
  { code: "admin", name: "Admin", permissions: ownerPermissions.filter((p) => !p.endsWith(".post")) },
  {
    code: "finance",
    name: "Finance",
    permissions: ["master_data.view", "audit.view", "document.view", "document.create"],
  },
  {
    code: "sales",
    name: "Sales",
    permissions: [
      "master_data.view",
      "master_data.create",
      "master_data.update",
      "document.view",
      "document.create",
    ],
  },
  {
    code: "purchasing",
    name: "Purchasing",
    permissions: [
      "master_data.view",
      "master_data.create",
      "master_data.update",
      "document.view",
      "document.create",
    ],
  },
  {
    code: "warehouse",
    name: "Warehouse",
    permissions: ["master_data.view", "master_data.update", "document.view"],
  },
  {
    code: "operations",
    name: "Operations",
    permissions: ["master_data.view", "audit.view", "document.view"],
  },
  {
    code: "auditor",
    name: "Auditor",
    permissions: [
      "master_data.view",
      "audit.view",
      "audit.export",
      "document.view",
      "document.export",
    ],
  },
];

const demoCompany = {
  id: demoMembership.company_id,
  workspace_id: demoMembership.workspace_id,
  legal_name: "PT Demo",
  display_name: "Demo",
  base_currency: "IDR",
  timezone: "Asia/Jakarta",
  address: null,
  status: "ACTIVE",
  created_at: now,
  updated_at: now,
};

const demoAudit = [
  {
    id: "00000000-0000-0000-0000-000000000201",
    actor: "admin@example.com",
    action: "create",
    entity: "company",
    entity_id: demoCompany.id,
    occurred_at: now,
    before: null,
    after: { display_name: "Demo", password: "***" },
    reason: null,
    request_id: "demo-corr",
    source: "api",
  },
];

const masterResources = [
  "items",
  "customers",
  "suppliers",
  "warehouses",
  "uoms",
  "tax-codes",
  "currencies",
];

const demoDocument = {
  id: "00000000-0000-0000-0000-000000000901",
  workspace_id: demoMembership.workspace_id,
  company_id: demoMembership.company_id,
  branch_id: null,
  name: "Dokumen Demo",
  description: null,
  mime_type: "text/plain",
  size_bytes: 17,
  checksum_sha256: "a".repeat(64),
  version: 1,
  status: "ACTIVE",
  classification: null,
  malware_scan_status: "NOT_SCANNED",
  retention_policy: null,
  legal_hold: false,
  created_at: now,
  updated_at: now,
};

const demoDocumentVersion = {
  id: "00000000-0000-0000-0000-000000000903",
  document_id: demoDocument.id,
  version: 1,
  size_bytes: 17,
  checksum_sha256: "a".repeat(64),
  mime_type: "text/plain",
  created_by: demoUser.id,
  created_at: now,
};

export const demoBackupRun = {
  id: "00000000-0000-0000-0000-000000000951",
  kind: "BACKUP",
  status: "VERIFIED",
  started_at: now,
  finished_at: now,
  duration_ms: 12,
  size_bytes: 1024,
  checksum_sha256: "b".repeat(64),
  encryption_status: "ENCRYPTED",
  encryption_algorithm: "aes-256-gcm",
  storage_location: "backup-demo.tar.gz.enc",
  verification_status: "PASSED",
  verification_detail: "Backup terenkripsi dan terverifikasi (AES-256-GCM).",
  error_summary: null,
  result_summary: {
    archive_checksum_sha256: "a".repeat(64),
    archive_size_bytes: 1024,
  },
  created_at: now,
  updated_at: now,
};

export const demoHealth = {
  overall_status: "OK",
  generated_at: now,
  components: [
    { name: "database", status: "OK", detail: "Koneksi database tersedia." },
    { name: "storage", status: "OK", detail: "Direktori storage tersedia." },
    { name: "queue", status: "NOT_CONFIGURED", detail: "TODO-DECISION(OD-23)" },
    { name: "ai_runtime", status: "NOT_CONFIGURED", detail: "TODO-DECISION(OD-07)" },
    { name: "cloud_connection", status: "NOT_CONFIGURED", detail: "TODO-DECISION(OD-18)" },
    {
      name: "backup",
      status: "OK",
      detail: "Backup terverifikasi terakhir tersedia.",
    },
    { name: "license", status: "NOT_CONFIGURED", detail: "TODO-DECISION(OD-09)" },
    { name: "version", status: "OK", detail: "app 0.1.0" },
  ],
  versions: { app: "0.1.0", python: "3.14.11", alembic_head: "0009_backup_run" },
};

export const handlers = [
  http.post("/api/v1/auth/login", async ({ request }) => {
    const body = (await request.json()) as { email?: string; password?: string };
    if (!body.email || !body.password) {
      return HttpResponse.json(
        { error: { code: "VALIDATION_FAILED", message: "Data tidak valid.", details: [], correlation_id: "mock" } },
        { status: 422 },
      );
    }
    return HttpResponse.json({
      user: demoUser,
      memberships: [demoMembership],
      csrf_token: "mock-csrf-token",
    });
  }),
  http.post("/api/v1/auth/logout", () => HttpResponse.json({ status: "ok" })),
  http.post("/api/v1/auth/refresh", () => HttpResponse.json(demoMe())),
  http.get("/api/v1/auth/me", () => HttpResponse.json(demoMe())),
  http.post("/api/v1/auth/workspace-selection", () => HttpResponse.json(demoMe())),
  http.post("/api/v1/auth/accept-invite", () => HttpResponse.json(demoUser)),

  http.get("/api/v1/workspace", () =>
    HttpResponse.json({
      id: demoMembership.workspace_id,
      name: demoMembership.workspace_name,
      status: "ACTIVE",
      created_at: now,
      updated_at: now,
    }),
  ),
  http.patch("/api/v1/workspace", async ({ request }) => {
    const body = (await request.json()) as { name: string };
    return HttpResponse.json({
      id: demoMembership.workspace_id,
      name: body.name,
      status: "ACTIVE",
      created_at: now,
      updated_at: now,
    });
  }),
  http.post("/api/v1/workspace/deactivate", () =>
    HttpResponse.json({
      id: demoMembership.workspace_id,
      name: demoMembership.workspace_name,
      status: "INACTIVE",
      created_at: now,
      updated_at: now,
    }),
  ),
  http.get("/api/v1/companies", () => HttpResponse.json([demoCompany])),
  http.post("/api/v1/companies", async ({ request }) => {
    const body = (await request.json()) as Record<string, unknown>;
    return HttpResponse.json(
      { ...demoCompany, ...body, id: "00000000-0000-0000-0000-000000000101" },
      { status: 201 },
    );
  }),
  http.patch("/api/v1/companies/:id", async ({ request }) => {
    const body = (await request.json()) as Record<string, unknown>;
    return HttpResponse.json({ ...demoCompany, ...body });
  }),
  http.post("/api/v1/companies/:id/deactivate", () =>
    HttpResponse.json({ ...demoCompany, status: "INACTIVE" }),
  ),
  http.get("/api/v1/branches", () => HttpResponse.json([])),
  http.post("/api/v1/branches", async ({ request }) => {
    const body = (await request.json()) as { company_id: string; name: string };
    return HttpResponse.json(
      {
        id: "00000000-0000-0000-0000-000000000301",
        workspace_id: demoMembership.workspace_id,
        company_id: body.company_id,
        name: body.name,
        status: "ACTIVE",
        created_at: now,
        updated_at: now,
      },
      { status: 201 },
    );
  }),

  http.get("/api/v1/identity/users", () =>
    HttpResponse.json([
      demoUser,
      { ...demoUser, id: "00000000-0000-0000-0000-000000000002", email: "staff@example.com", display_name: "Staff", status: "INVITED" },
    ]),
  ),
  http.post("/api/v1/identity/users", async ({ request }) => {
    const body = (await request.json()) as { email: string; display_name: string };
    return HttpResponse.json(
      {
        user: { ...demoUser, id: "00000000-0000-0000-0000-000000000003", email: body.email, display_name: body.display_name, status: "INVITED" },
        invite_token: "mock-invite-token",
        invite_url: "/accept-invite?token=mock-invite-token",
        expires_at: now,
      },
      { status: 201 },
    );
  }),
  http.post("/api/v1/identity/users/:id/:action", ({ params }) =>
    HttpResponse.json({ ...demoUser, id: String(params.id), status: String(params.action).toUpperCase() }),
  ),
  http.get("/api/v1/identity/roles", () => HttpResponse.json(demoRoles)),
  http.get("/api/v1/identity/permissions", () =>
    HttpResponse.json(demoRoles.flatMap((r) => r.permissions)),
  ),
  http.get("/api/v1/identity/users/:id/role-assignments", () => HttpResponse.json([])),
  http.post("/api/v1/identity/users/:id/role-assignments", async ({ request, params }) => {
    const body = (await request.json()) as { role_code: string };
    return HttpResponse.json(
      {
        id: "00000000-0000-0000-0000-000000000401",
        role_code: body.role_code,
        user_id: String(params.id),
        workspace_id: demoMembership.workspace_id,
        company_id: demoMembership.company_id,
      },
      { status: 201 },
    );
  }),

  ...masterResources.flatMap((resource) => [
    http.get(`/api/v1/master/${resource}`, () =>
      HttpResponse.json({
        data: [],
        meta: { page: 1, page_size: 25, total: 0, filters_applied: {}, as_of: now },
      }),
    ),
    http.post(`/api/v1/master/${resource}`, async ({ request }) => {
      const body = (await request.json()) as { code?: string; name?: string };
      return HttpResponse.json(
        {
          id: "00000000-0000-0000-0000-000000000501",
          workspace_id: demoMembership.workspace_id,
          company_id: demoMembership.company_id,
          code: body.code ?? "KODE",
          name: body.name ?? "Nama",
          status: "ACTIVE",
          created_at: now,
          updated_at: now,
        },
        { status: 201 },
      );
    }),
  ]),
  http.post("/api/v1/master/:resource/import/preview", () =>
    HttpResponse.json({
      preview_id: "00000000-0000-0000-0000-000000000601",
      resource: "items",
      total_rows: 2,
      valid_rows: 1,
      error_rows: 1,
      errors: [{ row: 3, field: "code", issue: "duplicate_code_existing", value: "ITM-001" }],
      duplicate_candidates: [{ row: 3, field: "code", issue: "duplicate_code_existing", value: "ITM-001" }],
    }),
  ),
  http.post("/api/v1/master/:resource/import/commit", () =>
    HttpResponse.json({
      preview_id: "00000000-0000-0000-0000-000000000601",
      status: "COMMITTED",
      created: 1,
      ids: ["00000000-0000-0000-0000-000000000701"],
      idempotency_key: "mock-key",
      replayed: false,
    }),
  ),

  http.get("/api/v1/documents", () =>
    HttpResponse.json({
      data: [demoDocument],
      meta: { page: 1, page_size: 25, total: 1, filters_applied: {}, as_of: now },
    }),
  ),
  http.post("/api/v1/documents", async ({ request }) => {
    const body = await request.formData().catch(() => null);
    const name = body ? String(body.get("name") ?? "Dokumen") : "Dokumen";
    return HttpResponse.json(
      { ...demoDocument, id: "00000000-0000-0000-0000-000000000902", name },
      { status: 201 },
    );
  }),
  http.get("/api/v1/documents/:id", () => HttpResponse.json(demoDocument)),
  http.get("/api/v1/documents/:id/versions", () =>
    HttpResponse.json([demoDocumentVersion]),
  ),
  http.get("/api/v1/documents/:id/download", () =>
    new HttpResponse("demo file content", {
      headers: {
        "Content-Type": "text/plain",
        "Content-Disposition": "attachment; filename=demo.txt",
        "X-Checksum-SHA256": demoDocument.checksum_sha256,
      },
    }),
  ),
  http.patch("/api/v1/documents/:id", async ({ request }) => {
    const body = (await request.json()) as Record<string, unknown>;
    return HttpResponse.json({ ...demoDocument, ...body });
  }),
  http.post("/api/v1/documents/:id/deactivate", () =>
    HttpResponse.json({ ...demoDocument, status: "INACTIVE" }),
  ),

  http.get("/api/v1/backup/status", () =>
    HttpResponse.json({
      last_backup: demoBackupRun,
      last_restore_drill: null,
      backup_component_status: "OK",
    }),
  ),
  http.get("/api/v1/backup/runs", () =>
    HttpResponse.json({
      data: [demoBackupRun],
      meta: { page: 1, page_size: 25, total: 1, filters_applied: {}, as_of: now },
    }),
  ),
  http.post("/api/v1/backup/runs", () =>
    HttpResponse.json(
      {
        ...demoBackupRun,
        id: "00000000-0000-0000-0000-000000000952",
      },
      { status: 201 },
    ),
  ),
  http.post("/api/v1/backup/restore-drill", () =>
    HttpResponse.json(
      {
        ...demoBackupRun,
        id: "00000000-0000-0000-0000-000000000953",
        kind: "RESTORE_DRILL",
        encryption_status: "NONE",
        encryption_algorithm: null,
        verification_detail:
          "Restore drill terisolasi lulus (arsip terenkripsi didekripsi).",
        result_summary: {
          database_restored: true,
          database_validation: "sqlite_integrity_ok",
          documents_restored: 1,
          integrity: "passed",
          isolated_environment: true,
          decrypted: true,
        },
      },
      { status: 201 },
    ),
  ),

  http.get("/api/v1/system/health", () => HttpResponse.json(demoHealth)),
  http.get("/api/v1/system/health/diagnostics", () =>
    HttpResponse.json({
      ...demoHealth,
      environment: "development",
      config: { database_url: "postgresql+psycopg://kerjai:***@db:5432/kerjai" },
    }),
  ),

  http.get("/api/v1/audit/events", () =>
    HttpResponse.json({
      data: demoAudit,
      meta: { page: 1, page_size: 25, total: 1, filters_applied: {}, as_of: now },
    }),
  ),
  http.get("/api/v1/audit/security-events", () =>
    HttpResponse.json({
      data: [
        {
          id: "00000000-0000-0000-0000-000000000801",
          event_type: "LOGIN_SUCCESS",
          actor_email: "admin@example.com",
          workspace_id: demoMembership.workspace_id,
          occurred_at: now,
          details: null,
          request_id: "demo-corr",
        },
      ],
      meta: { page: 1, page_size: 25, total: 1, filters_applied: {}, as_of: now },
    }),
  ),
];

export function demoMe() {
  return {
    user: demoUser,
    workspace_id: demoMembership.workspace_id,
    workspace_name: demoMembership.workspace_name,
    company_id: demoMembership.company_id,
    company_display_name: demoMembership.company_display_name,
    permissions: ownerPermissions,
    csrf_token: "mock-csrf-token",
  };
}
