"use client";

// SCR-ITEM/CUST/SUPP/WHS/MSET master data UI: FR-004 AC-1/2/4/5; INV-06/07;
// OD-02 costing & OD-03 tax are intentionally absent.
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState, type ChangeEvent, type FormEvent } from "react";
import { apiFetch } from "@/lib/api-client";
import { t } from "@/lib/i18n";
import { can } from "@/lib/permissions";
import type { ListEnvelope, MasterEntity, Me } from "@/lib/types";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, ErrorMessage, StateMessage } from "@/components/ui/Card";
import { Input } from "@/components/ui/Input";

const RESOURCES = [
  "items",
  "customers",
  "suppliers",
  "warehouses",
  "uoms",
  "tax-codes",
  "currencies",
] as const;
type Resource = (typeof RESOURCES)[number];

type ImportPreview = {
  preview_id: string;
  resource: string;
  total_rows: number;
  valid_rows: number;
  error_rows: number;
  errors: { row: number; field?: string | null; issue: string; value?: unknown }[];
  duplicate_candidates: { row: number; field?: string | null; issue: string; value?: unknown }[];
};

type ImportCommit = { created: number; status: string; replayed: boolean };

export function MasterDataView() {
  const qc = useQueryClient();
  const [resource, setResource] = useState<Resource>("items");
  const [code, setCode] = useState("");
  const [name, setName] = useState("");
  const [baseUomId, setBaseUomId] = useState("");
  const [importFile, setImportFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<ImportPreview | null>(null);
  const [commitResult, setCommitResult] = useState<ImportCommit | null>(null);
  const [idempotencyKey, setIdempotencyKey] = useState<string | null>(null);

  const meQuery = useQuery({ queryKey: ["me"], queryFn: () => apiFetch<Me>("/auth/me") });
  const listQuery = useQuery({
    queryKey: ["master", resource],
    queryFn: () =>
      apiFetch<ListEnvelope<MasterEntity>>(`/master/${resource}?page=1&page_size=100`),
  });
  const uomsQuery = useQuery({
    queryKey: ["master", "uoms"],
    queryFn: () =>
      apiFetch<ListEnvelope<MasterEntity>>("/master/uoms?page=1&page_size=100"),
    enabled: resource === "items",
  });

  const perms = meQuery.data?.permissions ?? [];
  const canCreate = can(perms, "master_data.create");
  const canDeactivate = can(perms, "master_data.admin");

  const create = useMutation({
    mutationFn: (payload: Record<string, unknown>) =>
      apiFetch<MasterEntity>(`/master/${resource}`, { method: "POST", body: payload }),
    onSuccess: () => {
      setCode("");
      setName("");
      setBaseUomId("");
      void qc.invalidateQueries({ queryKey: ["master", resource] });
    },
  });

  const deactivate = useMutation({
    mutationFn: (id: string) =>
      apiFetch<MasterEntity>(`/master/${resource}/${id}/deactivate`, {
        method: "POST",
        body: { reason: "dinonaktifkan dari UI" },
      }),
    onSuccess: () => void qc.invalidateQueries({ queryKey: ["master", resource] }),
  });

  const previewMutation = useMutation({
    mutationFn: (file: File) => {
      const formData = new FormData();
      formData.append("file", file);
      return apiFetch<ImportPreview>(`/master/${resource}/import/preview`, { formData });
    },
    onSuccess: (data) => {
      setPreview(data);
      setCommitResult(null);
      setIdempotencyKey(`ui-${crypto.randomUUID()}`);
    },
  });

  const commitMutation = useMutation({
    mutationFn: (payload: { previewId: string; key: string }) =>
      apiFetch<ImportCommit>(`/master/${resource}/import/commit`, {
        method: "POST",
        body: { preview_id: payload.previewId },
        headers: { "Idempotency-Key": payload.key },
      }),
    onSuccess: (data) => {
      setCommitResult(data);
      void qc.invalidateQueries({ queryKey: ["master", resource] });
    },
  });

  function handleCreate(event: FormEvent) {
    event.preventDefault();
    const payload: Record<string, unknown> = { code, name };
    if (resource === "items") payload.base_uom_id = baseUomId;
    create.mutate(payload);
  }

  function handleFile(event: ChangeEvent<HTMLInputElement>) {
    setImportFile(event.target.files?.[0] ?? null);
    setPreview(null);
    setCommitResult(null);
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">{t("master.title")}</h1>
        <p className="text-xs text-slate-500">
          {t("master.costingNote")} {t("master.taxNote")}
        </p>
      </div>

      <div className="flex flex-wrap gap-1">
        {RESOURCES.map((res) => (
          <Button
            key={res}
            variant={resource === res ? "primary" : "secondary"}
            onClick={() => {
              setResource(res);
              setPreview(null);
              setCommitResult(null);
            }}
          >
            {t(`master.tabs.${res}`)}
          </Button>
        ))}
      </div>

      <Card title={t("master.add")}>
        {canCreate ? (
          <form onSubmit={handleCreate} className="grid gap-2 md:grid-cols-4">
            <Input
              label={t("master.code")}
              value={code}
              onChange={(e) => setCode(e.target.value)}
              required
            />
            <Input
              label={t("master.name")}
              value={name}
              onChange={(e) => setName(e.target.value)}
              required
            />
            {resource === "items" ? (
              <label className="block text-sm">
                <span className="mb-1 block font-medium text-slate-700">
                  {t("master.baseUom")}
                </span>
                <select
                  className="w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
                  value={baseUomId}
                  onChange={(e) => setBaseUomId(e.target.value)}
                  required
                >
                  <option value="">{t("master.selectUom")}</option>
                  {uomsQuery.data?.data
                    .filter((u) => u.status === "ACTIVE")
                    .map((u) => (
                      <option key={u.id} value={u.id}>
                        {u.code} - {u.name}
                      </option>
                    ))}
                </select>
              </label>
            ) : null}
            <div className="flex items-end">
              <Button type="submit" disabled={create.isPending}>
                {t("common.create")}
              </Button>
            </div>
            {create.isError ? <ErrorMessage text={t("common.error")} /> : null}
          </form>
        ) : (
          <p className="text-sm text-slate-500">{t("common.actionDenied")}</p>
        )}
      </Card>

      <Card title={t(`master.tabs.${resource}`)}>
        {listQuery.isLoading ? <StateMessage text={t("common.loading")} /> : null}
        {listQuery.isError ? <ErrorMessage text={t("common.error")} /> : null}
        {listQuery.data?.data.length === 0 ? <StateMessage text={t("common.empty")} /> : null}
        <table className="w-full text-left text-sm">
          <thead>
            <tr className="border-b text-slate-600">
              <th className="py-2">{t("master.code")}</th>
              <th>{t("master.name")}</th>
              <th>{t("common.status")}</th>
              <th>{t("common.actions")}</th>
            </tr>
          </thead>
          <tbody>
            {listQuery.data?.data.map((entity) => (
              <tr key={entity.id} className="border-b">
                <td className="py-2 font-mono text-xs">{entity.code}</td>
                <td>{entity.name}</td>
                <td>
                  <Badge>{entity.status}</Badge>
                </td>
                <td>
                  {canDeactivate ? (
                    <Button
                      variant="danger"
                      onClick={() => {
                        if (window.confirm(t("common.confirmDeactivate"))) {
                          deactivate.mutate(entity.id);
                        }
                      }}
                    >
                      {t("common.deactivate")}
                    </Button>
                  ) : (
                    "-"
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>

      <Card title={t("master.import")}>
        {canCreate ? (
          <>
            <div className="flex flex-wrap items-center gap-2">
              <input
                type="file"
                accept=".csv"
                onChange={handleFile}
                aria-label={t("master.fileLabel")}
              />
              <Button
                disabled={!importFile || previewMutation.isPending}
                onClick={() => importFile && previewMutation.mutate(importFile)}
              >
                {t("master.importPreview")}
              </Button>
            </div>
            {previewMutation.isError ? <ErrorMessage text={t("common.error")} /> : null}
            {preview ? (
              <div className="mt-3 space-y-2 text-sm">
                <p>
                  {t("master.previewTotal")}: {preview.total_rows} ·{" "}
                  {t("master.previewValid")}: {preview.valid_rows} ·{" "}
                  {t("master.previewError")}: {preview.error_rows}
                </p>
                {preview.errors.length > 0 ? (
                  <div>
                    <div className="font-medium">{t("master.importErrors")}</div>
                    <ul className="list-disc pl-5">
                      {preview.errors.map((err, idx) => (
                        <li key={idx}>
                          {t("master.rowLabel")} {err.row}: {err.field ?? "-"} - {err.issue}
                        </li>
                      ))}
                    </ul>
                  </div>
                ) : null}
                {preview.duplicate_candidates.length > 0 ? (
                  <div>
                    <div className="font-medium">{t("master.importDuplicates")}</div>
                    <ul className="list-disc pl-5">
                      {preview.duplicate_candidates.map((dup, idx) => (
                        <li key={idx}>
                          {t("master.rowLabel")} {dup.row}: {dup.value as string} - {dup.issue}
                        </li>
                      ))}
                    </ul>
                  </div>
                ) : null}
                <Button
                  disabled={
                    preview.error_rows > 0 || commitMutation.isPending || !idempotencyKey
                  }
                  onClick={() =>
                    idempotencyKey &&
                    commitMutation.mutate({ previewId: preview.preview_id, key: idempotencyKey })
                  }
                >
                  {t("master.importCommit")}
                </Button>
                {commitMutation.isError ? <ErrorMessage text={t("common.error")} /> : null}
                {commitResult ? (
                  <p className="text-green-700">
                    {commitResult.status}: {commitResult.created} {t("master.rowCreated")}
                  </p>
                ) : null}
              </div>
            ) : null}
          </>
        ) : (
          <p className="text-sm text-slate-500">{t("common.actionDenied")}</p>
        )}
      </Card>
    </div>
  );
}
