import {
  afterEach,
  beforeEach,
  describe,
  expect,
  it,
  vi,
} from "vitest";
import {
  changePassword,
  getAuthTabId,
  getCurrentSession,
  getUserDisplayName,
  login,
  logout,
  registerAccount,
  requestEmailVerification,
  requestPasswordReset,
  confirmPasswordReset,
  updateCurrentProfile,
  verifyEmail,
} from "@/services/auth";
import type { AuthSession } from "@/types/auth";

const {
  apiGetMock,
  apiWriteMock,
  apiWriteNoContentMock,
  setCsrfTokenMock,
  channelCloseMock,
  channelPostMock,
} = vi.hoisted(() => ({
  apiGetMock: vi.fn(),
  apiWriteMock: vi.fn(),
  apiWriteNoContentMock: vi.fn(),
  setCsrfTokenMock: vi.fn(),
  channelCloseMock: vi.fn(),
  channelPostMock: vi.fn(),
}));

vi.mock("@/services/api", () => ({
  apiGet: apiGetMock,
  apiWrite: apiWriteMock,
  apiWriteNoContent: apiWriteNoContentMock,
  setCsrfToken: setCsrfTokenMock,
}));

const browserWindow = window as Window & { __finsightAuthTabId?: string };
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

afterEach(() => {
  delete browserWindow.__finsightAuthTabId;
  vi.unstubAllGlobals();
});

beforeEach(() => {
  apiGetMock.mockReset();
  apiWriteMock.mockReset();
  apiWriteNoContentMock.mockReset();
  setCsrfTokenMock.mockReset();
  channelCloseMock.mockReset();
  channelPostMock.mockReset();
  class TestBroadcastChannel {
    constructor(readonly name: string) {}

    postMessage(message: unknown) {
      channelPostMock(this.name, message);
    }

    close() {
      channelCloseMock();
    }
  }
  vi.stubGlobal("BroadcastChannel", TestBroadcastChannel);
});

describe("authentication tab identity", () => {
  it("stores a stable identifier on the browser window", () => {
    const tabId = getAuthTabId();

    expect(browserWindow.__finsightAuthTabId).toBe(tabId);
    expect(getAuthTabId()).toBe(tabId);
  });

  it("loads the current session and installs its CSRF token", async () => {
    const signal = new AbortController().signal;
    apiGetMock.mockResolvedValue(session);

    await expect(getCurrentSession(signal)).resolves.toEqual(session);

    expect(apiGetMock).toHaveBeenCalledWith("/auth/me", undefined, signal);
    expect(setCsrfTokenMock).toHaveBeenCalledWith("csrf-1");
  });

  it("uses the account API for verification and password recovery actions", async () => {
    apiWriteMock.mockResolvedValue({ message: "accepted" });
    const registration = {
      email: "person@example.com",
      password: "A long synthetic passphrase",
    };

    await registerAccount(registration);
    await verifyEmail("verification-token");
    await requestEmailVerification(registration.email);
    await requestPasswordReset(registration.email);
    await confirmPasswordReset({
      token: "reset-token",
      new_password: registration.password,
    });

    expect(apiWriteMock.mock.calls.map(([path, method, body]) => ({
      path,
      method,
      body,
    }))).toEqual([
      { path: "/auth/register", method: "POST", body: registration },
      {
        path: "/auth/verify-email",
        method: "POST",
        body: { token: "verification-token" },
      },
      {
        path: "/auth/resend-verification",
        method: "POST",
        body: { email: registration.email },
      },
      {
        path: "/auth/password-reset/request",
        method: "POST",
        body: { email: registration.email },
      },
      {
        path: "/auth/password-reset/confirm",
        method: "POST",
        body: { token: "reset-token", new_password: registration.password },
      },
    ]);
  });

  it("announces login to other tabs after setting the session CSRF token", async () => {
    apiWriteMock.mockResolvedValue(session);

    await expect(
      login({ email: session.user.email, password: "synthetic passphrase" }),
    ).resolves.toEqual(session);

    expect(setCsrfTokenMock).toHaveBeenCalledWith("csrf-1");
    expect(channelPostMock).toHaveBeenCalledWith(
      "finsight:auth-session",
      expect.objectContaining({ type: "session-changed" }),
    );
    expect(channelCloseMock).toHaveBeenCalledOnce();
  });

  it("revokes the server session, clears CSRF state, and notifies other tabs", async () => {
    apiWriteNoContentMock.mockResolvedValue(undefined);

    await logout();

    expect(apiWriteNoContentMock).toHaveBeenCalledWith("/auth/logout", "POST");
    expect(setCsrfTokenMock).toHaveBeenCalledWith(null);
    expect(channelPostMock).toHaveBeenCalledOnce();
    expect(channelCloseMock).toHaveBeenCalledOnce();
  });

  it("rotates CSRF state after profile and password changes", async () => {
    apiWriteMock.mockResolvedValue(session);

    await updateCurrentProfile({
      email: session.user.email,
      display_name: "Updated",
    });
    await changePassword({
      current_password: "current synthetic passphrase",
      new_password: "new synthetic passphrase",
    });

    expect(setCsrfTokenMock).toHaveBeenCalledTimes(2);
    expect(setCsrfTokenMock).toHaveBeenNthCalledWith(1, "csrf-1");
    expect(setCsrfTokenMock).toHaveBeenNthCalledWith(2, "csrf-1");
    expect(channelPostMock).toHaveBeenCalledOnce();
  });

  it("supports browsers without BroadcastChannel", async () => {
    vi.stubGlobal("BroadcastChannel", undefined);
    apiWriteMock.mockResolvedValue(session);

    await login({ email: session.user.email, password: "synthetic passphrase" });

    expect(setCsrfTokenMock).toHaveBeenCalledWith("csrf-1");
    expect(channelPostMock).not.toHaveBeenCalled();
  });

  it("uses a trimmed display name and falls back to email", () => {
    expect(getUserDisplayName(session.user)).toBe("Fin Sight");
    expect(
      getUserDisplayName({ ...session.user, display_name: "  " }),
    ).toBe(session.user.email);
  });
});
