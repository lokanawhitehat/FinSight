import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import type { ReactNode } from "react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import ForgotPasswordPage from "@/app/forgot-password/page";
import ResetPasswordPage from "@/app/reset-password/page";
import VerifyEmailPage from "@/app/verify-email/page";

const {
  confirmPasswordResetMock,
  requestEmailVerificationMock,
  requestPasswordResetMock,
  searchParamsMock,
  verifyEmailMock,
} = vi.hoisted(() => ({
  confirmPasswordResetMock: vi.fn(),
  requestEmailVerificationMock: vi.fn(),
  requestPasswordResetMock: vi.fn(),
  searchParamsMock: vi.fn(),
  verifyEmailMock: vi.fn(),
}));

vi.mock("next/navigation", () => ({
  useSearchParams: searchParamsMock,
}));

vi.mock("@/services/auth", () => ({
  confirmPasswordReset: confirmPasswordResetMock,
  requestEmailVerification: requestEmailVerificationMock,
  requestPasswordReset: requestPasswordResetMock,
  verifyEmail: verifyEmailMock,
}));

function renderPage(page: ReactNode) {
  return render(
    <QueryClientProvider
      client={new QueryClient({
        defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
      })}
    >
      {page}
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  confirmPasswordResetMock.mockReset();
  requestEmailVerificationMock.mockReset();
  requestPasswordResetMock.mockReset();
  verifyEmailMock.mockReset();
  searchParamsMock.mockReturnValue(new URLSearchParams());
});

describe("email-based account recovery", () => {
  it("requests password recovery without exposing whether an account exists", async () => {
    const user = userEvent.setup();
    requestPasswordResetMock.mockResolvedValue({
      message: "If the address can be used for this request, an email will be sent.",
    });
    renderPage(<ForgotPasswordPage />);

    await user.type(
      screen.getByLabelText("Email address"),
      "person@example.com",
    );
    await user.click(screen.getByRole("button", { name: "Send reset link" }));

    expect(await screen.findByRole("status")).toHaveTextContent(
      "If the address can be used for this request",
    );
    expect(requestPasswordResetMock.mock.calls[0]?.[0]).toBe("person@example.com");
  });

  it("allows a verification email to be re-requested using an accessible form", async () => {
    const user = userEvent.setup();
    requestEmailVerificationMock.mockResolvedValue({
      message: "If the address can be used for this request, an email will be sent.",
    });
    renderPage(<VerifyEmailPage />);

    await user.type(
      screen.getByLabelText("Email address"),
      "person@example.com",
    );
    await user.click(
      screen.getByRole("button", { name: "Send verification email" }),
    );

    expect(await screen.findByRole("status")).toHaveTextContent(
      "If the address can be used for this request",
    );
    expect(requestEmailVerificationMock.mock.calls[0]?.[0]).toBe(
      "person@example.com",
    );
  });

  it("validates and submits a reset token with the new passphrase", async () => {
    const user = userEvent.setup();
    searchParamsMock.mockReturnValue(new URLSearchParams("token=single-use-token"));
    confirmPasswordResetMock.mockResolvedValue({
      message: "Password updated. Sign in with your new password.",
    });
    renderPage(<ResetPasswordPage />);

    await user.type(
      screen.getByLabelText("New password"),
      "A secure recovery passphrase 2026",
    );
    await user.type(
      screen.getByLabelText("Confirm new password"),
      "A secure recovery passphrase 2026",
    );
    await user.click(screen.getByRole("button", { name: "Update password" }));

    await waitFor(() => expect(confirmPasswordResetMock).toHaveBeenCalled());
    expect(confirmPasswordResetMock.mock.calls[0]?.[0]).toEqual({
      token: "single-use-token",
      new_password: "A secure recovery passphrase 2026",
    });
    expect(await screen.findByRole("status")).toHaveTextContent(
      "Password updated.",
    );
  });
});
