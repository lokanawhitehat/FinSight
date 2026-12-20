"use client";

import {
  ArrowDownToLine,
  ArrowLeftRight,
  CalendarDays,
  ChartNoAxesCombined,
  CircleDollarSign,
  TrendingUp,
} from "lucide-react";
import { useCallback, useState } from "react";
import BalanceCard from "@/components/cards/BalanceCard";
import ExpenseCard from "@/components/cards/ExpenseCard";
import IncomeCard from "@/components/cards/IncomeCard";
import MetricCard from "@/components/cards/MetricCard";
import SavingsCard from "@/components/cards/SavingsCard";
import BudgetChart from "@/components/charts/BudgetChart";
import CashFlowChart from "@/components/charts/CashFlowChart";
import ExpensePieChart from "@/components/charts/ExpensePieChart";
import IncomeSourceChart from "@/components/charts/IncomeSourceChart";
import MonthlyOverviewChart from "@/components/charts/MonthlyOverviewChart";
import SpendingTrend from "@/components/charts/SpendingTrend";
import TopCategoriesChart from "@/components/charts/TopCategoriesChart";
import DashboardFilters from "@/components/forms/DashboardFilters";
import PageHeader from "@/components/layout/PageHeader";
import Button from "@/components/ui/Button";
import EmptyState from "@/components/ui/EmptyState";
import { DashboardSkeleton } from "@/components/ui/LoadingSkeleton";
import { Card } from "@/components/ui/Card";
import TransactionTable from "@/components/tables/TransactionTable";
import {
  getDashboardAvailability,
  getDashboardData,
} from "@/services/dashboard";
import { useApiResource } from "@/hooks/useApiResource";
import {
  DEFAULT_DASHBOARD_FILTERS,
  type DashboardFilters as DashboardFilterValues,
} from "@/types/api";
import { formatCurrency } from "@/utils/format";

function monthOverMonthChange(values: number[]): string | null {
  if (values.length < 2) return null;
  const previous = values[values.length - 2];
  if (previous === 0) return null;
  return (((values[values.length - 1] - previous) / Math.abs(previous)) * 100).toFixed(1);
}

export default function DashboardScreen() {
  const loadAvailability = useCallback(
    (signal: AbortSignal) => getDashboardAvailability(signal),
    [],
  );
  const availability = useApiResource(
    "dashboard-availability",
    loadAvailability,
  );
  const [filterOverride, setFilterOverride] =
    useState<DashboardFilterValues | null>(null);
  const filters =
    filterOverride ??
    availability.data?.defaultFilters ??
    DEFAULT_DASHBOARD_FILTERS;
  const requestKey = JSON.stringify(filters);
  const loadDashboard = useCallback(
    (signal: AbortSignal) => getDashboardData(filters, signal),
    [filters],
  );
  const dashboard = useApiResource(
    requestKey,
    loadDashboard,
    availability.data !== null,
  );

  if (availability.isLoading || (!availability.data && !availability.error)) {
    return (
      <>
        <PageHeader
          description="A clear view of your finances, all in one place."
          title="Financial overview"
        />
        <DashboardSkeleton />
      </>
    );
  }

  if (availability.error) {
    return (
      <>
        <PageHeader
          description="A clear view of your finances, all in one place."
          title="Financial overview"
        />
        <Card className="dashboard-error" role="alert">
          <EmptyState
            description="The API could not identify the available transaction period. Check that the local FastAPI and PostgreSQL services are running."
            icon={ChartNoAxesCombined}
            title="Dashboard data unavailable"
          />
          <Button onClick={availability.retry} type="button">
            Retry
          </Button>
        </Card>
      </>
    );
  }

  const data = dashboard.data;
  if (dashboard.isLoading || (!data && !dashboard.error)) {
    return (
      <>
        <PageHeader
          description="A clear view of your finances, all in one place."
          title="Financial overview"
        />
        <DashboardSkeleton />
      </>
    );
  }

  if (dashboard.error || !data) {
    return (
      <>
        <PageHeader
          description="A clear view of your finances, all in one place."
          title="Financial overview"
        />
        <Card className="dashboard-error">
          <EmptyState
            description="The dashboard data could not be prepared. Please try again."
            icon={ChartNoAxesCombined}
            title="Dashboard unavailable"
          />
          <Button onClick={dashboard.retry} type="button">
            Try again
          </Button>
        </Card>
      </>
    );
  }

  const incomeTrend = monthOverMonthChange(
    data.trends.items.map((month) => month.income_cents),
  );
  const expenseTrend = monthOverMonthChange(
    data.trends.items.map((month) => month.expenses_cents),
  );
  const netTrend = monthOverMonthChange(
    data.trends.items.map((month) => month.net_cash_flow_cents),
  );

  return (
    <div className="dashboard-page">
      <PageHeader
        description="A clear view of your finances, all in one place."
        title="Financial overview"
      />
      <DashboardFilters
        availableEndDate={availability.data?.defaultFilters.endDate}
        availablePeriods={availability.data?.periods ?? []}
        filters={filters}
        onChange={setFilterOverride}
        onReset={() => setFilterOverride(null)}
        availableStartDate={availability.data?.defaultFilters.startDate}
      />

      <section aria-label="Key financial metrics">
        <div className="metric-grid">
          <IncomeCard
            amountCents={data.summary.total_income_cents}
            currency={data.summary.currency}
            trendPercent={incomeTrend}
          />
          <ExpenseCard
            amountCents={data.summary.total_expenses_cents}
            currency={data.summary.currency}
            trendPercent={expenseTrend}
          />
          <BalanceCard
            amountCents={data.summary.net_savings_cents}
            currency={data.summary.currency}
            trendPercent={netTrend}
          />
          <SavingsCard savingsRate={data.summary.savings_rate_percent} />
          <MetricCard
            helper="across selected period"
            icon={ArrowDownToLine}
            label="Avg. monthly income"
            value={formatCurrency(
              Number(data.summary.average_monthly_income_cents),
              data.summary.currency,
            )}
          />
          <MetricCard
            helper="across selected period"
            icon={CircleDollarSign}
            label="Avg. monthly expenses"
            trendTone="negative"
            value={formatCurrency(
              Number(data.summary.average_monthly_expenses_cents),
              data.summary.currency,
            )}
          />
          <MetricCard
            helper="matching transactions"
            icon={ArrowLeftRight}
            label="Transactions"
            value={new Intl.NumberFormat("en-US").format(
              data.summary.transaction_count,
            )}
          />
          <MetricCard
            helper="highest completed expense total"
            icon={ChartNoAxesCombined}
            label="Highest spending category"
            trendTone="neutral"
            value={data.summary.highest_spending_category ?? "No spending"}
          />
        </div>
      </section>

      <div className="chart-grid chart-grid-overview">
        <MonthlyOverviewChart data={data.trends} />
        <CashFlowChart data={data.cashFlow} />
      </div>
      <div className="chart-grid chart-grid-detail">
        <SpendingTrend data={data.savings} />
        <ExpensePieChart
          data={data.categories}
          title={
            data.categories.transaction_type === "income"
              ? "Income category mix"
              : "Expense categories"
          }
        />
      </div>
      <div className="chart-grid chart-grid-three">
        <IncomeSourceChart data={data.incomeSources} />
        <TopCategoriesChart
          currency={data.summary.currency}
          items={data.topCategories}
        />
        <BudgetChart data={data.budgetOverview} />
      </div>

      <TransactionTable
        description="The latest activity for the selected filters."
        emptyDescription="No transactions match the current dashboard filters."
        initialPageSize={6}
        showControls={false}
        title="Recent transactions"
        transactions={data.recentTransactions}
      />
      <div className="dashboard-footnote">
        <CalendarDays aria-hidden="true" size={15} />
        <span>
          {data.report.period_start
            ? "Showing activity for the selected period / "
            : "No activity for the selected period / "}
          {data.summary.transaction_count} transactions
        </span>
        <TrendingUp aria-hidden="true" size={15} />
        <span>
          Highest expense:{" "}
          {data.summary.highest_spending_category ?? "No spending recorded"}
        </span>
      </div>
    </div>
  );
}
