import { ArrowDownToLine } from "lucide-react";
import MetricCard from "@/components/cards/MetricCard";
import { formatCurrency } from "@/utils/format";

export default function IncomeCard({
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
      icon={ArrowDownToLine}
      label="Total income"
      trendPercent={trendPercent}
      value={formatCurrency(amountCents, currency)}
    />
  );
}
