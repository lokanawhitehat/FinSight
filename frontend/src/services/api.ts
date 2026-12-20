import type { ApiErrorResponse } from "@/types/api";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_FINSIGHT_API_URL ?? "http://127.0.0.1:8000/api/v1";

export const SESSION_EXPIRED_EVENT = "finsight:session-expired";

let csrfToken: string | null = null;

function getLocalApiBaseUrl(): URL {
  const url = new URL(API_BASE_URL);
  const isLoopback = ["127.0.0.1", "localhost", "[::1]"].includes(url.hostname);
  const isProductionHttps =
    process.env.NODE_ENV === "production" && url.protocol === "https:";
  if (
    (!isLoopback && !isProductionHttps) ||
    url.username ||
    url.password ||
    url.hash
  ) {
    throw new Error(
      "FinSight's API must use loopback locally or HTTPS in production.",
    );
  }
  return url;
}

export function setCsrfToken(token: string | null): void {
  csrfToken = token;
}

export class ApiRequestError extends Error {
  constructor(
    message: string,
    public readonly status: number,
    public readonly code: string,
    public readonly requestId?: string,
  ) {
    super(message);
    this.name = "ApiRequestError";
  }
}

function getApiUrl(
  path: string,
  searchParams?: URLSearchParams,
): URL {
  const url = new URL(
    `${getLocalApiBaseUrl().toString().replace(/\/$/, "")}${path}`,
  );
  searchParams?.forEach((value, key) => url.searchParams.set(key, value));
  return url;
}

async function throwForErrorResponse(response: Response): Promise<void> {
  if (response.ok) return;
  const body = (await response.json().catch(() => null)) as ApiErrorResponse | null;
  throw new ApiRequestError(
    body?.error.message ?? "The request could not be completed.",
    response.status,
    body?.error.code ?? "request_failed",
    body?.error.request_id,
  );
}

async function apiRequest(
  path: string,
  init: RequestInit,
  searchParams?: URLSearchParams,
  signal?: AbortSignal,
): Promise<Response> {
  const method = (init.method ?? "GET").toUpperCase();
  const headers = new Headers(init.headers);
  headers.set("Accept", "application/json");
  if (csrfToken && !["GET", "HEAD", "OPTIONS"].includes(method)) {
    headers.set("X-CSRF-Token", csrfToken);
  }

  const response = await fetch(getApiUrl(path, searchParams), {
    ...init,
    headers,
    signal,
    cache: "no-store",
    credentials: "include",
  });
  if (
    response.status === 401 &&
    !(path === "/auth/me" && method === "GET") &&
    path !== "/auth/login" &&
    path !== "/auth/register"
  ) {
    setCsrfToken(null);
    if (typeof window !== "undefined") {
      window.dispatchEvent(new Event(SESSION_EXPIRED_EVENT));
    }
  }
  await throwForErrorResponse(response);
  return response;
}

export async function apiGet<T>(
  path: string,
  searchParams?: URLSearchParams,
  signal?: AbortSignal,
): Promise<T> {
  const response = await apiRequest(
    path,
    { method: "GET", headers: { Accept: "application/json" } },
    searchParams,
    signal,
  );
  return (await response.json()) as T;
}

export async function apiWrite<T>(
  path: string,
  method: "POST" | "PATCH",
  body: object,
): Promise<T> {
  const response = await apiRequest(path, {
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  return (await response.json()) as T;
}

export async function apiWriteNoContent(
  path: string,
  method: "POST",
): Promise<void> {
  await apiRequest(path, { method });
}

export async function apiDelete(path: string): Promise<void> {
  await apiRequest(path, { method: "DELETE" });
}
