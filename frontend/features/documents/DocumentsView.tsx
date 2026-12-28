"use client";

// SCR-DOCLIB-01 Document Library: FR-090 AC-1..6; INV-29; OD-20/OD-21 seams.
// TODO-DECISION(OD-20): deactivate only, no purge UI.
// TODO-DECISION(OD-21): classification is optional metadata only.
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { apiFetch } from "@/lib/api-client";
import { t } from "@/lib/i18n";
import { can } from "@/lib/permissions";
import type {
  DocumentItem,
  DocumentVersion,
  ListEnvelope,
  Me,
} from "@/lib/types";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, ErrorMessage, StateMessage } from "@/components/ui/Card";
import { Input } from "@/components/ui/Input";

export function DocumentsView() {
  const qc = useQueryClient();
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [classification, setClassification] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  const meQuery = useQuery({ queryKey: ["me"], queryFn: () => apiFetch<Me>("/auth/me") });
  const perms = meQuery.data?.permissions ?? [];
  const canView = can(perms, "document.view");
  const canCreate = can(perms, "document.create");
  const canExport = can(perms, "document.export");
  const canAdmin = can(perms, "document.admin");

  const docsQuery = useQuery({
    queryKey: ["documents"],
    queryFn: () =>
      apiFetch<ListEnvelope<DocumentItem>>("/documents?page=1&page_size=100"),
    enabled: meQuery.isSuccess && canView,
  });
  const detailQuery = useQuery({
    queryKey: ["document", selectedId],
    queryFn: () => apiFetch<DocumentItem>(`/documents/${selectedId}`),
    enabled: selectedId !== null && canView,
  });
  const versionsQuery = useQuery({
    queryKey: ["document-versions", selectedId],
    queryFn: () => apiFetch<DocumentVersion[]>(`/documents/${selectedId}/versions`),
    enabled: selectedId !== null && canView,
  });

  const upload = useMutation({
    mutationFn: (payload: {
      name: string;
      description: string;
      classification: string;
      file: File;
    }) => {
      const form = new FormData();
      form.append("file", payload.file);
      form.append("name", payload.name);
      if (payload.description) form.append("description", payload.description);
      if (payload.classification) form.append("classification", payload.classification);
      return apiFetch<DocumentItem>("/documents", {
        method: "POST",
        formData: form,
        headers: { "Idempotency-Key": crypto.randomUUID() },
      });
    },
    onSuccess: () => {
      setName("");
      setDescription("");
      setClassification("");
      setFile(null);
      setMessage(t("documents.uploaded"));
      void qc.invalidateQueries({ queryKey: ["documents"] });
    },
  });

  const deactivate = useMutation({
    mutationFn: (payload: { id: string; reason: string }) =>
      apiFetch<DocumentItem>(`/documents/${payload.id}/deactivate`, {
        method: "POST",
        body: { reason: payload.reason },
      }),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ["documents"] });
      if (selectedId) void qc.invalidateQueries({ queryKey: ["document", selectedId] });
    },
  });

  function handleUpload(event: FormEvent) {
    event.preventDefault();
    if (!file || !name.trim()) return;
    upload.mutate({ name, description, classification, file });
  }

  if (meQuery.isLoading) return <StateMessage text={t("common.loading")} />;
  if (meQuery.isError) return <ErrorMessage text={t("common.error")} />;
  if (!canView) return <StateMessage text={t("common.noPermission")} />;
  if (docsQuery.isLoading) return <StateMessage text={t("common.loading")} />;
  if (docsQuery.isError) return <ErrorMessage text={t("common.error")} />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">{t("documents.title")}</h1>
        <p className="text-xs text-slate-500">{t("documents.odNote")}</p>
      </div>

      {canCreate ? (
        <Card title={t("documents.upload")}>
          <form onSubmit={handleUpload} className="grid gap-2 md:grid-cols-2">
            <div className="space-y-2">
              <Input
                label={t("documents.name")}
                value={name}
                onChange={(e) => setName(e.target.value)}
                required
              />
              <Input
                label={t("documents.description")}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
              />
              <Input
                label={t("documents.classification")}
                value={classification}
                onChange={(e) => setClassification(e.target.value)}
              />
            </div>
            <div className="space-y-2">
              <label className="block text-sm">
                <span className="mb-1 block font-medium text-slate-700">
                  {t("documents.file")}
                </span>
                <input
                  type="file"
                  aria-label={t("documents.file")}
                  onChange={(e) => setFile(e.target.files?.[0] ?? null)}
                />
              </label>
              <Button type="submit" disabled={upload.isPending}>
                {upload.isPending ? t("documents.uploading") : t("documents.upload")}
              </Button>
              {upload.isError ? <ErrorMessage text={t("common.error")} /> : null}
              {message ? <p className="text-sm text-green-700">{message}</p> : null}
            </div>
          </form>
        </Card>
      ) : (
        <p className="text-sm text-slate-500">{t("common.actionDenied")}</p>
      )}

      <Card title={t("documents.listTitle")}>
        {docsQuery.data?.data.length === 0 ? (
          <StateMessage text={t("documents.empty")} />
        ) : (
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b text-slate-600">
                <th className="py-2">{t("documents.nameCol")}</th>
                <th>{t("documents.typeCol")}</th>
                <th>{t("documents.sizeCol")}</th>
                <th>{t("documents.versionCol")}</th>
                <th>{t("common.status")}</th>
                <th>{t("documents.scanCol")}</th>
                <th>{t("common.actions")}</th>
              </tr>
            </thead>
            <tbody>
              {docsQuery.data?.data.map((doc) => (
                <tr key={doc.id} className="border-b align-top">
                  <td className="py-2">{doc.name}</td>
                  <td>{doc.mime_type}</td>
                  <td>{doc.size_bytes}</td>
                  <td>{doc.version}</td>
                  <td>
                    <Badge>{doc.status}</Badge>
                  </td>
                  <td className="text-xs">{doc.malware_scan_status}</td>
                  <td className="space-x-1">
                    <Button variant="secondary" onClick={() => setSelectedId(doc.id)}>
                      {t("documents.detail")}
                    </Button>
                    {canExport && doc.status === "ACTIVE" ? (
                      <a
                        className="text-xs text-blue-700 underline"
                        href={`/api/v1/documents/${doc.id}/download`}
                      >
                        {t("documents.download")}
                      </a>
                    ) : null}
                    {canAdmin && doc.status === "ACTIVE" ? (
                      <Button
                        variant="danger"
                        onClick={() => {
                          const reason = window.prompt(t("documents.deactivateReasonPrompt"));
                          if (reason && reason.trim()) {
                            deactivate.mutate({ id: doc.id, reason: reason.trim() });
                          }
                        }}
                      >
                        {t("documents.deactivate")}
                      </Button>
                    ) : null}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>

      {selectedId && detailQuery.data ? (
        <Card title={t("documents.detail")}>
          <p className="text-sm">
            {detailQuery.data.name} · {detailQuery.data.mime_type} ·{" "}
            {detailQuery.data.checksum_sha256.slice(0, 12)}...
          </p>
          <h3 className="mt-3 text-sm font-medium">{t("documents.versions")}</h3>
          <ul className="mt-1 space-y-1 text-xs">
            {versionsQuery.data?.map((version) => (
              <li key={version.id}>
                v{version.version} · {version.size_bytes} bytes · {version.checksum_sha256.slice(0, 12)}...
              </li>
            ))}
          </ul>
        </Card>
      ) : null}
    </div>
  );
}
