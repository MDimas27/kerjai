import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { AuditView } from "@/features/audit/AuditView";

function jsonResponse(payload: unknown) {
  return new Response(JSON.stringify(payload), {
    status: 200,
    headers: { "Content-Type": "application/json" },
  });
}

afterEach(() => vi.unstubAllGlobals());

describe("AuditView (SCR-AUD-01)", () => {
  it("renders masked audit events and export only with audit.export", async () => {
    const fetchMock = vi.fn((input: RequestInfo | URL) => {
      const url = String(input);
      if (url.includes("/auth/me")) {
        return Promise.resolve(
          jsonResponse({
            user: {
              id: "u1", email: "a@example.com", display_name: "A", status: "ACTIVE",
              created_at: "2026-12-28T00:00:00Z", updated_at: "2026-12-28T00:00:00Z",
            },
            workspace_id: "w1", workspace_name: "WS", company_id: "c1",
            company_display_name: "Demo", permissions: ["audit.view"], csrf_token: "x",
          }),
        );
      }
      if (url.includes("/audit/events")) {
        return Promise.resolve(
          jsonResponse({
            data: [
              {
                id: "e1", actor: "admin@example.com", action: "update", entity: "user",
                entity_id: "u1", occurred_at: "2026-12-28T00:00:00Z",
                before: { password: "***" }, after: { name: "Baru" },
                reason: "koreksi", request_id: "c1", source: "api",
              },
            ],
            meta: { page: 1, page_size: 25, total: 1, filters_applied: {} },
          }),
        );
      }
      return Promise.resolve(
        jsonResponse({
          data: [
            {
              id: "s1", event_type: "LOGIN_SUCCESS", actor_email: "admin@example.com",
              workspace_id: "w1", occurred_at: "2026-12-28T00:00:00Z", details: null,
              request_id: "c1",
            },
          ],
          meta: { page: 1, page_size: 25, total: 1, filters_applied: {} },
        }),
      );
    });
    vi.stubGlobal("fetch", fetchMock);
    const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={client}>
        <AuditView />
      </QueryClientProvider>,
    );
    await waitFor(() => expect(screen.getByText("update")).toBeInTheDocument());
    expect(screen.getByText(/"\*\*\*"/)).toBeInTheDocument();
    expect(screen.getByText("LOGIN_SUCCESS")).toBeInTheDocument();
    // permission audit.view tanpa audit.export -> tombol ekspor tidak tampil
    expect(screen.queryByRole("link", { name: "Ekspor CSV" })).not.toBeInTheDocument();
  });
});
