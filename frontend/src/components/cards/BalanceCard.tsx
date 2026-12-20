import { Wallet } from "lucide-react";
import MetricCard from "@/components/cards/MetricCard";
import { formatCurrency } from "@/utils/format";

export default function BalanceCard({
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
      icon={Wallet}
      label="Net savings"
      trendPercent={trendPercent}
      trendTone={amountCents >= 0 ? "positive" : "negative"}
      value={formatCurrency(amountCents, currency)}
    />
  );
}
