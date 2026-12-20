export type TransactionType = "income" | "expense";
export type TransactionStatus = "completed" | "pending" | "reversed";
export type TrendMetric = "income" | "expenses" | "net_cash_flow";

export const INCOME_CATEGORIES = [
  "Salary",
  "Freelance Income",
  "Investments",
  "Rental Income",
  "Other Income",
] as const;

export const EXPENSE_CATEGORIES = [
  "Housing",
  "Groceries",
  "Transportation",
  "Utilities",
  "Healthcare",
  "Education",
  "Entertainment",
  "Shopping",
  "Dining",
  "Insurance",
  "Travel",
] as const;

export const TRANSACTION_CATEGORIES = [
  ...INCOME_CATEGORIES,
  ...EXPENSE_CATEGORIES,
] as const;

export type IncomeCategory = (typeof INCOME_CATEGORIES)[number];
export type ExpenseCategory = (typeof EXPENSE_CATEGORIES)[number];

export type TransactionCategory = IncomeCategory | ExpenseCategory;
export type CategoryFilter = TransactionCategory | "All";

export interface FinancialSummaryResponse {
  currency: string;
  total_income_cents: number;
  total_expenses_cents: number;
  net_savings_cents: number;
  savings_rate_percent: string | null;
  average_monthly_income_cents: string;
  average_monthly_expenses_cents: string;
  transaction_count: number;
  highest_spending_category: string | null;
}

export interface FinancialReportResponse extends FinancialSummaryResponse {
  generated_at: string;
  period_start: string | null;
  period_end: string | null;
}

export interface MonthlyFinancialTrend {
  month: string;
  income_cents: number;
  expenses_cents: number;
  net_cash_flow_cents: number;
  growth_percent: string | null;
}

export interface MonthlyTrendsResponse {
  currency: string;
  metric: TrendMetric;
  items: MonthlyFinancialTrend[];
}

export interface CategoryBreakdownItem {
  category: string;
  amount_cents: number;
  share_percent: string | null;
}

export interface CategoryBreakdownResponse {
  currency: string;
  transaction_type: TransactionType;
  total_cents: number;
  items: CategoryBreakdownItem[];
}

export interface MonthlyCashFlow {
  month: string;
  income_cents: number;
  expenses_cents: number;
  net_cash_flow_cents: number;
  cumulative_net_cash_flow_cents: number;
}

export interface CashFlowResponse {
  currency: string;
  net_cash_flow_cents: number;
  items: MonthlyCashFlow[];
}

export interface MonthlySavings {
  month: string;
  income_cents: number;
  expenses_cents: number;
  savings_cents: number;
  savings_rate_percent: string | null;
}

export interface SavingsAnalysisResponse {
  currency: string;
  total_savings_cents: number;
  savings_rate_percent: string | null;
  items: MonthlySavings[];
}

export interface TransactionResponse {
  transaction_id: string;
  transaction_date: string;
  transaction_type: TransactionType;
  category: TransactionCategory;
  subcategory: string;
  description: string;
  amount_cents: number;
  payment_method: string;
  currency: string;
  transaction_status: TransactionStatus;
}

export interface TransactionListResponse {
  items: TransactionResponse[];
  page: number;
  page_size: number;
  total_items: number;
  total_pages: number;
}

export interface TransactionWrite {
  transaction_date: string;
  transaction_type: TransactionType;
  category: TransactionCategory;
  subcategory: string;
  description: string;
  amount_cents: number;
  payment_method: string;
  currency: string;
  transaction_status: TransactionStatus;
}

export interface BudgetResponse {
  budget_id: number;
  category: ExpenseCategory;
  amount_cents: number;
  period_start: string;
}

export interface BudgetListResponse {
  items: BudgetResponse[];
}

export interface BudgetUtilizationItem {
  category: string;
  budget_cents: number;
  spent_cents: number;
  remaining_cents: number;
  is_overspent: boolean;
  utilization_percent: string | null;
}

export interface BudgetOverviewResponse {
  period_start: string;
  currency: string;
  total_budget_cents: number;
  total_spent_cents: number;
  items: BudgetUtilizationItem[];
}

export interface ApiErrorResponse {
  error: {
    code: string;
    message: string;
    request_id?: string;
    details?: Array<{
      field: string;
      message: string;
      code: string;
    }>;
  };
}

export interface ApiHealthResponse {
  status: "ok";
  service: string;
}

export interface DatabaseHealthResponse {
  status: "ok";
  database: string;
  server_version: string;
}

export interface DashboardFilters {
  startDate: string;
  endDate: string;
  month: number | "all";
  year: number | "all";
  type: TransactionType | "all";
  category: CategoryFilter;
}

export const DEFAULT_DASHBOARD_FILTERS: DashboardFilters = {
  startDate: "",
  endDate: "",
  month: "all",
  year: "all",
  type: "all",
  category: "All",
};
