"use client";

import { useCallback } from "react";
import { CalendarDays, ChartNoAxesCombined, FileText } from "lucide-react";
import BalanceCard from "@/components/cards/BalanceCard";
import ExpenseCard from "@/components/cards/ExpenseCard";
import IncomeCard from "@/components/cards/IncomeCard";
import CashFlowChart from "@/components/charts/CashFlowChart";
import MonthlyOverviewChart from "@/components/charts/MonthlyOverviewChart";
import SpendingTrend from "@/components/charts/SpendingTrend";
import PageHeader from "@/components/layout/PageHeader";
import { Card, CardHeading } from "@/components/ui/Card";
import ApiErrorState from "@/components/ui/ApiErrorState";
import { DashboardSkeleton } from "@/components/ui/LoadingSkeleton";
import { useApiResource } from "@/hooks/useApiResource";
import { getReportPageData } from "@/services/dashboard";
import { formatDate } from "@/utils/format";

export default function ReportsPage() {
  const load = useCallback(
    (signal: AbortSignal) => getReportPageData(signal),
    [],
  );
  const result = useApiResource("financial-report", load);

  if (result.isLoading) {
    return (
      <div className="page-stack">
        <PageHeader
          description="A consolidated view of cash flow and financial performance."
          title="Reports"
        />
        <DashboardSkeleton />
      </div>
    );
  }
  if (result.error || !result.data) {
    return (
      <div className="page-stack">
        <PageHeader
          description="A consolidated view of cash flow and financial performance."
          title="Reports"
        />
        <ApiErrorState onRetry={result.retry} />
      </div>
    );
  }

  const { report, trends, savings, cashFlow } = result.data;
  const reportDate = new Date(report.generated_at);
  return (
    <div className="page-stack">
      <PageHeader
        description="A consolidated view of cash flow and financial performance."
        title="Reports"
        action={
          <span className="report-date">
            <CalendarDays aria-hidden="true" size={16} />
            {report.period_start && report.period_end
              ? `${formatDate(report.period_start)} – ${formatDate(report.period_end)}`
              : "No transaction period"}
          </span>
        }
      />
      <div className="metric-grid metric-grid-three">
        <IncomeCard
          amountCents={report.total_income_cents}
          currency={report.currency}
        />
        <ExpenseCard
          amountCents={report.total_expenses_cents}
          currency={report.currency}
        />
        <BalanceCard
          amountCents={report.net_savings_cents}
          currency={report.currency}
        />
      </div>
      <div className="chart-grid chart-grid-two">
        <MonthlyOverviewChart data={trends} />
        <SpendingTrend data={savings} />
      </div>
      <CashFlowChart data={cashFlow} />
      <Card className="report-summary-card">
        <CardHeading
          description="Calculated from completed transactions in PostgreSQL."
          title="Report summary"
        />
        <div className="report-summary-grid">
          <div className="report-icon-wrap">
            <FileText aria-hidden="true" size={20} />
          </div>
          <div>
            <strong>Financial overview</strong>
            <p>
              {report.transaction_count.toLocaleString("en-US")} completed
              transactions from{" "}
              {report.period_start ? formatDate(report.period_start) : "—"}
              {" to "}
              {report.period_end ? formatDate(report.period_end) : "—"}.
            </p>
          </div>
          <div className="report-generated">
            <span>Generated</span>
            <strong>{reportDate.toLocaleDateString("en-US")}</strong>
          </div>
        </div>
        <p className="page-footnote">
          <ChartNoAxesCombined aria-hidden="true" size={15} />
          All report metrics are retrieved from the versioned FinSight API.
        </p>
      </Card>
    </div>
  );
}
