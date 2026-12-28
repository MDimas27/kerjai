import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { SystemHealthView } from "@/features/system-health/SystemHealthView";

function jsonResponse(payload: unknown) {
  return new Response(JSON.stringify(payload), {
    status: 200,
    headers: { "Content-Type": "application/json" },
  });
}

const now = "2026-12-29T00:00:00Z";

function me(permissions: string[]) {
  return {
    user: {
      id: "u1", email: "a@example.com", display_name: "A", status: "ACTIVE",
      created_at: now, updated_at: now,
    },
    workspace_id: "w1", workspace_name: "WS", company_id: "c1",
    company_display_name: "Demo", permissions, csrf_token: "csrf",
  };
}

const report = {
  overall_status: "OK",
  generated_at: now,
  components: [
    { name: "database", status: "OK", detail: "Koneksi database tersedia." },
    { name: "storage", status: "OK", detail: "Direktori storage tersedia." },
    { name: "queue", status: "NOT_CONFIGURED", detail: "TODO-DECISION(OD-23)" },
    { name: "ai_runtime", status: "NOT_CONFIGURED", detail: "TODO-DECISION(OD-07)" },
    { name: "cloud_connection", status: "NOT_CONFIGURED", detail: "TODO-DECISION(OD-18)" },
    { name: "backup", status: "NOT_CONFIGURED", detail: "TODO-DECISION(OD-08)" },
    { name: "license", status: "NOT_CONFIGURED", detail: "TODO-DECISION(OD-09)" },
    { name: "version", status: "OK", detail: "app 0.1.0" },
  ],
  versions: { app: "0.1.0", python: "3.14.11", alembic_head: "0008_documents" },
};

function stubFetch(
  permissions: string[],
  override?: (url: string) => Response | null,
) {
  vi.stubGlobal(
    "fetch",
    vi.fn((input: RequestInfo | URL) => {
      const url = String(input);
      const overridden = override?.(url);
      if (overridden) return Promise.resolve(overridden);
      if (url.includes("/auth/me")) return Promise.resolve(jsonResponse(me(permissions)));
      if (url.includes("/system/health")) return Promise.resolve(jsonResponse(report));
      return Promise.resolve(jsonResponse({}));
    }),
  );
}

function renderView() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={client}>
      <SystemHealthView />
    </QueryClientProvider>,
  );
}

afterEach(() => vi.unstubAllGlobals());

describe("SystemHealthView (SCR-HEALTH-01)", () => {
  it("shows all components and diagnostics link with system permissions", async () => {
    stubFetch(["system.view", "system.export"]);
    renderView();
    expect(await screen.findByRole("heading", { name: "Kesehatan Sistem" })).toBeInTheDocument();
    expect(screen.getByText("database")).toBeInTheDocument();
    expect(screen.getByText("backup")).toBeInTheDocument();
    expect(screen.getAllByText("NOT_CONFIGURED").length).toBeGreaterThanOrEqual(5);
    expect(screen.getByText(/3\.14\.11/)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Unduh Diagnostik" })).toBeInTheDocument();
  });

  it("hides diagnostics link without system.export", async () => {
    stubFetch(["system.view"]);
    renderView();
    expect(await screen.findByText("database")).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Unduh Diagnostik" })).not.toBeInTheDocument();
  });

  it("shows permission state without system.view and does not call health API", async () => {
    const fetchMock = vi.fn((input: RequestInfo | URL) => {
      const url = String(input);
      if (url.includes("/auth/me")) return Promise.resolve(jsonResponse(me(["master_data.view"])));
      return Promise.resolve(jsonResponse({}));
    });
    vi.stubGlobal("fetch", fetchMock);
    renderView();
    expect(
      await screen.findByText("Anda tidak memiliki izin melihat halaman ini."),
    ).toBeInTheDocument();
    expect(
      fetchMock.mock.calls.some((call) => String(call[0]).includes("/system/health")),
    ).toBe(false);
  });

  it("shows loading state while fetching (F#2)", () => {
    vi.stubGlobal("fetch", vi.fn(() => new Promise(() => {})));
    renderView();
    expect(screen.getByText("Memuat...")).toBeInTheDocument();
  });

  it("shows empty state when components list is empty (F#2)", async () => {
    stubFetch(["system.view"], (url) =>
      url.includes("/system/health")
        ? jsonResponse({
            ...report,
            overall_status: "NOT_CONFIGURED",
            components: [],
          })
        : null,
    );
    renderView();
    expect(await screen.findByText("Belum ada data.")).toBeInTheDocument();
  });

  it("shows error state when health request fails", async () => {
    stubFetch(["system.view"], (url) =>
      url.includes("/system/health")
        ? new Response(
            JSON.stringify({
              error: {
                code: "INTERNAL_ERROR",
                message: "x",
                details: [],
                correlation_id: "c",
              },
            }),
            { status: 500, headers: { "Content-Type": "application/json" } },
          )
        : null,
    );
    renderView();
    expect(await screen.findByRole("alert")).toHaveTextContent("Terjadi kesalahan.");
  });
});
