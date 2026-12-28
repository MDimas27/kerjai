"use client";

// SCR-AUD-01: FR-100 AC-4/5; US-070/US-071; INV-27 masking.
import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { apiFetch } from "@/lib/api-client";
import { t } from "@/lib/i18n";
import { can } from "@/lib/permissions";
import type { AuditEvent, ListEnvelope, Me, SecurityEvent } from "@/lib/types";
import { Button } from "@/components/ui/Button";
import { Card, ErrorMessage, StateMessage } from "@/components/ui/Card";
import { Input } from "@/components/ui/Input";

export function AuditView() {
  const [action, setAction] = useState("");
  const [entity, setEntity] = useState("");
  const meQuery = useQuery({ queryKey: ["me"], queryFn: () => apiFetch<Me>("/auth/me") });
  const query = new URLSearchParams();
  if (action) query.set("action", action);
  if (entity) query.set("entity", entity);
  const qs = query.toString();
  const eventsQuery = useQuery({
    queryKey: ["audit-events", action, entity],
    queryFn: () =>
      apiFetch<ListEnvelope<AuditEvent>>(`/audit/events${qs ? `?${qs}` : ""}`),
  });
  const securityQuery = useQuery({
    queryKey: ["audit-security"],
    queryFn: () => apiFetch<ListEnvelope<SecurityEvent>>("/audit/security-events"),
  });

  const perms = meQuery.data?.permissions ?? [];

  if (eventsQuery.isLoading) return <StateMessage text={t("common.loading")} />;
  if (eventsQuery.isError) return <ErrorMessage text={t("common.error")} />;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold">{t("audit.title")}</h1>
          <p className="text-sm text-slate-600">{t("audit.maskedNote")}</p>
        </div>
        {can(perms, "audit.export") ? (
          <a
            className="rounded-md border border-slate-300 px-3 py-2 text-sm"
            href="/api/v1/audit/events?format=csv"
          >
            {t("audit.export")}
          </a>
        ) : null}
      </div>

      <Card title={t("audit.events")}>
        <div className="mb-3 grid gap-2 md:grid-cols-3">
          <Input
            label={t("audit.action")}
            value={action}
            onChange={(e) => setAction(e.target.value)}
            placeholder="update"
          />
          <Input
            label={t("audit.entity")}
            value={entity}
            onChange={(e) => setEntity(e.target.value)}
            placeholder="company"
          />
        </div>
        <table className="w-full text-left text-sm">
          <thead>
            <tr className="border-b text-slate-600">
              <th className="py-2">{t("audit.time")}</th>
              <th>{t("audit.actor")}</th>
              <th>{t("audit.action")}</th>
              <th>{t("audit.entity")}</th>
              <th>{t("audit.reason")}</th>
              <th>{t("audit.detail")}</th>
            </tr>
          </thead>
          <tbody>
            {eventsQuery.data?.data.map((event) => (
              <tr key={event.id} className="border-b align-top">
                <td className="py-2 text-xs">{event.occurred_at}</td>
                <td className="py-2">{event.actor}</td>
                <td className="py-2">{event.action}</td>
                <td className="py-2">{event.entity}</td>
                <td className="py-2 text-xs">{event.reason ?? "-"}</td>
                <td className="py-2 font-mono text-[11px]">
                  {JSON.stringify({ before: event.before, after: event.after })}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {eventsQuery.data?.data.length === 0 ? <StateMessage text={t("common.empty")} /> : null}
      </Card>

      <Card title={t("audit.security")}>
        {securityQuery.data?.data.length === 0 ? (
          <StateMessage text={t("common.empty")} />
        ) : (
          <ul className="space-y-2 text-sm">
            {securityQuery.data?.data.map((event) => (
              <li key={event.id} className="rounded border border-slate-200 p-2">
                <span className="font-medium">{event.event_type}</span> ·{" "}
                {event.actor_email ?? "-"} · <span className="text-xs">{event.occurred_at}</span>
              </li>
            ))}
          </ul>
        )}
      </Card>
    </div>
  );
}
