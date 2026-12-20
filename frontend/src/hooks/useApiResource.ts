"use client";

import { useQuery } from "@tanstack/react-query";

export function useApiResource<T>(
  requestKey: string,
  load: (signal: AbortSignal) => Promise<T>,
  enabled = true,
) {
  const query = useQuery({
    queryKey: ["api-resource", requestKey],
    queryFn: ({ signal }) => load(signal),
    enabled,
    retry: false,
    refetchOnWindowFocus: false,
  });

  return {
    data: query.data ?? null,
    error: query.error,
    isLoading: query.isLoading,
    retry: () => {
      void query.refetch();
    },
  };
}
