import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { BackupView } from "@/features/backup/BackupView";

const now = "2026-12-29T00:00:00Z";

function jsonResponse(payload: unknown) {
  return new Response(JSON.stringify(payload), {
    status: 200,
    headers: { "Content-Type": "application/json" },
  });
}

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

const failedRun = {
  id: "r1",
  kind: "BACKUP",
  status: "FAILED",
  started_at: now,
  finished_at: now,
  duration_ms: 25,
  size_bytes: 1024,
  checksum_sha256: "c".repeat(64),
  encryption_status: "NONE",
  encryption_algorithm: null,
  storage_location: "backup-demo.tar.gz",
  verification_status: "FAILED",
  verification_detail: "Verifikasi tidak dijalankan karena backup belum terenkripsi.",
  error_summary:
    "Enkripsi backup belum dikonfigurasi (TODO-DECISION(OQ1)); backup tidak dianggap berhasil.",
  result_summary: null,
  created_at: now,
  updated_at: now,
};

const statusPayload = {
  last_backup: failedRun,
  last_restore_drill: null,
  backup_component_status: "DEGRADED",
};

function stubFetch(
  permissions: string[],
  overrides?: (url: string) => Response | null,
) {
  vi.stubGlobal(
    "fetch",
    vi.fn((input: RequestInfo | URL) => {
      const url = String(input);
      const over = overrides?.(url);
      if (over) return Promise.resolve(over);
      if (url.includes("/auth/me")) return Promise.resolve(jsonResponse(me(permissions)));
      if (url.includes("/backup/status")) return Promise.resolve(jsonResponse(statusPayload));
      if (url.includes("/backup/runs")) {
        return Promise.resolve(
          jsonResponse({
            data: [failedRun],
            meta: { page: 1, page_size: 100, total: 1, filters_applied: {} },
          }),
        );
      }
      return Promise.resolve(jsonResponse({}));
    }),
  );
}

function renderView() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={client}>
      <BackupView />
    </QueryClientProvider>,
  );
}

afterEach(() => vi.unstubAllGlobals());

describe("BackupView (SCR-BACKUP-01)", () => {
  it("shows status, runs and action buttons with backup permissions", async () => {
    stubFetch(["backup.view", "backup.run"]);
    renderView();
    expect(await screen.findByRole("heading", { name: "Backup & Restore" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Jalankan Backup" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Jalankan Restore Drill" })).toBeInTheDocument();
    expect(screen.getAllByText(/TODO-DECISION\(OQ1\)/).length).toBeGreaterThan(0);
    expect(screen.getByText("BACKUP")).toBeInTheDocument();
  });

  it("hides action buttons for view-only users", async () => {
    stubFetch(["backup.view"]);
    renderView();
    expect(await screen.findByText("BACKUP")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Jalankan Backup" })).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Jalankan Restore Drill" }),
    ).not.toBeInTheDocument();
  });

  it("shows permission state without backup.view and does not call backup API", async () => {
    const fetchMock = vi.fn((input: RequestInfo | URL) => {
      const url = String(input);
      if (url.includes("/auth/me")) return Promise.resolve(jsonResponse(me(["document.view"])));
      return Promise.resolve(jsonResponse({}));
    });
    vi.stubGlobal("fetch", fetchMock);
    renderView();
    expect(
      await screen.findByText("Anda tidak memiliki izin melihat halaman ini."),
    ).toBeInTheDocument();
    expect(
      fetchMock.mock.calls.some((call) => String(call[0]).includes("/backup/")),
    ).toBe(false);
  });

  it("shows empty state when there are no runs", async () => {
    stubFetch(["backup.view"], (url) =>
      url.includes("/backup/runs")
        ? jsonResponse({
            data: [],
            meta: { page: 1, page_size: 100, total: 0, filters_applied: {} },
          })
        : null,
    );
    renderView();
    expect(await screen.findByText("Belum ada riwayat backup.")).toBeInTheDocument();
  });

  it("shows loading state while fetching", () => {
    vi.stubGlobal("fetch", vi.fn(() => new Promise(() => {})));
    renderView();
    expect(screen.getByText("Memuat...")).toBeInTheDocument();
  });

  it("shows error state when status request fails", async () => {
    stubFetch(["backup.view"], (url) =>
      url.includes("/backup/status")
        ? new Response(
            JSON.stringify({
              error: { code: "INTERNAL_ERROR", message: "x", details: [], correlation_id: "c" },
            }),
            { status: 500, headers: { "Content-Type": "application/json" } },
          )
        : null,
    );
    renderView();
    expect(await screen.findByRole("alert")).toHaveTextContent("Terjadi kesalahan.");
  });
});
