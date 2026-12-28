import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { DocumentsView } from "@/features/documents/DocumentsView";

function jsonResponse(payload: unknown) {
  return new Response(JSON.stringify(payload), {
    status: 200,
    headers: { "Content-Type": "application/json" },
  });
}

const now = "2026-12-29T00:00:00Z";
const doc = {
  id: "d1",
  workspace_id: "w1",
  company_id: "c1",
  branch_id: null,
  name: "Dokumen Uji",
  description: null,
  mime_type: "text/plain",
  size_bytes: 10,
  checksum_sha256: "a".repeat(64),
  version: 1,
  status: "ACTIVE",
  classification: null,
  malware_scan_status: "NOT_SCANNED",
  retention_policy: null,
  legal_hold: false,
  created_at: now,
  updated_at: now,
};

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

function stubFetch(permissions: string[]) {
  vi.stubGlobal(
    "fetch",
    vi.fn((input: RequestInfo | URL) => {
      const url = String(input);
      if (url.includes("/auth/me")) return Promise.resolve(jsonResponse(me(permissions)));
      if (url.includes("/versions")) {
        return Promise.resolve(
          jsonResponse([
            {
              id: "v1", document_id: "d1", version: 1, size_bytes: 10,
              checksum_sha256: "a".repeat(64), mime_type: "text/plain",
              created_by: "u1", created_at: now,
            },
          ]),
        );
      }
      if (url.includes("/documents/d1")) return Promise.resolve(jsonResponse(doc));
      if (url.includes("/documents")) {
        return Promise.resolve(
          jsonResponse({
            data: [doc],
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
      <DocumentsView />
    </QueryClientProvider>,
  );
}

afterEach(() => vi.unstubAllGlobals());

describe("DocumentsView (SCR-DOCLIB-01)", () => {
  it("shows upload, download and deactivate for owner-like permissions", async () => {
    stubFetch([
      "document.view", "document.create", "document.export", "document.admin",
      "document.update",
    ]);
    renderView();
    expect(await screen.findByText("Dokumen Uji")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Unggah Dokumen" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Unduh" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Nonaktifkan" })).toBeInTheDocument();
    expect(screen.getByText("NOT_SCANNED")).toBeInTheDocument();
    expect(screen.getByText(/OD-20/)).toBeInTheDocument();
  });

  it("hides create/download/deactivate without permissions (INV-26)", async () => {
    stubFetch(["document.view"]);
    renderView();
    expect(await screen.findByText("Dokumen Uji")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Unggah Dokumen" })).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Unduh" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Nonaktifkan" })).not.toBeInTheDocument();
    expect(screen.getByText("Anda tidak memiliki izin untuk aksi ini.")).toBeInTheDocument();
  });

  it("shows empty state when there are no documents (R2-05)", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn((input: RequestInfo | URL) => {
        const url = String(input);
        if (url.includes("/auth/me")) return Promise.resolve(jsonResponse(me(["document.view"])));
        return Promise.resolve(
          jsonResponse({
            data: [],
            meta: { page: 1, page_size: 100, total: 0, filters_applied: {} },
          }),
        );
      }),
    );
    renderView();
    expect(await screen.findByText("Belum ada dokumen.")).toBeInTheDocument();
  });

  it("shows error state when list request fails (R2-05)", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn((input: RequestInfo | URL) => {
        const url = String(input);
        if (url.includes("/auth/me")) return Promise.resolve(jsonResponse(me(["document.view"])));
        return Promise.resolve(
          new Response(
            JSON.stringify({
              error: {
                code: "INTERNAL_ERROR",
                message: "Terjadi kesalahan pada server.",
                details: [],
                correlation_id: "c",
              },
            }),
            { status: 500, headers: { "Content-Type": "application/json" } },
          ),
        );
      }),
    );
    renderView();
    expect(await screen.findByRole("alert")).toHaveTextContent("Terjadi kesalahan.");
  });

  it("shows permission state without document.view (F#13)", async () => {
    const fetchMock = vi.fn((input: RequestInfo | URL) => {
      const url = String(input);
      if (url.includes("/auth/me")) {
        return Promise.resolve(
          jsonResponse(me(["master_data.view"])),
        );
      }
      return Promise.resolve(jsonResponse({ data: [], meta: { total: 0 } }));
    });
    vi.stubGlobal("fetch", fetchMock);
    renderView();
    expect(
      await screen.findByText("Anda tidak memiliki izin melihat halaman ini."),
    ).toBeInTheDocument();
    expect(String(fetchMock.mock.calls[0][0])).toContain("/auth/me");
    expect(
      fetchMock.mock.calls.some((call) => String(call[0]).includes("/documents")),
    ).toBe(false);
  });
});
