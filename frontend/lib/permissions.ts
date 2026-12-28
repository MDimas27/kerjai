// UI permission-aware rendering only. Server-side authorization remains the
// control (INV-26; Sitemap §1.4). Hidden menu != permission.

export type NavItem = {
  href: string;
  labelKey: string;
  permission: string;
};

export const NAV_ITEMS: NavItem[] = [
  { href: "/settings/workspace", labelKey: "nav.workspace", permission: "company.view" },
  { href: "/settings/users", labelKey: "nav.users", permission: "user.view" },
  { href: "/settings/roles", labelKey: "nav.roles", permission: "role.view" },
  { href: "/settings/master-data", labelKey: "nav.masterData", permission: "master_data.view" },
  { href: "/settings/audit", labelKey: "nav.audit", permission: "audit.view" },
  { href: "/documents", labelKey: "nav.documents", permission: "document.view" },
  { href: "/settings/system-health", labelKey: "nav.systemHealth", permission: "system.view" },
  { href: "/settings/backup", labelKey: "nav.backup", permission: "backup.view" },
];

export function can(permissions: readonly string[], code: string): boolean {
  return permissions.includes(code);
}

export function visibleNav(permissions: readonly string[]): NavItem[] {
  return NAV_ITEMS.filter((item) => can(permissions, item.permission));
}
