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
import type { BudgetOverviewResponse } from "@/types/api";
import ChartPanel from "@/components/charts/ChartPanel";
import EmptyState from "@/components/ui/EmptyState";
import { formatCompactCurrency, formatCurrency } from "@/utils/format";

export default function BudgetChart({
  data,
}: {
  data: BudgetOverviewResponse;
}) {
  return (
    <ChartPanel
      description="Persisted monthly budgets compared with actual spending."
      title="Budget utilization"
    >
      {data.items.length === 0 ? (
        <EmptyState
          description="No budget records are configured. Utilization will appear here when budgets are available."
          title="No budgets to display"
        />
      ) : (
        <figure
          aria-label="Budget amounts and actual spending grouped bar chart"
          className="chart-canvas chart-canvas-horizontal"
          role="img"
        >
          <figcaption className="sr-only">
            Budgeted and spent amounts for {data.period_start}.
          </figcaption>
          <ResponsiveContainer height="100%" width="100%">
            <BarChart
              accessibilityLayer
              data={data.items}
              layout="vertical"
              margin={{ top: 8, right: 14, left: 8, bottom: 8 }}
            >
              <CartesianGrid
                stroke="var(--chart-grid)"
                strokeDasharray="3 5"
                horizontal={false}
              />
              <XAxis
                axisLine={false}
                tickFormatter={(value: number) =>
                  formatCompactCurrency(value, data.currency)
                }
                tick={{ fill: "var(--chart-axis)", fontSize: 10 }}
                tickLine={false}
                type="number"
              />
              <YAxis
                axisLine={false}
                dataKey="category"
                tick={{ fill: "var(--chart-axis)", fontSize: 10 }}
                tickLine={false}
                type="category"
                width={92}
              />
              <Tooltip
                contentStyle={{
                  background: "var(--surface)",
                  border: "1px solid var(--border)",
                  borderRadius: 10,
                  color: "var(--text)",
                }}
                formatter={(value, name) => [
                  formatCurrency(Number(value), data.currency),
                  String(name),
                ]}
              />
              <Legend />
              <Bar
                dataKey="budget_cents"
                fill="var(--primary)"
                name="Budget"
                radius={[0, 5, 5, 0]}
              />
              <Bar
                dataKey="spent_cents"
                fill="var(--emerald)"
                name="Spent"
                radius={[0, 5, 5, 0]}
              />
            </BarChart>
          </ResponsiveContainer>
        </figure>
      )}
    </ChartPanel>
  );
}
