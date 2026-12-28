export type User = {
  id: string;
  email: string;
  display_name: string;
  status: "INVITED" | "ACTIVE" | "INACTIVE" | "LOCKED";
  created_at: string;
  updated_at: string;
};

export type Membership = {
  workspace_id: string;
  workspace_name: string;
  company_id: string | null;
  company_display_name: string | null;
  status: string;
};

export type Me = {
  user: User;
  workspace_id: string;
  workspace_name: string | null;
  company_id: string | null;
  company_display_name: string | null;
  permissions: string[];
  csrf_token: string;
  mfa_required?: boolean;
  mfa_enforced?: boolean;
};

export type LoginResponse = {
  user: User;
  memberships: Membership[];
  csrf_token: string;
};

export type Workspace = {
  id: string;
  name: string;
  status: "ACTIVE" | "INACTIVE";
  created_at: string;
  updated_at: string;
};

export type Company = {
  id: string;
  workspace_id: string;
  legal_name: string;
  display_name: string;
  base_currency: string;
  timezone: string;
  address: string | null;
  status: "ACTIVE" | "INACTIVE";
  created_at: string;
  updated_at: string;
};

export type Branch = {
  id: string;
  workspace_id: string;
  company_id: string;
  name: string;
  status: "ACTIVE" | "INACTIVE";
  created_at: string;
  updated_at: string;
};

export type Role = {
  code: string;
  name: string;
  permissions: string[];
};

export type RoleAssignment = {
  id: string;
  role_code: string;
  user_id: string;
  workspace_id: string;
  company_id: string | null;
};

export type MasterEntity = {
  id: string;
  code: string;
  name: string;
  status: "ACTIVE" | "INACTIVE";
  base_uom_id?: string;
  description?: string | null;
  address?: string | null;
  email?: string | null;
  phone?: string | null;
};

export type ListEnvelope<T> = {
  data: T[];
  meta: { page: number; page_size: number; total: number; filters_applied: Record<string, unknown> };
};

export type DocumentItem = {
  id: string;
  workspace_id: string;
  company_id: string;
  branch_id: string | null;
  name: string;
  description: string | null;
  mime_type: string;
  size_bytes: number;
  checksum_sha256: string;
  version: number;
  status: "ACTIVE" | "INACTIVE";
  classification: string | null;
  malware_scan_status: string;
  retention_policy: string | null;
  legal_hold: boolean;
  created_at: string;
  updated_at: string;
};

export type DocumentVersion = {
  id: string;
  document_id: string;
  version: number;
  size_bytes: number;
  checksum_sha256: string;
  mime_type: string;
  created_by: string | null;
  created_at: string;
};

export type HealthStatus = "OK" | "DEGRADED" | "DOWN" | "NOT_CONFIGURED";

export type HealthComponent = {
  name: string;
  status: HealthStatus;
  detail: string | null;
};

export type HealthReport = {
  overall_status: HealthStatus;
  generated_at: string;
  components: HealthComponent[];
  versions: {
    app: string;
    python: string;
    alembic_head: string | null;
  };
};

export type DiagnosticSnapshot = HealthReport & {
  environment: string;
  config: Record<string, unknown>;
};

export type BackupKind = "BACKUP" | "RESTORE_DRILL";
export type BackupRunStatus = "RUNNING" | "VERIFIED" | "FAILED";

export type BackupRun = {
  id: string;
  kind: BackupKind;
  status: BackupRunStatus;
  started_at: string;
  finished_at: string | null;
  duration_ms: number | null;
  size_bytes: number | null;
  checksum_sha256: string | null;
  encryption_status: string;
  encryption_algorithm: string | null;
  storage_location: string | null;
  verification_status: string;
  verification_detail: string | null;
  error_summary: string | null;
  result_summary: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
};

export type BackupStatus = {
  last_backup: BackupRun | null;
  last_restore_drill: BackupRun | null;
  backup_component_status: string;
};

export type AuditEvent = {
  id: string;
  actor: string;
  action: string;
  entity: string;
  entity_id: string | null;
  occurred_at: string;
  before: Record<string, unknown> | null;
  after: Record<string, unknown> | null;
  reason: string | null;
  request_id: string | null;
  source: string;
};

export type SecurityEvent = {
  id: string;
  event_type: string;
  actor_email: string | null;
  workspace_id: string | null;
  occurred_at: string;
  details: Record<string, unknown> | null;
  request_id: string | null;
};

export type ErrorEnvelope = {
  error: {
    code: string;
    message: string;
    details: { field?: string; issue?: string }[];
    correlation_id: string;
  };
};
