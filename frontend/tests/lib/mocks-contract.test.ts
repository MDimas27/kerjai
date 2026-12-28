import { describe, expect, it } from "vitest";
import {
  demoBackupRun,
  demoHealth,
  demoMe,
  demoRoles,
  handlers,
} from "@/lib/mocks/handlers";

describe("MSW handlers follow the draft API contract", () => {
  it("registers handlers for all R0 endpoint families", () => {
    expect(handlers.length).toBeGreaterThan(20);
  });

  it("me payload matches Me contract", () => {
    const me = demoMe();
    expect(me.user.email).toBe("admin@example.com");
    expect(me.permissions).toContain("audit.view");
    expect(me.permissions).toContain("master_data.create");
    expect(me.permissions).toContain("document.view");
    expect(me.permissions).toContain("document.create");
    expect(me.permissions).toContain("document.admin");
    expect(me.permissions).toContain("system.view");
    expect(me.permissions).toContain("system.export");
    expect(me.permissions).toContain("backup.view");
    expect(me.permissions).toContain("backup.run");
    expect(typeof me.csrf_token).toBe("string");
  });

  it("backup mock payloads match BackupRun/BackupStatus contract (FR-102)", () => {
    expect(demoBackupRun.kind).toBe("BACKUP");
    expect(demoBackupRun.status).toBe("FAILED");
    expect(demoBackupRun.encryption_status).toBe("NONE");
    expect(demoBackupRun.verification_status).toBe("FAILED");
    expect(demoBackupRun.error_summary).toContain("TODO-DECISION(OQ1)");
    expect(demoBackupRun.checksum_sha256).toMatch(/^[0-9a-f]{64}$/);

    const byName = Object.fromEntries(
      demoHealth.components.map((c) => [c.name, c.status]),
    );
    expect(byName.backup).toBe("DEGRADED");
    expect(demoHealth.versions.alembic_head).toBe("0009_backup_run");
  });

  it("mock roles mirror document permission skeleton (R2-09)", () => {
    const byCode = Object.fromEntries(demoRoles.map((r) => [r.code, r.permissions]));
    expect(byCode.sales).toContain("document.create");
    expect(byCode.operations).toContain("document.view");
    expect(byCode.operations).not.toContain("document.create");
    expect(byCode.auditor).toContain("document.export");
  });
});
