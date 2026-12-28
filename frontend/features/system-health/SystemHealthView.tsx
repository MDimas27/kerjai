"use client";

// SCR-HEALTH-01 System Health: FR-101 AC-1..4; INV-26/33; OD-07/08/09/18/23 seams.
// No client-side evaluation: the backend computes all statuses (INV-33).
import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "@/lib/api-client";
import { t } from "@/lib/i18n";
import { can } from "@/lib/permissions";
import type { HealthReport, HealthStatus, Me } from "@/lib/types";
import { Card, ErrorMessage, StateMessage } from "@/components/ui/Card";

const STATUS_CLASS: Record<HealthStatus, string> = {
  OK: "bg-green-100 text-green-800",
  DEGRADED: "bg-yellow-100 text-yellow-900",
  DOWN: "bg-red-100 text-red-800",
  NOT_CONFIGURED: "bg-slate-100 text-slate-600",
};

export function SystemHealthView() {
  const meQuery = useQuery({ queryKey: ["me"], queryFn: () => apiFetch<Me>("/auth/me") });
  const perms = meQuery.data?.permissions ?? [];
  const canView = can(perms, "system.view");
  const canExport = can(perms, "system.export");

  const healthQuery = useQuery({
    queryKey: ["system-health"],
    queryFn: () => apiFetch<HealthReport>("/system/health"),
    enabled: meQuery.isSuccess && canView,
  });

  if (meQuery.isLoading) return <StateMessage text={t("common.loading")} />;
  if (meQuery.isError) return <ErrorMessage text={t("common.error")} />;
  if (!canView) return <StateMessage text={t("common.noPermission")} />;
  if (healthQuery.isLoading) return <StateMessage text={t("common.loading")} />;
  if (healthQuery.isError || !healthQuery.data) {
    return <ErrorMessage text={t("common.error")} />;
  }

  const report = healthQuery.data;

  return (
    <div className="space-y-6">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold">{t("systemHealth.title")}</h1>
          <p className="text-xs text-slate-500">{t("systemHealth.note")}</p>
        </div>
        {canExport ? (
          <a
            className="rounded-md border border-slate-300 px-3 py-2 text-sm"
            href="/api/v1/system/health/diagnostics"
            download="system-health-diagnostics.json"
          >
            {t("systemHealth.downloadDiagnostics")}
          </a>
        ) : null}
      </div>

      <Card title={t("systemHealth.overall")}>
        <div className="flex flex-wrap items-center gap-4 text-sm">
          <span
            className={`rounded-full px-2 py-0.5 text-xs font-medium ${
              STATUS_CLASS[report.overall_status]
            }`}
          >
            {report.overall_status}
          </span>
          <span className="text-slate-500">{report.generated_at}</span>
        </div>
        <div className="mt-3 grid gap-1 text-sm md:grid-cols-3">
          <div>
            {t("systemHealth.versionsApp")}: {report.versions.app}
          </div>
          <div>
            {t("systemHealth.versionsPython")}: {report.versions.python}
          </div>
          <div>
            {t("systemHealth.versionsAlchemy")}: {report.versions.alembic_head ?? "-"}
          </div>
        </div>
      </Card>

      <Card title={t("systemHealth.components")}>
        {report.components.length === 0 ? (
          <StateMessage text={t("common.empty")} />
        ) : (
        <table className="w-full text-left text-sm">
          <thead>
            <tr className="border-b text-slate-600">
              <th className="py-2">{t("systemHealth.nameCol")}</th>
              <th>{t("systemHealth.statusCol")}</th>
              <th>{t("systemHealth.detailCol")}</th>
            </tr>
          </thead>
          <tbody>
            {report.components.map((component) => (
              <tr key={component.name} className="border-b align-top">
                <td className="py-2 font-mono text-xs">{component.name}</td>
                <td>
                  <span
                    className={`rounded-full px-2 py-0.5 text-xs font-medium ${
                      STATUS_CLASS[component.status]
                    }`}
                  >
                    {component.status}
                  </span>
                </td>
                <td className="text-xs text-slate-600">{component.detail ?? "-"}</td>
              </tr>
            ))}
          </tbody>
        </table>
        )}
      </Card>
    </div>
  );
}
