import { ArrowUpFromLine } from "lucide-react";
import MetricCard from "@/components/cards/MetricCard";
import { formatCurrency } from "@/utils/format";

export default function ExpenseCard({
  amountCents,
  currency,
  trendPercent,
}: {
  amountCents: number;
  currency: string;
  trendPercent?: string | null;
}) {
  return (
    <MetricCard
      helper="vs. previous month"
      icon={ArrowUpFromLine}
      label="Total expenses"
      trendPercent={trendPercent}
      trendTone="negative"
      value={formatCurrency(amountCents, currency)}
    />
  );
}
