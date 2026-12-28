"use client";

// SCR-BACKUP-01 Backup & Restore: FR-102 AC-2/AC-4/AC-6; INV-26/33.
// Fail-closed: backup without configured encryption stays FAILED (OQ1).
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { apiFetch } from "@/lib/api-client";
import { t } from "@/lib/i18n";
import { can } from "@/lib/permissions";
import type { BackupRun, BackupStatus, ListEnvelope, Me } from "@/lib/types";
import { Button } from "@/components/ui/Button";
import { Card, ErrorMessage, StateMessage } from "@/components/ui/Card";

const STATUS_CLASS: Record<string, string> = {
  VERIFIED: "bg-green-100 text-green-800",
  FAILED: "bg-red-100 text-red-800",
  RUNNING: "bg-yellow-100 text-yellow-900",
};

function RunLine({ label, run }: { label: string; run: BackupRun | null }) {
  if (!run) return <div className="text-sm text-slate-500">{label}: -</div>;
  return (
    <div className="space-y-1 text-sm">
      <div className="font-medium">{label}</div>
      <div className="flex flex-wrap items-center gap-2">
        <span
          className={`rounded-full px-2 py-0.5 text-xs font-medium ${
            STATUS_CLASS[run.status] ?? "bg-slate-100 text-slate-700"
          }`}
        >
          {run.status}
        </span>
        <span className="text-slate-500">{run.started_at}</span>
        <span className="text-xs text-slate-600">
          {t("backup.verificationCol")}: {run.verification_status}
        </span>
        <span className="text-xs text-slate-600">
          {t("backup.encryptionCol")}: {run.encryption_status}
        </span>
      </div>
      {run.error_summary ? (
        <div className="text-xs text-red-700">{run.error_summary}</div>
      ) : null}
    </div>
  );
}

export function BackupView() {
  const qc = useQueryClient();
  const [message, setMessage] = useState<string | null>(null);
  const meQuery = useQuery({ queryKey: ["me"], queryFn: () => apiFetch<Me>("/auth/me") });
  const perms = meQuery.data?.permissions ?? [];
  const canView = can(perms, "backup.view");
  const canRun = can(perms, "backup.run");

  const statusQuery = useQuery({
    queryKey: ["backup-status"],
    queryFn: () => apiFetch<BackupStatus>("/backup/status"),
    enabled: meQuery.isSuccess && canView,
  });
  const runsQuery = useQuery({
    queryKey: ["backup-runs"],
    queryFn: () => apiFetch<ListEnvelope<BackupRun>>("/backup/runs?page=1&page_size=100"),
    enabled: meQuery.isSuccess && canView,
  });

  const triggerBackup = useMutation({
    mutationFn: () =>
      apiFetch<BackupRun>("/backup/runs", {
        method: "POST",
        headers: { "Idempotency-Key": crypto.randomUUID() },
      }),
    onSuccess: () => {
      setMessage(t("backup.triggered"));
      void qc.invalidateQueries({ queryKey: ["backup-status"] });
      void qc.invalidateQueries({ queryKey: ["backup-runs"] });
    },
  });
  const triggerDrill = useMutation({
    mutationFn: () =>
      apiFetch<BackupRun>("/backup/restore-drill", {
        method: "POST",
        headers: { "Idempotency-Key": crypto.randomUUID() },
      }),
    onSuccess: () => {
      setMessage(t("backup.triggered"));
      void qc.invalidateQueries({ queryKey: ["backup-status"] });
      void qc.invalidateQueries({ queryKey: ["backup-runs"] });
    },
  });

  if (meQuery.isLoading) return <StateMessage text={t("common.loading")} />;
  if (meQuery.isError) return <ErrorMessage text={t("common.error")} />;
  if (!canView) return <StateMessage text={t("common.noPermission")} />;
  if (statusQuery.isLoading || runsQuery.isLoading) {
    return <StateMessage text={t("common.loading")} />;
  }
  if (statusQuery.isError || runsQuery.isError || !statusQuery.data) {
    return <ErrorMessage text={t("common.error")} />;
  }

  const status = statusQuery.data;
  const runs = runsQuery.data?.data ?? [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold">{t("backup.title")}</h1>
          <p className="max-w-2xl text-xs text-slate-500">{t("backup.note")}</p>
        </div>
        {canRun ? (
          <div className="flex gap-2">
            <Button
              onClick={() => {
                if (window.confirm(t("backup.confirmBackup"))) {
                  triggerBackup.mutate();
                }
              }}
              disabled={triggerBackup.isPending}
            >
              {t("backup.runBackup")}
            </Button>
            <Button
              variant="secondary"
              onClick={() => {
                if (window.confirm(t("backup.confirmDrill"))) {
                  triggerDrill.mutate();
                }
              }}
              disabled={triggerDrill.isPending}
            >
              {t("backup.runDrill")}
            </Button>
          </div>
        ) : null}
      </div>

      {message ? <p className="text-sm text-green-700">{message}</p> : null}
      {triggerBackup.isError || triggerDrill.isError ? (
        <ErrorMessage text={t("common.error")} />
      ) : null}

      <Card title={t("backup.statusTitle")}>
        <div className="grid gap-4 md:grid-cols-2">
          <RunLine label={t("backup.lastBackup")} run={status.last_backup} />
          <RunLine label={t("backup.lastDrill")} run={status.last_restore_drill} />
        </div>
      </Card>

      <Card title={t("backup.runsTitle")}>
        {runs.length === 0 ? (
          <StateMessage text={t("backup.empty")} />
        ) : (
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b text-slate-600">
                <th className="py-2">{t("backup.kindCol")}</th>
                <th>{t("backup.statusCol")}</th>
                <th>{t("backup.startedCol")}</th>
                <th>{t("backup.durationCol")}</th>
                <th>{t("backup.verificationCol")}</th>
                <th>{t("backup.encryptionCol")}</th>
                <th>{t("backup.errorCol")}</th>
              </tr>
            </thead>
            <tbody>
              {runs.map((run) => (
                <tr key={run.id} className="border-b align-top">
                  <td className="py-2 font-mono text-xs">{run.kind}</td>
                  <td>
                    <span
                      className={`rounded-full px-2 py-0.5 text-xs font-medium ${
                        STATUS_CLASS[run.status] ?? "bg-slate-100 text-slate-700"
                      }`}
                    >
                      {run.status}
                    </span>
                  </td>
                  <td className="text-xs">{run.started_at}</td>
                  <td className="text-xs">{run.duration_ms ?? "-"}</td>
                  <td className="text-xs">{run.verification_status}</td>
                  <td className="text-xs">{run.encryption_status}</td>
                  <td className="max-w-xs text-xs text-slate-600">
                    {run.error_summary ?? "-"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>
    </div>
  );
}
