import { describe, expect, it } from "vitest";
import { handlers, demoMe } from "@/lib/mocks/handlers";

describe("MSW handlers follow the draft API contract", () => {
  it("registers handlers for all R0 endpoint families", () => {
    expect(handlers.length).toBeGreaterThan(20);
  });

  it("me payload matches Me contract", () => {
    const me = demoMe();
    expect(me.user.email).toBe("admin@example.com");
    expect(me.permissions).toContain("audit.view");
    expect(me.permissions).toContain("master_data.create");
    expect(typeof me.csrf_token).toBe("string");
  });
});
