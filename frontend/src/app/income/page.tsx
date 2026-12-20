"use client";

import { useCallback } from "react";
import { ArrowDownToLine, BriefcaseBusiness, Hash } from "lucide-react";
import IncomeCard from "@/components/cards/IncomeCard";
import MetricCard from "@/components/cards/MetricCard";
import IncomeSourceChart from "@/components/charts/IncomeSourceChart";
import MonthlyOverviewChart from "@/components/charts/MonthlyOverviewChart";
import PageHeader from "@/components/layout/PageHeader";
import RemoteTransactionTable from "@/components/tables/RemoteTransactionTable";
import ApiErrorState from "@/components/ui/ApiErrorState";
import { DashboardSkeleton } from "@/components/ui/LoadingSkeleton";
import { useApiResource } from "@/hooks/useApiResource";
import { getIncomePageData } from "@/services/dashboard";
import type { DashboardFilters } from "@/types/api";
import { formatCurrency } from "@/utils/format";

const incomeFilters: Partial<DashboardFilters> = { type: "income" };

export default function IncomePage() {
  const load = useCallback(
    (signal: AbortSignal) => getIncomePageData(signal),
    [],
  );
  const result = useApiResource("income-overview", load);

  if (result.isLoading) {
    return (
      <div className="page-stack">
        <PageHeader
          description="Understand where your money comes from and how income changes over time."
          title="Income"
        />
        <DashboardSkeleton />
      </div>
    );
  }
  if (result.error || !result.data) {
    return (
      <div className="page-stack">
        <PageHeader
          description="Understand where your money comes from and how income changes over time."
          title="Income"
        />
        <ApiErrorState onRetry={result.retry} />
      </div>
    );
  }

  const { summary, trends, incomeSources } = result.data;
  return (
    <div className="page-stack">
      <PageHeader
        description="Understand where your money comes from and how income changes over time."
        title="Income"
      />
      <div className="metric-grid metric-grid-three">
        <IncomeCard
          amountCents={summary.total_income_cents}
          currency={summary.currency}
        />
        <MetricCard
          helper="across the available period"
          icon={ArrowDownToLine}
          label="Average monthly income"
          value={formatCurrency(
            Number(summary.average_monthly_income_cents),
            summary.currency,
          )}
        />
        <MetricCard
          helper="completed transactions"
          icon={Hash}
          label="Income transactions"
          value={String(summary.transaction_count)}
        />
      </div>
      <div className="chart-grid chart-grid-two">
        <MonthlyOverviewChart data={trends} />
        <IncomeSourceChart data={incomeSources} />
      </div>
      <RemoteTransactionTable
        description="Income transactions belonging to your account."
        filters={incomeFilters}
        title="Income activity"
      />
      <p className="page-footnote">
        <BriefcaseBusiness aria-hidden="true" size={15} />
        Income breakdowns include salary, freelance income, investments, rental income,
        and other income.
      </p>
    </div>
  );
}
