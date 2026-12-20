"use client";

import { useCallback } from "react";
import { ArrowUpFromLine, Hash, ReceiptText } from "lucide-react";
import ExpenseCard from "@/components/cards/ExpenseCard";
import MetricCard from "@/components/cards/MetricCard";
import ExpensePieChart from "@/components/charts/ExpensePieChart";
import MonthlyOverviewChart from "@/components/charts/MonthlyOverviewChart";
import TopCategoriesChart from "@/components/charts/TopCategoriesChart";
import PageHeader from "@/components/layout/PageHeader";
import RemoteTransactionTable from "@/components/tables/RemoteTransactionTable";
import ApiErrorState from "@/components/ui/ApiErrorState";
import { DashboardSkeleton } from "@/components/ui/LoadingSkeleton";
import { useApiResource } from "@/hooks/useApiResource";
import { getExpensePageData } from "@/services/dashboard";
import type { DashboardFilters } from "@/types/api";
import { formatCurrency } from "@/utils/format";

const expenseFilters: Partial<DashboardFilters> = { type: "expense" };

export default function ExpensesPage() {
  const load = useCallback(
    (signal: AbortSignal) => getExpensePageData(signal),
    [],
  );
  const result = useApiResource("expense-overview", load);

  if (result.isLoading) {
    return (
      <div className="page-stack">
        <PageHeader
          description="Track spending patterns, compare monthly outflows, and spot your highest categories."
          title="Expenses"
        />
        <DashboardSkeleton />
      </div>
    );
  }
  if (result.error || !result.data) {
    return (
      <div className="page-stack">
        <PageHeader
          description="Track spending patterns, compare monthly outflows, and spot your highest categories."
          title="Expenses"
        />
        <ApiErrorState onRetry={result.retry} />
      </div>
    );
  }

  const { summary, trends, categories } = result.data;
  return (
    <div className="page-stack">
      <PageHeader
        description="Track spending patterns, compare monthly outflows, and spot your highest categories."
        title="Expenses"
      />
      <div className="metric-grid metric-grid-three">
        <ExpenseCard
          amountCents={summary.total_expenses_cents}
          currency={summary.currency}
        />
        <MetricCard
          helper="across the available period"
          icon={ArrowUpFromLine}
          label="Average monthly expenses"
          trendTone="negative"
          value={formatCurrency(
            Number(summary.average_monthly_expenses_cents),
            summary.currency,
          )}
        />
        <MetricCard
          helper="completed transactions"
          icon={Hash}
          label="Expense transactions"
          value={String(summary.transaction_count)}
        />
      </div>
      <div className="chart-grid chart-grid-two">
        <MonthlyOverviewChart data={trends} />
        <ExpensePieChart data={categories} />
      </div>
      <div className="chart-grid chart-grid-two">
        <TopCategoriesChart
          currency={summary.currency}
          items={categories.items.slice(0, 5)}
        />
        <RemoteTransactionTable
          description="Latest expense activity belonging to your account."
          filters={expenseFilters}
          initialPageSize={6}
          showControls={false}
          title="Recent expenses"
        />
      </div>
      <p className="page-footnote">
        <ReceiptText aria-hidden="true" size={15} />
        Categories include housing, groceries, transportation, utilities, healthcare,
        education, entertainment, shopping, dining, insurance, and travel.
      </p>
    </div>
  );
}
