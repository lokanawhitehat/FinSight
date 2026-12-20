"use client";

import { useQuery } from "@tanstack/react-query";
import { ApiRequestError, setCsrfToken } from "@/services/api";
import { CURRENT_USER_QUERY_KEY, getCurrentSession } from "@/services/auth";

export function useCurrentSession() {
  return useQuery({
    queryKey: CURRENT_USER_QUERY_KEY,
    queryFn: async ({ signal }) => {
      try {
        return await getCurrentSession(signal);
      } catch (error) {
        if (error instanceof ApiRequestError && error.status === 401) {
          setCsrfToken(null);
          return null;
        }
        throw error;
      }
    },
    staleTime: 60_000,
    refetchOnWindowFocus: true,
    refetchInterval: 5 * 60_000,
  });
}
