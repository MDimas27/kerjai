import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { AppShell } from "@/components/layout/AppShell";

vi.mock("next/navigation", () => ({
  usePathname: () => "/settings/audit",
  useRouter: () => ({ push: vi.fn() }),
}));

function mePayload(permissions: string[]) {
  return {
    user: {
      id: "u1",
      email: "a@example.com",
      display_name: "A",
      status: "ACTIVE",
      created_at: "2026-12-28T00:00:00Z",
      updated_at: "2026-12-28T00:00:00Z",
    },
    workspace_id: "w1",
    workspace_name: "WS Demo",
    company_id: "c1",
    company_display_name: "Demo",
    permissions,
    csrf_token: "csrf",
  };
}

function renderShell() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={client}>
      <AppShell>
        <div>Konten halaman</div>
      </AppShell>
    </QueryClientProvider>,
  );
}

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("AppShell (SCR-SHELL-01)", () => {
  it("renders only menus allowed by server-resolved permissions", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify(mePayload(["audit.view"])), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        }),
      ),
    );
    renderShell();
    await waitFor(() => expect(screen.getByText("WS Demo")).toBeInTheDocument());
    expect(screen.getByRole("link", { name: "Audit & Keamanan" })).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Pengguna" })).not.toBeInTheDocument();
    expect(screen.getByText(/Menu yang disembunyikan bukan kontrol keamanan/)).toBeInTheDocument();
    expect(screen.getByText("Konten halaman")).toBeInTheDocument();
  });

  it("shows unauthorized state when /auth/me fails", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(
          JSON.stringify({ error: { code: "UNAUTHENTICATED", message: "x", details: [], correlation_id: "c" } }),
          { status: 401, headers: { "Content-Type": "application/json" } },
        ),
      ),
    );
    renderShell();
    expect(await screen.findByRole("alert")).toHaveTextContent("Sesi tidak valid");
  });
});
