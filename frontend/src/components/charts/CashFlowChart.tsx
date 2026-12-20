"use client";

import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { CashFlowResponse } from "@/types/api";
import ChartPanel from "@/components/charts/ChartPanel";
import EmptyState from "@/components/ui/EmptyState";
import { formatCompactCurrency, formatCurrency, formatMonth } from "@/utils/format";

export default function CashFlowChart({
  data,
}: {
  data: CashFlowResponse;
}) {
  return (
    <ChartPanel
      description="Monthly net movement and cumulative savings."
      title="Cash flow"
    >
      {data.items.length === 0 ? (
        <EmptyState
          description="Cash flow will appear when transactions are available for this period."
          title="No cash flow data"
        />
      ) : (
        <figure
          aria-label="Cash flow line chart showing monthly and cumulative net cash flow"
          className="chart-canvas"
          role="img"
        >
          <figcaption className="sr-only">
            Monthly net cash flow and cumulative net cash flow in {data.currency}.
          </figcaption>
          <ResponsiveContainer height="100%" width="100%">
            <LineChart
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
                  String(name).includes("cumulative") ? "Cumulative" : "Monthly net",
                ]}
              />
              <Legend />
              <Line
                dataKey="net_cash_flow_cents"
                dot={false}
                name="Monthly net"
                stroke="var(--primary)"
                strokeWidth={2.5}
                type="monotone"
              />
              <Line
                dataKey="cumulative_net_cash_flow_cents"
                dot={false}
                name="Cumulative"
                stroke="var(--emerald)"
                strokeWidth={2.5}
                type="monotone"
              />
            </LineChart>
          </ResponsiveContainer>
        </figure>
      )}
    </ChartPanel>
  );
}
