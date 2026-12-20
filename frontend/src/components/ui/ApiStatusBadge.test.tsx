import { screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import ApiStatusBadge from "@/components/ui/ApiStatusBadge";
import { renderWithQueryClient } from "@/test/render";

function jsonResponse(body: object, status = 200): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: async () => body,
  } as Response;
}

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("ApiStatusBadge", () => {
  it("reports PostgreSQL connectivity only when both health checks succeed", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const url = new URL(String(input));
      if (url.pathname.endsWith("/health/database")) {
        return jsonResponse({
          status: "ok",
          database: "postgresql",
          server_version: "PostgreSQL 16",
        });
      }
      return jsonResponse({ status: "ok", service: "finsight-api" });
    });
    vi.stubGlobal("fetch", fetchMock);

    renderWithQueryClient(<ApiStatusBadge />);

    await waitFor(() =>
      expect(screen.getByRole("status")).toHaveTextContent(
        "PostgreSQL connected",
      ),
    );
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });

  it("distinguishes an online API from an unavailable database", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const url = new URL(String(input));
      return url.pathname.endsWith("/health/database")
        ? jsonResponse(
            {
              error: {
                code: "database_unavailable",
                message: "Database unavailable",
              },
            },
            503,
          )
        : jsonResponse({ status: "ok", service: "finsight-api" });
    });
    vi.stubGlobal("fetch", fetchMock);

    renderWithQueryClient(<ApiStatusBadge />);

    await waitFor(() =>
      expect(screen.getByRole("status")).toHaveTextContent(
        "API online · database unavailable",
      ),
    );
  });
});
