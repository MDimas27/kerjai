"use client";

// SCR-SHELL-02/01 landing after login: permission-aware (FR-002; INV-26).
// Avoids hard-landing users on a page their role cannot view (F-02).
import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { apiFetch } from "@/lib/api-client";
import { t } from "@/lib/i18n";
import { visibleNav } from "@/lib/permissions";
import type { Me } from "@/lib/types";
import { Card, ErrorMessage, StateMessage } from "@/components/ui/Card";

export function LandingView() {
  const meQuery = useQuery({ queryKey: ["me"], queryFn: () => apiFetch<Me>("/auth/me") });

  if (meQuery.isLoading) return <StateMessage text={t("common.loading")} />;
  if (meQuery.isError || !meQuery.data) return <ErrorMessage text={t("common.error")} />;

  const me = meQuery.data;
  const nav = visibleNav(me.permissions);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">{t("landing.title")}</h1>
        <p className="text-sm text-slate-600">
          {t("landing.welcome")}, {me.user.display_name}
        </p>
      </div>
      <Card title={t("landing.scope")}>
        <p className="text-sm text-slate-700">
          {me.workspace_name ?? "-"} · {me.company_display_name ?? "-"}
        </p>
      </Card>
      <Card title={t("nav.workspace")}>
        {nav.length === 0 ? (
          <StateMessage text={t("landing.noAccess")} />
        ) : (
          <ul className="grid gap-2 md:grid-cols-2">
            {nav.map((item) => (
              <li key={item.href}>
                <Link
                  href={item.href}
                  className="block rounded-md border border-slate-200 p-3 text-sm hover:bg-slate-50"
                >
                  {t(item.labelKey)}
                </Link>
              </li>
            ))}
          </ul>
        )}
      </Card>
    </div>
  );
}
