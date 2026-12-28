"use client";

// SCR-SHELL-01: permission-aware shell navigation (FR-002; INV-26; Sitemap §3).
import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import type { ReactNode } from "react";
import { apiFetch } from "@/lib/api-client";
import { t } from "@/lib/i18n";
import { visibleNav } from "@/lib/permissions";
import type { Me } from "@/lib/types";
import { Button } from "@/components/ui/Button";
import { ErrorMessage, StateMessage } from "@/components/ui/Card";

export function AppShell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const meQuery = useQuery({ queryKey: ["me"], queryFn: () => apiFetch<Me>("/auth/me") });

  if (meQuery.isLoading) {
    return (
      <main className="p-6">
        <StateMessage text={t("common.loading")} />
      </main>
    );
  }
  if (meQuery.isError || !meQuery.data) {
    return (
      <main className="mx-auto max-w-md p-6">
        <ErrorMessage text={t("common.notAuthorized")} />
        <a className="mt-3 inline-block text-sm text-blue-700 underline" href="/login">
          {t("login.title")}
        </a>
      </main>
    );
  }

  const me = meQuery.data;
  const nav = visibleNav(me.permissions);

  async function logout() {
    await apiFetch("/auth/logout", { method: "POST" });
    router.push("/login");
  }

  return (
    <div className="flex min-h-screen">
      <aside className="w-64 border-r border-slate-200 bg-slate-50 p-4">
        <div className="mb-6">
          <div className="text-lg font-bold">{t("app.name")}</div>
          <div className="text-xs text-slate-600">{me.workspace_name ?? "-"}</div>
          <div className="text-xs text-slate-500">{me.company_display_name ?? "-"}</div>
          <div className="mt-1 text-[11px] text-slate-400">{t("nav.singleCompanyNote")}</div>
        </div>
        <nav className="space-y-1" aria-label="Navigasi utama">
          {nav.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              className={`block rounded-md px-3 py-2 text-sm ${
                pathname.startsWith(item.href)
                  ? "bg-blue-100 font-medium text-blue-900"
                  : "text-slate-700 hover:bg-slate-100"
              }`}
            >
              {t(item.labelKey)}
            </Link>
          ))}
        </nav>
        <div className="mt-6">
          <Button variant="secondary" onClick={logout} className="w-full">
            {t("nav.logout")}
          </Button>
        </div>
        <p className="mt-6 text-[11px] leading-snug text-slate-500">
          {t("security.uiHidingNotControl")}
        </p>
      </aside>
      <main className="flex-1 p-6">{children}</main>
    </div>
  );
}
