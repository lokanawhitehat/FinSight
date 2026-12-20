import { PiggyBank } from "lucide-react";
import MetricCard from "@/components/cards/MetricCard";
import { formatPercent } from "@/utils/format";

export default function SavingsCard({
  savingsRate,
  trendPercent,
}: {
  savingsRate: string | null;
  trendPercent?: string | null;
}) {
  return (
    <MetricCard
      helper="savings rate"
      icon={PiggyBank}
      label="Savings rate"
      trendPercent={trendPercent}
      value={formatPercent(savingsRate)}
    />
  );
}
