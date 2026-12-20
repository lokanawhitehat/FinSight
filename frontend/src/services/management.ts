import { apiDelete, apiGet, apiWrite } from "@/services/api";
import type {
  BudgetListResponse,
  BudgetOverviewResponse,
  BudgetResponse,
  ExpenseCategory,
  MonthlyTrendsResponse,
  TransactionResponse,
  TransactionWrite,
} from "@/types/api";

export interface BudgetWrite {
  category: ExpenseCategory;
  amount_cents: number;
  period_start: string;
}

function periodParams(period: string): URLSearchParams {
  const [year, month] = period.split("-");
  return new URLSearchParams({ year, month: String(Number(month)) });
}

export function getAvailableBudgetPeriods(
  signal?: AbortSignal,
): Promise<MonthlyTrendsResponse> {
  return apiGet<MonthlyTrendsResponse>("/dashboard/trends", undefined, signal);
}

export function getTransactionDetails(
  transactionId: string,
  signal?: AbortSignal,
): Promise<TransactionResponse> {
  return apiGet<TransactionResponse>(
    `/transactions/${encodeURIComponent(transactionId)}`,
    undefined,
    signal,
  );
}

export function createTransaction(
  values: TransactionWrite,
): Promise<TransactionResponse> {
  return apiWrite<TransactionResponse>("/transactions", "POST", values);
}

export function updateTransaction(
  transactionId: string,
  values: Partial<TransactionWrite>,
): Promise<TransactionResponse> {
  return apiWrite<TransactionResponse>(
    `/transactions/${encodeURIComponent(transactionId)}`,
    "PATCH",
    values,
  );
}

export function deleteTransaction(transactionId: string): Promise<void> {
  return apiDelete(`/transactions/${encodeURIComponent(transactionId)}`);
}

export async function getBudgetPageData(
  period: string,
  signal?: AbortSignal,
): Promise<{ budgets: BudgetListResponse; overview: BudgetOverviewResponse }> {
  const params = periodParams(period);
  const [budgets, overview] = await Promise.all([
    apiGet<BudgetListResponse>("/budgets", params, signal),
    apiGet<BudgetOverviewResponse>("/budgets/overview", params, signal),
  ]);
  return { budgets, overview };
}

export function createBudget(values: BudgetWrite): Promise<BudgetResponse> {
  return apiWrite<BudgetResponse>("/budgets", "POST", values);
}

export function updateBudget(
  budgetId: number,
  values: Partial<BudgetWrite>,
): Promise<BudgetResponse> {
  return apiWrite<BudgetResponse>(`/budgets/${budgetId}`, "PATCH", values);
}

export function deleteBudget(budgetId: number): Promise<void> {
  return apiDelete(`/budgets/${budgetId}`);
}
