"use client";

import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { SavingsAnalysisResponse } from "@/types/api";
import ChartPanel from "@/components/charts/ChartPanel";
import EmptyState from "@/components/ui/EmptyState";
import { formatCompactCurrency, formatCurrency, formatMonth } from "@/utils/format";

export default function SpendingTrend({
  data,
}: {
  data: SavingsAnalysisResponse;
}) {
  return (
    <ChartPanel
      description="Monthly income less expenses, shown in cents."
      title="Monthly savings trend"
    >
      {data.items.length === 0 ? (
        <EmptyState
          description="Savings trends will appear when transactions are available."
          title="No savings data"
        />
      ) : (
        <figure
          aria-label="Monthly savings area chart"
          className="chart-canvas"
          role="img"
        >
          <figcaption className="sr-only">
            Monthly savings totals in {data.currency}.
          </figcaption>
          <ResponsiveContainer height="100%" width="100%">
            <AreaChart
              accessibilityLayer
              data={data.items.map((item) => ({
                ...item,
                month_label: formatMonth(item.month),
              }))}
              margin={{ top: 12, right: 12, left: 0, bottom: 4 }}
            >
              <defs>
                <linearGradient id="savingsFill" x1="0" x2="0" y1="0" y2="1">
                  <stop
                    offset="0%"
                    stopColor="var(--emerald)"
                    stopOpacity={0.22}
                  />
                  <stop
                    offset="100%"
                    stopColor="var(--emerald)"
                    stopOpacity={0.01}
                  />
                </linearGradient>
              </defs>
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
                formatter={(value) => [
                  formatCurrency(Number(value), data.currency),
                  "Savings",
                ]}
              />
              <Area
                dataKey="savings_cents"
                fill="url(#savingsFill)"
                name="Savings"
                stroke="var(--emerald)"
                strokeWidth={2.5}
                type="monotone"
              />
            </AreaChart>
          </ResponsiveContainer>
        </figure>
      )}
    </ChartPanel>
  );
}
