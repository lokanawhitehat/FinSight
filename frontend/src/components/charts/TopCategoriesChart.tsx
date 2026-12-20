"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { CategoryBreakdownItem } from "@/types/api";
import ChartPanel from "@/components/charts/ChartPanel";
import EmptyState from "@/components/ui/EmptyState";
import { formatCompactCurrency, formatCurrency } from "@/utils/format";

export default function TopCategoriesChart({
  items,
  currency,
}: {
  items: CategoryBreakdownItem[];
  currency: string;
}) {
  return (
    <ChartPanel
      description="Categories with the highest completed expense totals."
      title="Top spending categories"
    >
      {items.length === 0 ? (
        <EmptyState
          description="Spending categories will appear when expenses are available."
          title="No spending data"
        />
      ) : (
        <figure
          aria-label="Top spending categories horizontal bar chart"
          className="chart-canvas chart-canvas-horizontal"
          role="img"
        >
          <figcaption className="sr-only">
            {items
              .map(
                (item) =>
                  `${item.category}: ${formatCurrency(item.amount_cents, currency)}`,
              )
              .join(". ")}
          </figcaption>
          <ResponsiveContainer height="100%" width="100%">
            <BarChart
              accessibilityLayer
              data={items}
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
                  formatCompactCurrency(value, currency)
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
                formatter={(value) => [
                  formatCurrency(Number(value), currency),
                  "Expenses",
                ]}
              />
              <Bar
                dataKey="amount_cents"
                fill="var(--primary)"
                name="Expenses"
                radius={[0, 5, 5, 0]}
              />
            </BarChart>
          </ResponsiveContainer>
        </figure>
      )}
    </ChartPanel>
  );
}
