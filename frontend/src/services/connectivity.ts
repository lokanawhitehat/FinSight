import { apiGet } from "@/services/api";
import type {
  ApiHealthResponse,
  DatabaseHealthResponse,
} from "@/types/api";

export interface ApiConnectivity {
  api: "connected" | "unavailable";
  database: "connected" | "unavailable";
  databaseName?: string;
}

export async function getApiConnectivity(
  signal?: AbortSignal,
): Promise<ApiConnectivity> {
  const [api, database] = await Promise.allSettled([
    apiGet<ApiHealthResponse>("/health", undefined, signal),
    apiGet<DatabaseHealthResponse>("/health/database", undefined, signal),
  ]);
  return {
    api: api.status === "fulfilled" ? "connected" : "unavailable",
    database:
      database.status === "fulfilled" &&
      database.value.database === "postgresql"
        ? "connected"
        : "unavailable",
    ...(database.status === "fulfilled"
      ? { databaseName: database.value.database }
      : {}),
  };
}
