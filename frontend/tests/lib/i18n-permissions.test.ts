import { describe, expect, it } from "vitest";
import { t } from "@/lib/i18n";
import { NAV_ITEMS, can, visibleNav } from "@/lib/permissions";

describe("i18n Bahasa Indonesia", () => {
  it("returns Indonesian strings", () => {
    expect(t("login.title")).toBe("Masuk ke KERJAI");
    expect(t("users.invite")).toBe("Undang pengguna");
    expect(t("unknown.key")).toBe("unknown.key");
  });
});

describe("permission-aware navigation (INV-26)", () => {
  it("shows only permitted menus", () => {
    expect(visibleNav(["audit.view"]).map((i) => i.href)).toEqual(["/settings/audit"]);
    expect(visibleNav(["system.view"]).map((i) => i.href)).toEqual([
      "/settings/system-health",
    ]);
    expect(visibleNav(["backup.view"]).map((i) => i.href)).toEqual(["/settings/backup"]);
    expect(visibleNav([])).toEqual([]);
    expect(can(["master_data.view"], "master_data.view")).toBe(true);
    expect(can(["master_data.view"], "master_data.create")).toBe(false);
  });

  it("declares every nav item with a permission", () => {
    expect(NAV_ITEMS.length).toBeGreaterThan(0);
    for (const item of NAV_ITEMS) {
      expect(item.permission).toMatch(/^[a-z_]+\.[a-z]+$/);
    }
  });
});
