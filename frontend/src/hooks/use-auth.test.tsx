import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { renderHook, waitFor } from "@testing-library/react";
import type { PropsWithChildren } from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiRequestError, setCsrfToken } from "@/services/api";
import { useCurrentSession } from "@/hooks/use-auth";
import { getCurrentSession } from "@/services/auth";
import type { AuthSession } from "@/types/auth";

const { getCurrentSessionMock, setCsrfTokenMock } = vi.hoisted(() => ({
  getCurrentSessionMock: vi.fn(),
  setCsrfTokenMock: vi.fn(),
}));

vi.mock("@/services/api", async (importOriginal) => {
  const actual =
    await importOriginal<typeof import("@/services/api")>();
  return { ...actual, setCsrfToken: setCsrfTokenMock };
});

vi.mock("@/services/auth", () => ({
  CURRENT_USER_QUERY_KEY: ["auth", "current-user"],
  getCurrentSession: getCurrentSessionMock,
}));

const session: AuthSession = {
  user: {
    user_id: "user-1",
    email: "person@example.com",
    email_verified: true,
    display_name: "Fin Sight",
    created_at: "2026-01-01T00:00:00Z",
  },
  csrf_token: "csrf-1",
};

function renderSessionHook() {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  function Wrapper({ children }: PropsWithChildren) {
    return (
      <QueryClientProvider client={queryClient}>
        {children}
      </QueryClientProvider>
    );
  }
  return {
    queryClient,
    ...renderHook(() => useCurrentSession(), { wrapper: Wrapper }),
  };
}

afterEach(() => {
  getCurrentSessionMock.mockReset();
  setCsrfTokenMock.mockReset();
});

describe("current authenticated session query", () => {
  it("returns the current server session", async () => {
    getCurrentSessionMock.mockResolvedValue(session);
    const { result, queryClient } = renderSessionHook();

    await waitFor(() => expect(result.current.isSuccess).toBe(true));

    expect(result.current.data).toEqual(session);
    expect(getCurrentSession).toHaveBeenCalled();
    queryClient.clear();
  });

  it("treats a 401 as a signed-out state and clears stale CSRF state", async () => {
    getCurrentSessionMock.mockRejectedValue(
      new ApiRequestError("Sign in required.", 401, "authentication_required"),
    );
    const { result, queryClient } = renderSessionHook();

    await waitFor(() => expect(result.current.isSuccess).toBe(true));

    expect(result.current.data).toBeNull();
    expect(setCsrfToken).toHaveBeenCalledWith(null);
    queryClient.clear();
  });

  it("surfaces non-authentication failures instead of treating them as logout", async () => {
    const failure = new ApiRequestError(
      "Service unavailable.",
      503,
      "service_unavailable",
    );
    getCurrentSessionMock.mockRejectedValue(failure);
    const { result, queryClient } = renderSessionHook();

    await waitFor(() => expect(result.current.isError).toBe(true));

    expect(result.current.error).toBe(failure);
    expect(setCsrfToken).not.toHaveBeenCalled();
    queryClient.clear();
  });
});
