import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import RegisterPage from "@/app/register/page";

const { registerAccountMock } = vi.hoisted(() => ({
  registerAccountMock: vi.fn(),
}));

vi.mock("@/services/auth", () => ({
  registerAccount: registerAccountMock,
}));

beforeEach(() => {
  registerAccountMock.mockReset();
});

describe("registration page", () => {
  it("enforces the passphrase policy and matching confirmation", async () => {
    const user = userEvent.setup();
    render(
      <QueryClientProvider client={new QueryClient()}>
        <RegisterPage />
      </QueryClientProvider>,
    );

    await user.type(screen.getByLabelText("Email address"), "new@example.com");
    await user.type(screen.getByLabelText(/^Password/), "short");
    await user.type(
      screen.getByLabelText("Confirm password"),
      "different password",
    );
    await user.click(screen.getByRole("button", { name: "Create account" }));

    expect(await screen.findByText("Use at least 12 characters.")).toBeVisible();
    expect(screen.getByText("Passwords do not match.")).toBeVisible();
    expect(registerAccountMock).not.toHaveBeenCalled();
  });

  it("shows a generic registration response without signing in automatically", async () => {
    const user = userEvent.setup();
    registerAccountMock.mockResolvedValue({
      message: "If the address can be registered, a verification email will be sent.",
    });
    render(
      <QueryClientProvider client={new QueryClient()}>
        <RegisterPage />
      </QueryClientProvider>,
    );

    await user.type(screen.getByLabelText("Email address"), "new@example.com");
    await user.type(
      screen.getByLabelText(/^Password/),
      "A long passphrase 2026",
    );
    await user.type(
      screen.getByLabelText("Confirm password"),
      "A long passphrase 2026",
    );
    await user.click(screen.getByRole("button", { name: "Create account" }));

    expect(await screen.findByRole("status")).toHaveTextContent(
      "If the address can be registered",
    );
    expect(registerAccountMock.mock.calls[0]?.[0]).toEqual({
      email: "new@example.com",
      password: "A long passphrase 2026",
      display_name: undefined,
    });
  });

  it("offers a route to request another verification email", async () => {
    const user = userEvent.setup();
    registerAccountMock.mockResolvedValue({
      message: "If the address can be registered, a verification email will be sent.",
    });
    render(
      <QueryClientProvider client={new QueryClient()}>
        <RegisterPage />
      </QueryClientProvider>,
    );

    await user.type(screen.getByLabelText("Email address"), "new@example.com");
    await user.type(
      screen.getByLabelText(/^Password/),
      "A long passphrase 2026",
    );
    await user.type(
      screen.getByLabelText("Confirm password"),
      "A long passphrase 2026",
    );
    await user.click(screen.getByRole("button", { name: "Create account" }));

    expect(
      await screen.findByRole("link", { name: "Resend a verification email" }),
    ).toHaveAttribute("href", "/verify-email");
  });
});
