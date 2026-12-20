"use client";

import { useCallback } from "react";
import { useApiResource } from "@/hooks/useApiResource";
import {
  getApiConnectivity,
  type ApiConnectivity,
} from "@/services/connectivity";

export default function ApiStatusBadge() {
  const load = useCallback(
    (signal: AbortSignal) => getApiConnectivity(signal),
    [],
  );
  const { data, isLoading } = useApiResource<ApiConnectivity>(
    "api-connectivity",
    load,
  );

  const tone = isLoading
    ? "checking"
    : data?.api === "connected" && data.database === "connected"
      ? "connected"
      : data?.api === "connected"
        ? "degraded"
        : "unavailable";
  const label = isLoading
    ? "Checking API"
    : tone === "connected"
      ? "PostgreSQL connected"
      : tone === "degraded"
        ? "API online · database unavailable"
        : "API unavailable";
  const compactLabel = isLoading
    ? "Check"
    : tone === "connected"
      ? "DB"
      : tone === "degraded"
        ? "API"
        : "Offline";

  return (
    <span
      aria-live="polite"
      aria-label={label}
      className={`api-status api-status-${tone}`}
      role="status"
      title={label}
    >
      <span aria-hidden="true" className="api-status-dot" />
      <span className="api-status-label">{label}</span>
      <span aria-hidden="true" className="api-status-compact">{compactLabel}</span>
    </span>
  );
}
