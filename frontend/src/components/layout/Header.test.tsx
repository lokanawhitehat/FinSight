import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import Header from "@/components/layout/Header";
import { ThemeProvider } from "@/components/layout/ThemeContext";

const { logoutMock, replaceMock } = vi.hoisted(() => ({
  logoutMock: vi.fn(),
  replaceMock: vi.fn(),
}));

vi.mock("next/navigation", () => ({
  usePathname: () => "/dashboard",
  useRouter: () => ({ replace: replaceMock }),
}));

vi.mock("@/services/auth", () => ({
  getUserDisplayName: (user: { display_name: string | null; email: string }) =>
    user.display_name || user.email,
  logout: logoutMock,
}));

vi.mock("@/components/ui/ApiStatusBadge", () => ({
  default: () => <span>API status</span>,
}));

beforeEach(() => {
  logoutMock.mockReset();
  replaceMock.mockReset();
});

describe("authenticated header", () => {
  it("clears cached finance data and navigates only after logout succeeds", async () => {
    const queryClient = new QueryClient();
    queryClient.setQueryData(["api-resource", "dashboard"], { private: true });
    logoutMock.mockResolvedValue(undefined);
    render(
      <QueryClientProvider client={queryClient}>
        <ThemeProvider>
          <Header
            user={{
              user_id: "user-1",
              email: "person@example.com",
              email_verified: true,
              display_name: "Fin Sight",
              created_at: "2026-01-01T00:00:00Z",
            }}
            mobileOpen={false}
            onToggleSidebar={vi.fn()}
            onOpenMobileNav={vi.fn()}
          />
        </ThemeProvider>
      </QueryClientProvider>,
    );

    fireEvent.click(screen.getByRole("button", { name: "Sign out" }));

    await waitFor(() => expect(replaceMock).toHaveBeenCalledWith("/login"));
    expect(queryClient.getQueryData(["api-resource", "dashboard"])).toBeUndefined();
    expect(screen.getByText("Fin Sight")).toBeVisible();
  });
});
