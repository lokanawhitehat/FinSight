import type { DashboardFilters } from "@/types/api";

export function createDateRangeParams(
  filters: Partial<DashboardFilters>,
): URLSearchParams {
  const params = new URLSearchParams();
  if (filters.startDate || filters.endDate) {
    if (filters.startDate) params.set("start_date", filters.startDate);
    if (filters.endDate) params.set("end_date", filters.endDate);
    return params;
  }

  if (filters.year === undefined || filters.year === "all") return params;

  const month =
    filters.month === undefined || filters.month === "all"
      ? null
      : filters.month;
  const firstMonth = month ?? 1;
  const lastMonth = month ?? 12;
  const lastDay = new Date(Date.UTC(filters.year, lastMonth, 0)).getUTCDate();
  params.set(
    "start_date",
    `${filters.year}-${String(firstMonth).padStart(2, "0")}-01`,
  );
  params.set(
    "end_date",
    `${filters.year}-${String(lastMonth).padStart(2, "0")}-${lastDay}`,
  );
  return params;
}

export function createAnalyticsParams(
  filters: Partial<DashboardFilters> = {},
): URLSearchParams {
  const params = createDateRangeParams(filters);
  if (filters.type && filters.type !== "all") {
    params.set("transaction_type", filters.type);
  }
  if (filters.category && filters.category !== "All") {
    params.set("category", filters.category);
  }
  return params;
}
