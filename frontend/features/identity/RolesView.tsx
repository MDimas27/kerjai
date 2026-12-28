"use client";

// SCR-ROLE-01: FR-002 AC-2/3; INV-26; Q9 role taxonomy skeleton.
import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "@/lib/api-client";
import { t } from "@/lib/i18n";
import type { Role } from "@/lib/types";
import { Card, ErrorMessage, StateMessage } from "@/components/ui/Card";

export function RolesView() {
  const rolesQuery = useQuery({
    queryKey: ["roles"],
    queryFn: () => apiFetch<Role[]>("/identity/roles"),
  });

  if (rolesQuery.isLoading) return <StateMessage text={t("common.loading")} />;
  if (rolesQuery.isError) return <ErrorMessage text={t("common.error")} />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">{t("roles.title")}</h1>
        <p className="text-sm text-slate-600">{t("roles.taxonomyNote")}</p>
      </div>
      <Card title={t("roles.matrix")}>
        <table className="w-full text-left text-sm">
          <thead>
            <tr className="border-b text-slate-600">
              <th className="py-2">{t("roles.code")}</th>
              <th>{t("roles.name")}</th>
              <th>{t("roles.permissions")}</th>
            </tr>
          </thead>
          <tbody>
            {rolesQuery.data?.map((role) => (
              <tr key={role.code} className="border-b align-top">
                <td className="py-2 font-mono text-xs">{role.code}</td>
                <td className="py-2">{role.name}</td>
                <td className="py-2">
                  <div className="flex flex-wrap gap-1">
                    {role.permissions.map((perm) => (
                      <span
                        key={perm}
                        className="rounded bg-slate-100 px-1.5 py-0.5 text-[11px] text-slate-700"
                      >
                        {perm}
                      </span>
                    ))}
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>
    </div>
  );
}
