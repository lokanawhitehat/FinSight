import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import SettingsPage from "@/app/settings/page";
import { ThemeProvider } from "@/components/layout/ThemeContext";
import type { AuthSession } from "@/types/auth";

const { changePasswordMock, updateProfileMock, session } = vi.hoisted(() => ({
  changePasswordMock: vi.fn(),
  updateProfileMock: vi.fn(),
  session: {
    user: {
      user_id: "user-1",
      email: "person@example.com",
      email_verified: true,
      display_name: "Fin Sight",
      created_at: "2026-01-01T00:00:00Z",
    },
    csrf_token: "csrf-1",
  },
}));

vi.mock("@/hooks/use-auth", () => ({
  useCurrentSession: () => ({ data: session, isPending: false, isError: false }),
}));

vi.mock("@/services/auth", () => ({
  CURRENT_USER_QUERY_KEY: ["auth", "current-user"],
  changePassword: changePasswordMock,
  updateCurrentProfile: updateProfileMock,
}));

vi.mock("@/components/ui/ApiStatusBadge", () => ({
  default: () => <span>API status</span>,
}));

function renderSettings() {
  const queryClient = new QueryClient();
  return {
    queryClient,
    ...render(
      <QueryClientProvider client={queryClient}>
        <ThemeProvider>
          <SettingsPage />
        </ThemeProvider>
      </QueryClientProvider>,
    ),
  };
}

beforeEach(() => {
  changePasswordMock.mockReset();
  updateProfileMock.mockReset();
});

describe("account settings", () => {
  it("updates the profile and refreshes the current-user cache", async () => {
    const user = userEvent.setup();
    const updatedSession: AuthSession = {
      ...session,
      user: { ...session.user, display_name: "Updated Name" },
    };
    updateProfileMock.mockResolvedValue(updatedSession);
    const { queryClient } = renderSettings();

    await user.clear(screen.getByLabelText("Display name"));
    await user.type(screen.getByLabelText("Display name"), "Updated Name");
    await user.click(screen.getByRole("button", { name: "Save profile" }));

    await waitFor(() => expect(updateProfileMock).toHaveBeenCalled());
    expect(updateProfileMock.mock.calls[0]?.[0]).toEqual({
      email: "person@example.com",
      display_name: "Updated Name",
    });
    expect(queryClient.getQueryData(["auth", "current-user"])).toEqual(
      updatedSession,
    );
    expect(await screen.findByRole("status")).toHaveTextContent(
      "Your profile has been updated.",
    );
  });

  it("changes the password only after matching form validation and updates the session", async () => {
    const user = userEvent.setup();
    const updatedSession: AuthSession = {
      ...session,
      csrf_token: "csrf-rotated",
    };
    changePasswordMock.mockResolvedValue(updatedSession);
    const { queryClient } = renderSettings();

    await user.type(screen.getByLabelText("Current password"), "current pass");
    await user.type(
      screen.getByLabelText(/^New password/),
      "A new long passphrase 2026",
    );
    await user.type(
      screen.getByLabelText("Confirm new password"),
      "A new long passphrase 2026",
    );
    await user.click(screen.getByRole("button", { name: "Change password" }));

    await waitFor(() => expect(changePasswordMock).toHaveBeenCalled());
    expect(changePasswordMock.mock.calls[0]?.[0]).toEqual({
      current_password: "current pass",
      new_password: "A new long passphrase 2026",
    });
    expect(queryClient.getQueryData(["auth", "current-user"])).toEqual(
      updatedSession,
    );
    expect(await screen.findByRole("status")).toHaveTextContent(
      "Your password has been changed.",
    );
  });
});
