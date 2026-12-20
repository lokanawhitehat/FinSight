import { apiGet } from "@/services/api";
import { createDateRangeParams } from "@/services/query-params";
import type {
  DashboardFilters,
  TransactionListResponse,
} from "@/types/api";

export type TransactionSortField =
  | "transaction_date"
  | "amount_cents"
  | "category";

export interface TransactionPageQuery {
  filters?: Partial<DashboardFilters>;
  page?: number;
  pageSize?: number;
  search?: string;
  sortBy?: TransactionSortField;
  sortOrder?: "asc" | "desc";
}

function createTransactionParams(
  query: TransactionPageQuery,
): URLSearchParams {
  const filters = query.filters ?? {};
  const params = createDateRangeParams(filters);
  if (filters.type && filters.type !== "all") params.set("type", filters.type);
  if (filters.category && filters.category !== "All") {
    params.set("category", filters.category);
  }
  if (query.search?.trim()) params.set("search", query.search.trim());
  params.set("sort_by", query.sortBy ?? "transaction_date");
  params.set("sort_order", query.sortOrder ?? "desc");
  params.set("page", String(query.page ?? 1));
  params.set("page_size", String(query.pageSize ?? 25));
  return params;
}

export async function getTransactionPage(
  query: TransactionPageQuery,
  signal?: AbortSignal,
): Promise<TransactionListResponse> {
  return apiGet<TransactionListResponse>(
    "/transactions",
    createTransactionParams(query),
    signal,
  );
}
