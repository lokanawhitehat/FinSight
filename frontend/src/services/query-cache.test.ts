import { QueryClient } from "@tanstack/react-query";
import { afterEach, describe, expect, it } from "vitest";
import { invalidateFinancialResources } from "@/services/query-cache";

const queryClient = new QueryClient({
  defaultOptions: { queries: { retry: false } },
});

afterEach(() => {
  queryClient.clear();
});

describe("invalidateFinancialResources", () => {
  it("invalidates API-backed financial resources without affecting unrelated queries", async () => {
    queryClient.setQueryData(["api-resource", "dashboard"], { total: 1 });
    queryClient.setQueryData(["local-preferences"], { theme: "dark" });

    await invalidateFinancialResources(queryClient);

    expect(
      queryClient.getQueryState(["api-resource", "dashboard"])?.isInvalidated,
    ).toBe(true);
    expect(
      queryClient.getQueryState(["local-preferences"])?.isInvalidated,
    ).toBe(false);
  });
});
