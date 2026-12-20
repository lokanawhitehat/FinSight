"use client";

import {
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
} from "recharts";
import type { CategoryBreakdownResponse } from "@/types/api";
import ChartPanel from "@/components/charts/ChartPanel";
import { chartColors } from "@/components/charts/chart-colors";
import EmptyState from "@/components/ui/EmptyState";
import { formatCurrency } from "@/utils/format";

export default function IncomeSourceChart({
  data,
}: {
  data: CategoryBreakdownResponse;
}) {
  return (
    <ChartPanel
      description="Completed income grouped by source."
      title="Income sources"
    >
      {data.items.length === 0 ? (
        <EmptyState
          description="Income sources will appear when income is available."
          title="No income data"
        />
      ) : (
        <figure
          aria-label="Income sources doughnut chart"
          className="chart-canvas chart-canvas-donut"
          role="img"
        >
          <figcaption className="sr-only">
            {data.items
              .map(
                (item) =>
                  `${item.category}: ${formatCurrency(item.amount_cents, data.currency)}`,
              )
              .join(". ")}
          </figcaption>
          <ResponsiveContainer height="100%" width="100%">
            <PieChart accessibilityLayer>
              <Pie
                cx="50%"
                cy="47%"
                data={data.items}
                dataKey="amount_cents"
                innerRadius="57%"
                nameKey="category"
                outerRadius="80%"
                paddingAngle={2}
                stroke="var(--surface)"
                strokeWidth={3}
              >
                {data.items.map((item, index) => (
                  <Cell
                    fill={chartColors[index % chartColors.length]}
                    key={item.category}
                  />
                ))}
              </Pie>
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
              <Legend
                align="center"
                iconType="circle"
                layout="horizontal"
                verticalAlign="bottom"
                wrapperStyle={{ fontSize: 11, color: "var(--muted)" }}
              />
            </PieChart>
          </ResponsiveContainer>
        </figure>
      )}
    </ChartPanel>
  );
}
