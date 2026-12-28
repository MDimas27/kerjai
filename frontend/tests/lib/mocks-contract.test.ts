import { describe, expect, it } from "vitest";
import { demoMe, demoRoles, handlers } from "@/lib/mocks/handlers";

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

  it("mock roles mirror document permission skeleton (R2-09)", () => {
    const byCode = Object.fromEntries(demoRoles.map((r) => [r.code, r.permissions]));
    expect(byCode.sales).toContain("document.create");
    expect(byCode.operations).toContain("document.view");
    expect(byCode.operations).not.toContain("document.create");
    expect(byCode.auditor).toContain("document.export");
  });
});
