import type { QueryClient } from "@tanstack/react-query";

export function invalidateFinancialResources(
  queryClient: QueryClient,
): Promise<void> {
  return queryClient
    .invalidateQueries({ queryKey: ["api-resource"] })
    .then(() => undefined);
}
