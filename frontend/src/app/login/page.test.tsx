import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import LoginPage from "@/app/login/page";
import type { AuthSession } from "@/types/auth";

const { loginMock, replaceMock } = vi.hoisted(() => ({
  loginMock: vi.fn(),
  replaceMock: vi.fn(),
}));

vi.mock("next/navigation", () => ({
  useRouter: () => ({ replace: replaceMock }),
}));

vi.mock("@/services/auth", () => ({
  CURRENT_USER_QUERY_KEY: ["auth", "current-user"],
  login: loginMock,
}));

function renderLogin(queryClient = new QueryClient()) {
  return {
    queryClient,
    ...render(
      <QueryClientProvider client={queryClient}>
        <LoginPage />
      </QueryClientProvider>,
    ),
  };
}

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

beforeEach(() => {
  loginMock.mockReset();
  replaceMock.mockReset();
});

describe("login page", () => {
  it("validates credentials before submitting", async () => {
    const user = userEvent.setup();
    renderLogin();

    await user.type(screen.getByLabelText("Email address"), "not-an-email");
    await user.type(screen.getByLabelText("Password"), "password");
    await user.click(screen.getByRole("button", { name: "Sign in" }));

    expect(await screen.findByText("Enter a valid email address.")).toBeVisible();
    expect(loginMock).not.toHaveBeenCalled();
  });

  it("stores the authenticated profile, clears old finance data and navigates", async () => {
    const user = userEvent.setup();
    const queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    });
    queryClient.setQueryData(["api-resource", "dashboard"], { stale: true });
    loginMock.mockResolvedValue(session);
    renderLogin(queryClient);

    await user.type(screen.getByLabelText("Email address"), "person@example.com");
    await user.type(screen.getByLabelText("Password"), "correct horse");
    await user.click(screen.getByRole("button", { name: "Sign in" }));

    await waitFor(() => expect(replaceMock).toHaveBeenCalledWith("/dashboard"));
    expect(queryClient.getQueryData(["api-resource", "dashboard"])).toBeUndefined();
    expect(queryClient.getQueryData(["auth", "current-user"])).toEqual(session);
    expect(loginMock.mock.calls[0]?.[0]).toEqual({
      email: "person@example.com",
      password: "correct horse",
    });
  });
});
