"use client";

// SCR-WS-01/02: FR-001 AC-1/2/5; INV-25; OD-04 single company; OD-20 deactivate-only.
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { apiFetch } from "@/lib/api-client";
import { t } from "@/lib/i18n";
import { can } from "@/lib/permissions";
import type { Branch, Company, Me, Workspace } from "@/lib/types";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, ErrorMessage, StateMessage } from "@/components/ui/Card";
import { Input } from "@/components/ui/Input";

export function WorkspaceView() {
  const qc = useQueryClient();
  const router = useRouter();
  const meQuery = useQuery({ queryKey: ["me"], queryFn: () => apiFetch<Me>("/auth/me") });
  const workspaceQuery = useQuery({
    queryKey: ["workspace"],
    queryFn: () => apiFetch<Workspace>("/workspace"),
  });
  const companiesQuery = useQuery({
    queryKey: ["companies"],
    queryFn: () => apiFetch<Company[]>("/companies"),
  });
  const branchesQuery = useQuery({
    queryKey: ["branches"],
    queryFn: () => apiFetch<Branch[]>("/branches"),
  });
  const [editId, setEditId] = useState<string | null>(null);
  const [displayName, setDisplayName] = useState("");
  const [legalName, setLegalName] = useState("");
  const [branchName, setBranchName] = useState("");

  const perms = meQuery.data?.permissions ?? [];
  const canUpdate = can(perms, "company.update");
  const canCreateBranch = can(perms, "branch.create");

  const updateCompany = useMutation({
    mutationFn: (id: string) =>
      apiFetch<Company>(`/companies/${id}`, {
        method: "PATCH",
        body: { display_name: displayName, legal_name: legalName },
      }),
    onSuccess: () => {
      setEditId(null);
      void qc.invalidateQueries({ queryKey: ["companies"] });
    },
  });
  const createBranch = useMutation({
    mutationFn: (payload: { company_id: string; name: string }) =>
      apiFetch<Branch>("/branches", { method: "POST", body: payload }),
    onSuccess: () => {
      setBranchName("");
      void qc.invalidateQueries({ queryKey: ["branches"] });
    },
  });
  const deactivateCompany = useMutation({
    mutationFn: (id: string) =>
      apiFetch<Company>(`/companies/${id}/deactivate`, {
        method: "POST",
        body: { reason: "dinonaktifkan dari UI" },
      }),
    onSuccess: () => void qc.invalidateQueries({ queryKey: ["companies"] }),
  });
  const deactivateWorkspace = useMutation({
    mutationFn: () =>
      apiFetch<Workspace>("/workspace/deactivate", {
        method: "POST",
        body: { reason: "dinonaktifkan dari UI" },
      }),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ["workspace"] });
      router.push("/login");
    },
  });

  if (workspaceQuery.isLoading || companiesQuery.isLoading) {
    return <StateMessage text={t("common.loading")} />;
  }
  if (workspaceQuery.isError || companiesQuery.isError) {
    return <ErrorMessage text={t("common.error")} />;
  }

  function startEdit(company: Company) {
    setEditId(company.id);
    setDisplayName(company.display_name);
    setLegalName(company.legal_name);
  }

  function handleBranch(event: FormEvent) {
    event.preventDefault();
    const company = companiesQuery.data?.[0];
    if (!company || !branchName.trim()) return;
    createBranch.mutate({ company_id: company.id, name: branchName });
  }

  return (
    <div className="space-y-6">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold">{t("workspace.title")}</h1>
          <p className="text-sm text-slate-600">{t("nav.singleCompanyNote")}</p>
        </div>
        {can(perms, "workspace.admin") && workspaceQuery.data?.status === "ACTIVE" ? (
          <Button
            variant="danger"
            onClick={() => {
              if (window.confirm(t("common.confirmDeactivate"))) {
                deactivateWorkspace.mutate();
              }
            }}
          >
            {t("workspace.deactivateWorkspace")}
          </Button>
        ) : null}
      </div>

      <Card title={t("workspace.companyList")}>
        {companiesQuery.data?.length === 0 ? <StateMessage text={t("common.empty")} /> : null}
        <div className="space-y-4">
          {companiesQuery.data?.map((company) => (
            <div key={company.id} className="rounded-md border border-slate-200 p-3">
              <div className="flex items-center justify-between gap-2">
                <div>
                  <div className="font-medium">{company.display_name}</div>
                  <div className="text-sm text-slate-600">
                    {company.legal_name} · {company.base_currency} · {company.timezone}
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <Badge>{company.status}</Badge>
                  {canUpdate ? (
                    <Button variant="secondary" onClick={() => startEdit(company)}>
                      {t("common.edit")}
                    </Button>
                  ) : null}
                  {can(perms, "company.admin") ? (
                    <Button
                      variant="danger"
                      onClick={() => {
                        if (window.confirm(t("common.confirmDeactivate"))) {
                          deactivateCompany.mutate(company.id);
                        }
                      }}
                    >
                      {t("common.deactivate")}
                    </Button>
                  ) : null}
                </div>
              </div>
              {editId === company.id ? (
                <form
                  className="mt-3 grid gap-2 md:grid-cols-2"
                  onSubmit={(e) => {
                    e.preventDefault();
                    updateCompany.mutate(company.id);
                  }}
                >
                  <Input
                    label={t("workspace.displayName")}
                    value={displayName}
                    onChange={(e) => setDisplayName(e.target.value)}
                  />
                  <Input
                    label={t("workspace.legalName")}
                    value={legalName}
                    onChange={(e) => setLegalName(e.target.value)}
                  />
                  <div className="flex gap-2 md:col-span-2">
                    <Button type="submit" disabled={updateCompany.isPending}>
                      {t("common.save")}
                    </Button>
                    <Button type="button" variant="secondary" onClick={() => setEditId(null)}>
                      {t("common.cancel")}
                    </Button>
                  </div>
                  {updateCompany.isError ? <ErrorMessage text={t("common.error")} /> : null}
                </form>
              ) : null}
            </div>
          ))}
        </div>
      </Card>

      <Card title={t("workspace.branches")}>
        {branchesQuery.data?.length === 0 ? <StateMessage text={t("common.empty")} /> : null}
        <ul className="mb-3 space-y-1 text-sm">
          {branchesQuery.data?.map((branch) => (
            <li key={branch.id} className="flex items-center gap-2">
              <span>{branch.name}</span>
              <Badge>{branch.status}</Badge>
            </li>
          ))}
        </ul>
        {canCreateBranch ? (
          <form onSubmit={handleBranch} className="flex flex-wrap items-end gap-2">
            <div className="min-w-60 flex-1">
              <Input
                label={t("workspace.branchName")}
                value={branchName}
                onChange={(e) => setBranchName(e.target.value)}
              />
            </div>
            <Button type="submit" disabled={createBranch.isPending}>
              {t("common.create")}
            </Button>
          </form>
        ) : (
          <p className="text-sm text-slate-500">{t("common.actionDenied")}</p>
        )}
      </Card>
    </div>
  );
}
