import { apiGet, apiWrite, apiWriteNoContent, setCsrfToken } from "@/services/api";
import type {
  AuthSession,
  AuthenticatedUser,
  EmailActionResponse,
  RegistrationResponse,
} from "@/types/auth";

export const CURRENT_USER_QUERY_KEY = ["auth", "current-user"] as const;
export const AUTH_SESSION_CHANNEL = "finsight:auth-session";

export function getAuthTabId(): string {
  const browserWindow = window as Window & { __finsightAuthTabId?: string };
  browserWindow.__finsightAuthTabId ??= crypto.randomUUID();
  return browserWindow.__finsightAuthTabId;
}

function announceSessionChange(): void {
  if (typeof BroadcastChannel === "undefined") return;
  const channel = new BroadcastChannel(AUTH_SESSION_CHANNEL);
  channel.postMessage({ type: "session-changed", source: getAuthTabId() });
  channel.close();
}

export async function getCurrentSession(
  signal?: AbortSignal,
): Promise<AuthSession> {
  const session = await apiGet<AuthSession>("/auth/me", undefined, signal);
  setCsrfToken(session.csrf_token);
  return session;
}

export async function registerAccount(values: {
  email: string;
  password: string;
  display_name?: string;
}): Promise<RegistrationResponse> {
  return apiWrite<RegistrationResponse>("/auth/register", "POST", values);
}

export async function verifyEmail(token: string): Promise<EmailActionResponse> {
  return apiWrite<EmailActionResponse>("/auth/verify-email", "POST", { token });
}

export async function requestEmailVerification(
  email: string,
): Promise<EmailActionResponse> {
  return apiWrite<EmailActionResponse>("/auth/resend-verification", "POST", {
    email,
  });
}

export async function requestPasswordReset(
  email: string,
): Promise<EmailActionResponse> {
  return apiWrite<EmailActionResponse>("/auth/password-reset/request", "POST", {
    email,
  });
}

export async function confirmPasswordReset(values: {
  token: string;
  new_password: string;
}): Promise<EmailActionResponse> {
  return apiWrite<EmailActionResponse>(
    "/auth/password-reset/confirm",
    "POST",
    values,
  );
}

export async function login(values: {
  email: string;
  password: string;
}): Promise<AuthSession> {
  const session = await apiWrite<AuthSession>("/auth/login", "POST", values);
  setCsrfToken(session.csrf_token);
  announceSessionChange();
  return session;
}

export async function logout(): Promise<void> {
  await apiWriteNoContent("/auth/logout", "POST");
  setCsrfToken(null);
  announceSessionChange();
}

export async function updateCurrentProfile(values: {
  email: string;
  display_name: string | null;
}): Promise<AuthSession> {
  const session = await apiWrite<AuthSession>("/auth/me", "PATCH", values);
  setCsrfToken(session.csrf_token);
  return session;
}

export async function changePassword(values: {
  current_password: string;
  new_password: string;
}): Promise<AuthSession> {
  const session = await apiWrite<AuthSession>(
    "/auth/change-password",
    "POST",
    values,
  );
  setCsrfToken(session.csrf_token);
  announceSessionChange();
  return session;
}

export function getUserDisplayName(user: AuthenticatedUser): string {
  return user.display_name?.trim() || user.email;
}
