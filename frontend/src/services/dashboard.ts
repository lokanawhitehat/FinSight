import { apiGet } from "@/services/api";
import { getTransactionPage } from "@/services/transactions";
import type {
  BudgetOverviewResponse,
  CashFlowResponse,
  CategoryBreakdownItem,
  CategoryBreakdownResponse,
  DashboardFilters,
  FinancialReportResponse,
  FinancialSummaryResponse,
  MonthlyTrendsResponse,
  SavingsAnalysisResponse,
  TransactionResponse,
  TransactionType,
} from "@/types/api";
import { DEFAULT_DASHBOARD_FILTERS } from "@/types/api";
import {
  createAnalyticsParams,
} from "@/services/query-params";

export interface DashboardAvailability {
  periods: string[];
  defaultFilters: DashboardFilters;
}

export interface DashboardData {
  summary: FinancialSummaryResponse;
  trends: MonthlyTrendsResponse;
  cashFlow: CashFlowResponse;
  savings: SavingsAnalysisResponse;
  categories: CategoryBreakdownResponse;
  incomeSources: CategoryBreakdownResponse;
  expenses: CategoryBreakdownResponse;
  topCategories: CategoryBreakdownItem[];
  budgetOverview: BudgetOverviewResponse;
  recentTransactions: TransactionResponse[];
  report: FinancialReportResponse;
}

function createBudgetParams(filters: DashboardFilters): URLSearchParams {
  let dateValue = filters.endDate || filters.startDate;
  if (!dateValue && filters.year !== "all") {
    const month = filters.month === "all" ? 12 : filters.month;
    dateValue = `${filters.year}-${String(month).padStart(2, "0")}-01`;
  }
  if (!dateValue) dateValue = new Date().toISOString().slice(0, 10);

  const [year, month] = dateValue.split("-");
  return new URLSearchParams({ year, month: String(Number(month)) });
}

export async function getDashboardAvailability(
  signal?: AbortSignal,
): Promise<DashboardAvailability> {
  const firstTransactionQuery = {
    page: 1,
    pageSize: 1,
    sortBy: "transaction_date" as const,
    sortOrder: "asc" as const,
  };
  const lastTransactionQuery = {
    ...firstTransactionQuery,
    sortOrder: "desc" as const,
  };
  const [trends, firstTransactions, lastTransactions] = await Promise.all([
    apiGet<MonthlyTrendsResponse>("/dashboard/trends", undefined, signal),
    getTransactionPage(firstTransactionQuery, signal),
    getTransactionPage(lastTransactionQuery, signal),
  ]);
  const firstDate = firstTransactions.items[0]?.transaction_date;
  const lastDate = lastTransactions.items[0]?.transaction_date;

  return {
    periods: [...new Set(trends.items.map((item) => item.month))].sort(),
    defaultFilters: {
      ...DEFAULT_DASHBOARD_FILTERS,
      startDate: firstDate && lastDate ? firstDate : "",
      endDate: firstDate && lastDate ? lastDate : "",
    },
  };
}

export async function getDashboardData(
  filters: DashboardFilters,
  signal?: AbortSignal,
): Promise<DashboardData> {
  const analyticsParams = createAnalyticsParams(filters);
  const breakdownType: TransactionType =
    filters.type === "income" ? "income" : "expense";
  const categoryParams = new URLSearchParams(analyticsParams);
  categoryParams.set("type", breakdownType);
  const trendParams = new URLSearchParams(analyticsParams);
  trendParams.set(
    "metric",
    filters.type === "income"
      ? "income"
      : filters.type === "expense"
        ? "expenses"
        : "net_cash_flow",
  );
  const incomeParams = new URLSearchParams(analyticsParams);
  const expenseParams = new URLSearchParams(analyticsParams);
  const recentTransactionQuery = {
    filters,
    page: 1,
    pageSize: 6,
    sortBy: "transaction_date",
    sortOrder: "desc",
  } as const;

  const [
    summary,
    trends,
    cashFlow,
    savings,
    categories,
    incomeSources,
    expenses,
    budgetOverview,
    recentTransactions,
    report,
  ] = await Promise.all([
    apiGet<FinancialSummaryResponse>(
      "/dashboard/summary",
      analyticsParams,
      signal,
    ),
    apiGet<MonthlyTrendsResponse>("/dashboard/trends", trendParams, signal),
    apiGet<CashFlowResponse>(
      "/dashboard/cash-flow",
      analyticsParams,
      signal,
    ),
    apiGet<SavingsAnalysisResponse>(
      "/dashboard/savings",
      analyticsParams,
      signal,
    ),
    apiGet<CategoryBreakdownResponse>(
      "/dashboard/categories",
      categoryParams,
      signal,
    ),
    apiGet<CategoryBreakdownResponse>(
      "/income/breakdown",
      incomeParams,
      signal,
    ),
    apiGet<CategoryBreakdownResponse>(
      "/expenses/breakdown",
      expenseParams,
      signal,
    ),
    apiGet<BudgetOverviewResponse>(
      "/budgets/overview",
      createBudgetParams(filters),
      signal,
    ),
    getTransactionPage(recentTransactionQuery, signal),
    apiGet<FinancialReportResponse>(
      "/reports/summary",
      analyticsParams,
      signal,
    ),
  ]);

  return {
    summary,
    trends,
    cashFlow,
    savings,
    categories,
    incomeSources,
    expenses,
    topCategories: expenses.items.slice(0, 5),
    budgetOverview,
    recentTransactions: recentTransactions.items,
    report,
  };
}

export interface IncomePageData {
  summary: FinancialSummaryResponse;
  trends: MonthlyTrendsResponse;
  incomeSources: CategoryBreakdownResponse;
}

export interface ExpensePageData {
  summary: FinancialSummaryResponse;
  trends: MonthlyTrendsResponse;
  categories: CategoryBreakdownResponse;
}

export async function getIncomePageData(
  signal?: AbortSignal,
): Promise<IncomePageData> {
  const params = new URLSearchParams({ transaction_type: "income" });
  const trendParams = new URLSearchParams(params);
  trendParams.set("metric", "income");
  const [summary, trends, incomeSources] = await Promise.all([
    apiGet<FinancialSummaryResponse>("/dashboard/summary", params, signal),
    apiGet<MonthlyTrendsResponse>("/dashboard/trends", trendParams, signal),
    apiGet<CategoryBreakdownResponse>("/income/breakdown", params, signal),
  ]);
  return { summary, trends, incomeSources };
}

export async function getExpensePageData(
  signal?: AbortSignal,
): Promise<ExpensePageData> {
  const params = new URLSearchParams({ transaction_type: "expense" });
  const trendParams = new URLSearchParams(params);
  trendParams.set("metric", "expenses");
  const [summary, trends, categories] = await Promise.all([
    apiGet<FinancialSummaryResponse>("/dashboard/summary", params, signal),
    apiGet<MonthlyTrendsResponse>("/dashboard/trends", trendParams, signal),
    apiGet<CategoryBreakdownResponse>(
      "/expenses/breakdown",
      params,
      signal,
    ),
  ]);
  return { summary, trends, categories };
}

export interface ReportPageData {
  report: FinancialReportResponse;
  trends: MonthlyTrendsResponse;
  cashFlow: CashFlowResponse;
  savings: SavingsAnalysisResponse;
}

export async function getReportPageData(
  signal?: AbortSignal,
): Promise<ReportPageData> {
  const [report, trends, cashFlow, savings] = await Promise.all([
    apiGet<FinancialReportResponse>("/reports/summary", undefined, signal),
    apiGet<MonthlyTrendsResponse>(
      "/dashboard/trends",
      new URLSearchParams({ metric: "net_cash_flow" }),
      signal,
    ),
    apiGet<CashFlowResponse>("/dashboard/cash-flow", undefined, signal),
    apiGet<SavingsAnalysisResponse>("/dashboard/savings", undefined, signal),
  ]);
  return { report, trends, cashFlow, savings };
}

export function getBudgetOverview(
  signal?: AbortSignal,
): Promise<BudgetOverviewResponse> {
  return apiGet<BudgetOverviewResponse>("/budgets/overview", undefined, signal);
}
