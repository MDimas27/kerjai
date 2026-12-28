import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { MasterDataView } from "@/features/master-data/MasterDataView";
import { RolesView } from "@/features/identity/RolesView";
import { UsersView } from "@/features/identity/UsersView";
import { LandingView } from "@/features/workspace/LandingView";
import { WorkspaceView } from "@/features/workspace/WorkspaceView";

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn() }),
  usePathname: () => "/settings/workspace",
}));

function jsonResponse(payload: unknown) {
  return new Response(JSON.stringify(payload), {
    status: 200,
    headers: { "Content-Type": "application/json" },
  });
}

const me = {
  user: {
    id: "u1",
    email: "admin@example.com",
    display_name: "Admin",
    status: "ACTIVE",
    created_at: "2026-12-28T00:00:00Z",
    updated_at: "2026-12-28T00:00:00Z",
  },
  workspace_id: "w1",
  workspace_name: "WS Demo",
  company_id: "c1",
  company_display_name: "Demo",
  permissions: [
    "workspace.admin",
    "company.view",
    "company.update",
    "company.admin",
    "branch.view",
    "branch.create",
    "user.view",
    "user.create",
    "user.update",
    "role.view",
    "role.admin",
    "master_data.view",
    "master_data.create",
    "master_data.admin",
    "audit.view",
    "audit.export",
  ],
  csrf_token: "csrf",
};

const now = "2026-12-28T00:00:00Z";

function stubFetch(overrides?: (url: string) => Response | null) {
  vi.stubGlobal(
    "fetch",
    vi.fn((input: RequestInfo | URL) => {
      const url = String(input);
      const overridden = overrides?.(url);
      if (overridden) return Promise.resolve(overridden);
      if (url.includes("/auth/me")) return Promise.resolve(jsonResponse(me));
      if (url.includes("/workspace")) {
        return Promise.resolve(
          jsonResponse({ id: "w1", name: "WS Demo", status: "ACTIVE", created_at: now, updated_at: now }),
        );
      }
      if (url.includes("/companies")) {
        return Promise.resolve(
          jsonResponse([
            {
              id: "c1",
              workspace_id: "w1",
              legal_name: "PT Demo",
              display_name: "Demo Company",
              base_currency: "IDR",
              timezone: "Asia/Jakarta",
              address: null,
              status: "ACTIVE",
              created_at: now,
              updated_at: now,
            },
          ]),
        );
      }
      if (url.includes("/branches")) return Promise.resolve(jsonResponse([]));
      if (url.includes("/identity/users")) {
        return Promise.resolve(
          jsonResponse([
            {
              id: "u2",
              email: "staff@example.com",
              display_name: "Staff",
              status: "INVITED",
              created_at: now,
              updated_at: now,
            },
          ]),
        );
      }
      if (url.includes("/identity/roles")) {
        return Promise.resolve(
          jsonResponse([
            { code: "owner", name: "Owner", permissions: ["company.view"], require_mfa: true },
            { code: "auditor", name: "Auditor", permissions: ["audit.view"], require_mfa: false },
          ]),
        );
      }
      if (url.includes("/master/")) {
        return Promise.resolve(
          jsonResponse({
            data: [],
            meta: { page: 1, page_size: 25, total: 0, filters_applied: {} },
          }),
        );
      }
      return Promise.resolve(jsonResponse({}));
    }),
  );
}

function renderView(node: React.ReactNode) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={client}>{node}</QueryClientProvider>);
}

afterEach(() => vi.unstubAllGlobals());

describe("R0 view components", () => {
  it("WorkspaceView (SCR-WS-01/02) renders company and branch form", async () => {
    stubFetch();
    renderView(<WorkspaceView />);
    expect(await screen.findByText("Demo Company")).toBeInTheDocument();
    expect(screen.getByLabelText("Nama cabang")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Edit" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Nonaktifkan workspace" })).toBeInTheDocument();
  });

  it("UsersView (SCR-USR-01) lists users and invite form", async () => {
    stubFetch();
    renderView(<UsersView />);
    expect(await screen.findByText("staff@example.com")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Undang pengguna" })).toBeInTheDocument();
    await waitFor(() => expect(screen.getByText("INVITED")).toBeInTheDocument());
  });

  it("RolesView (SCR-ROLE-01) renders roles and taxonomy note", async () => {
    stubFetch();
    renderView(<RolesView />);
    expect(await screen.findByText("Owner")).toBeInTheDocument();
    expect(screen.getByText(/menunggu keputusan PO/)).toBeInTheDocument();
  });

  it("MasterDataView renders tabs and OD notes", async () => {
    stubFetch();
    renderView(<MasterDataView />);
    expect(await screen.findByRole("heading", { name: "Master Data" })).toBeInTheDocument();
    expect(screen.getByText(/menunggu OD-02/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Customer" })).toBeInTheDocument();
  });

  it("shows error state when API denies a view (F-05)", async () => {
    stubFetch((url) =>
      url.includes("/companies")
        ? new Response(
            JSON.stringify({
              error: {
                code: "PERMISSION_DENIED",
                message: "Anda tidak memiliki izin untuk aksi ini.",
                details: [],
                correlation_id: "c",
              },
            }),
            { status: 403, headers: { "Content-Type": "application/json" } },
          )
        : null,
    );
    renderView(<WorkspaceView />);
    expect(await screen.findByRole("alert")).toHaveTextContent("Terjadi kesalahan.");
  });

  it("shows empty state for empty users list (F-05)", async () => {
    stubFetch((url) => (url.includes("/identity/users") ? jsonResponse([]) : null));
    renderView(<UsersView />);
    expect(await screen.findByText("Belum ada data.")).toBeInTheDocument();
  });

  it("LandingView is permission-aware for non-admin roles (F-02)", async () => {
    stubFetch((url) =>
      url.includes("/auth/me")
        ? jsonResponse({ ...me, permissions: ["audit.view", "audit.export", "master_data.view"] })
        : null,
    );
    renderView(<LandingView />);
    expect(await screen.findByRole("heading", { name: "Beranda" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Audit & Keamanan" })).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Workspace & Company" })).not.toBeInTheDocument();
  });
});
