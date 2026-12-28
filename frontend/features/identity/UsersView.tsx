"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { apiFetch } from "@/lib/api-client";
import { t } from "@/lib/i18n";
import { can } from "@/lib/permissions";
import type { Me, Role, RoleAssignment, User } from "@/lib/types";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, ErrorMessage, StateMessage } from "@/components/ui/Card";
import { Input } from "@/components/ui/Input";

type InviteResponse = {
  // null for neutral response when email already exists (M-6, INV-25)
  user: User | null;
  invite_token: string;
  invite_url: string;
  expires_at: string;
  roles: string[];
};

// SCR-USR-01: FR-002 AC-1..4; INV-26; Q6 (invite link without email).

export function UsersView() {
  const qc = useQueryClient();
  const meQuery = useQuery({ queryKey: ["me"], queryFn: () => apiFetch<Me>("/auth/me") });
  const usersQuery = useQuery({
    queryKey: ["users"],
    queryFn: () => apiFetch<User[]>("/identity/users"),
  });
  const rolesQuery = useQuery({
    queryKey: ["roles"],
    queryFn: () => apiFetch<Role[]>("/identity/roles"),
  });
  const [email, setEmail] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [inviteLink, setInviteLink] = useState<string | null>(null);
  const [selectedRoles, setSelectedRoles] = useState<Record<string, string>>({});
  const [note, setNote] = useState<string | null>(null);

  const perms = meQuery.data?.permissions ?? [];
  const canInvite = can(perms, "user.create");
  const canUpdate = can(perms, "user.update");
  const canAssignRole = can(perms, "role.admin");
  const roles = rolesQuery.data ?? [];

  const invite = useMutation({
    mutationFn: (payload: { email: string; display_name: string }) =>
      apiFetch<InviteResponse>("/identity/users", { method: "POST", body: payload }),
    onSuccess: (data) => {
      setInviteLink(data.invite_url);
      setEmail("");
      setDisplayName("");
      void qc.invalidateQueries({ queryKey: ["users"] });
    },
  });

  const statusChange = useMutation({
    mutationFn: (payload: { id: string; action: "activate" | "deactivate" | "lock" }) =>
      apiFetch<User>(`/identity/users/${payload.id}/${payload.action}`, {
        method: "POST",
        body: { reason: `aksi ${payload.action} dari UI` },
      }),
    onSuccess: () => void qc.invalidateQueries({ queryKey: ["users"] }),
  });

  const assignRole = useMutation({
    mutationFn: (payload: { id: string; roleCode: string }) =>
      apiFetch<RoleAssignment>(`/identity/users/${payload.id}/role-assignments`, {
        method: "POST",
        body: { role_code: payload.roleCode },
      }),
    onSuccess: () => setNote(t("users.roleAssigned")),
  });

  function handleInvite(event: FormEvent) {
    event.preventDefault();
    invite.mutate({ email, display_name: displayName });
  }

  if (usersQuery.isLoading) return <StateMessage text={t("common.loading")} />;
  if (usersQuery.isError) return <ErrorMessage text={t("common.error")} />;

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold">{t("users.title")}</h1>

      <Card title={t("users.invite")}>
        {canInvite ? (
          <form onSubmit={handleInvite} className="grid gap-2 md:grid-cols-3">
            <Input
              label={t("users.email")}
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />
            <Input
              label={t("users.displayName")}
              value={displayName}
              onChange={(e) => setDisplayName(e.target.value)}
              required
            />
            <div className="flex items-end">
              <Button type="submit" disabled={invite.isPending}>
                {t("users.invite")}
              </Button>
            </div>
            {invite.isError ? <ErrorMessage text={t("common.error")} /> : null}
          </form>
        ) : (
          <p className="text-sm text-slate-500">{t("common.actionDenied")}</p>
        )}
        <p className="mt-2 text-xs text-slate-500">{t("users.inviteNote")}</p>
        {inviteLink ? (
          <div className="mt-3 rounded-md bg-blue-50 p-3 text-sm">
            <div className="font-medium">{t("users.inviteLink")}</div>
            <code className="break-all">{inviteLink}</code>
          </div>
        ) : null}
      </Card>

      <Card title={t("users.title")}>
        {note ? <p className="mb-2 text-sm text-green-700">{note}</p> : null}
        {usersQuery.data?.length === 0 ? <StateMessage text={t("common.empty")} /> : null}
        <table className="w-full text-left text-sm">
          <thead>
            <tr className="border-b text-slate-600">
              <th className="py-2">{t("users.email")}</th>
              <th>{t("users.displayName")}</th>
              <th>{t("users.status")}</th>
              <th>{t("users.actions")}</th>
              <th>{t("users.roles")}</th>
            </tr>
          </thead>
          <tbody>
            {usersQuery.data?.map((user) => (
              <tr key={user.id} className="border-b align-top">
                <td className="py-2">{user.email}</td>
                <td>{user.display_name}</td>
                <td>
                  <Badge>{user.status}</Badge>
                </td>
                <td className="space-x-1">
                  {canUpdate ? (
                    <>
                      <Button
                        variant="secondary"
                        onClick={() => statusChange.mutate({ id: user.id, action: "activate" })}
                      >
                        {t("common.activate")}
                      </Button>
                      <Button
                        variant="secondary"
                        onClick={() => statusChange.mutate({ id: user.id, action: "deactivate" })}
                      >
                        {t("common.deactivate")}
                      </Button>
                      <Button
                        variant="danger"
                        onClick={() => {
                          if (window.confirm(t("users.confirmLock"))) {
                            statusChange.mutate({ id: user.id, action: "lock" });
                          }
                        }}
                      >
                        {t("common.lock")}
                      </Button>
                    </>
                  ) : (
                    <span className="text-xs text-slate-500">-</span>
                  )}
                </td>
                <td>
                  {canAssignRole ? (
                    <div className="flex items-center gap-1">
                      <select
                        aria-label={`Role untuk ${user.email}`}
                        className="rounded border border-slate-300 px-2 py-1 text-xs"
                        value={selectedRoles[user.id] ?? ""}
                        onChange={(e) =>
                          setSelectedRoles((prev) => ({ ...prev, [user.id]: e.target.value }))
                        }
                      >
                        <option value="">{t("users.selectRole")}</option>
                        {roles.map((role) => (
                          <option key={role.code} value={role.code}>
                            {role.name}
                          </option>
                        ))}
                      </select>
                      <Button
                        variant="secondary"
                        disabled={!selectedRoles[user.id]}
                        onClick={() =>
                          assignRole.mutate({ id: user.id, roleCode: selectedRoles[user.id] })
                        }
                      >
                        {t("users.assignRole")}
                      </Button>
                    </div>
                  ) : (
                    <span className="text-xs text-slate-500">-</span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>
    </div>
  );
}
