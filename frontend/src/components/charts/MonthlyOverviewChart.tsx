"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { MonthlyTrendsResponse } from "@/types/api";
import ChartPanel from "@/components/charts/ChartPanel";
import EmptyState from "@/components/ui/EmptyState";
import { formatCompactCurrency, formatCurrency, formatMonth } from "@/utils/format";

export default function MonthlyOverviewChart({
  data,
}: {
  data: MonthlyTrendsResponse;
}) {
  return (
    <ChartPanel
      description="Completed income compared with expenses by month."
      title="Income vs. expenses"
    >
      {data.items.length === 0 ? (
        <EmptyState
          description="Monthly activity will appear when transactions are available."
          title="No monthly activity"
        />
      ) : (
        <figure
          aria-label="Monthly income and expenses grouped bar chart"
          className="chart-canvas"
          role="img"
        >
          <figcaption className="sr-only">
            Monthly income and expense totals in {data.currency}.
          </figcaption>
          <ResponsiveContainer height="100%" width="100%">
            <BarChart
              accessibilityLayer
              data={data.items.map((item) => ({
                ...item,
                month_label: formatMonth(item.month),
              }))}
              margin={{ top: 12, right: 12, left: 0, bottom: 4 }}
            >
              <CartesianGrid
                stroke="var(--chart-grid)"
                strokeDasharray="3 5"
                vertical={false}
              />
              <XAxis
                axisLine={false}
                dataKey="month_label"
                tick={{ fill: "var(--chart-axis)", fontSize: 11 }}
                tickLine={false}
              />
              <YAxis
                axisLine={false}
                tickFormatter={(value: number) =>
                  formatCompactCurrency(value, data.currency)
                }
                tick={{ fill: "var(--chart-axis)", fontSize: 11 }}
                tickLine={false}
                width={64}
              />
              <Tooltip
                contentStyle={{
                  background: "var(--surface)",
                  border: "1px solid var(--border)",
                  borderRadius: 10,
                  color: "var(--text)",
                  boxShadow: "0 8px 24px rgba(15, 23, 42, .12)",
                }}
                formatter={(value, name) => [
                  formatCurrency(Number(value), data.currency),
                  String(name),
                ]}
              />
              <Legend />
              <Bar
                dataKey="income_cents"
                fill="var(--primary)"
                name="Income"
                radius={[4, 4, 0, 0]}
              />
              <Bar
                dataKey="expenses_cents"
                fill="var(--emerald)"
                name="Expenses"
                radius={[4, 4, 0, 0]}
              />
            </BarChart>
          </ResponsiveContainer>
        </figure>
      )}
    </ChartPanel>
  );
}
