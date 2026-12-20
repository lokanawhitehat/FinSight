import { afterEach, describe, expect, it, vi } from "vitest";
import {
  apiGet,
  apiWrite,
  SESSION_EXPIRED_EVENT,
  setCsrfToken,
} from "@/services/api";

const fetchMock = vi.fn<typeof fetch>();

afterEach(() => {
  setCsrfToken(null);
  vi.unstubAllGlobals();
  fetchMock.mockReset();
});

describe("session-aware API requests", () => {
  it("sends browser credentials and the current CSRF token for writes", async () => {
    fetchMock.mockResolvedValue(
      new Response(JSON.stringify({ transaction_id: "tx-1" }), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    );
    vi.stubGlobal("fetch", fetchMock);
    setCsrfToken("csrf-test-token");

    await apiWrite("/transactions", "POST", { amount_cents: 500 });

    const request = fetchMock.mock.calls[0]?.[1];
    expect(request?.credentials).toBe("include");
    expect(new Headers(request?.headers).get("X-CSRF-Token")).toBe(
      "csrf-test-token",
    );
  });

  it("notifies the app when a protected API request loses its session", async () => {
    fetchMock.mockResolvedValue(
      new Response(
        JSON.stringify({
          error: {
            code: "authentication_required",
            message: "Authentication is required.",
            request_id: "request-1",
          },
        }),
        { status: 401, headers: { "Content-Type": "application/json" } },
      ),
    );
    vi.stubGlobal("fetch", fetchMock);
    const onExpired = vi.fn();
    window.addEventListener(SESSION_EXPIRED_EVENT, onExpired);

    await expect(apiGet("/dashboard/summary")).rejects.toMatchObject({
      status: 401,
    });

    expect(onExpired).toHaveBeenCalledOnce();
    window.removeEventListener(SESSION_EXPIRED_EVENT, onExpired);
  });
});
