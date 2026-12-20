import {
  ArrowDownRight,
  ArrowUpRight,
  Minus,
  type LucideIcon,
} from "lucide-react";

export default function MetricCard({
  label,
  value,
  helper,
  icon: Icon,
  trendPercent,
  trendTone = "positive",
}: {
  label: string;
  value: string;
  helper: string;
  icon: LucideIcon;
  trendPercent?: string | null;
  trendTone?: "positive" | "negative" | "neutral";
}) {
  const parsedTrend = trendPercent === null || trendPercent === undefined
    ? null
    : Number(trendPercent);
  const trendIcon =
    parsedTrend === null || !Number.isFinite(parsedTrend)
      ? Minus
      : parsedTrend >= 0
        ? ArrowUpRight
        : ArrowDownRight;
  const TrendIcon = trendIcon;
  const resolvedTrendTone =
    parsedTrend === null || trendTone === "neutral"
      ? "neutral"
      : parsedTrend >= 0
        ? trendTone
        : trendTone === "positive"
          ? "negative"
          : "positive";

  return (
    <article className="metric-card surface-card">
      <div className="metric-card-top">
        <span className="metric-label">{label}</span>
        <span aria-hidden="true" className="metric-icon">
          <Icon size={18} strokeWidth={1.9} />
        </span>
      </div>
      <strong className="metric-value">{value}</strong>
      <div className="metric-foot">
        {parsedTrend === null || !Number.isFinite(parsedTrend) ? (
          <span className="metric-trend metric-trend-neutral">
            <TrendIcon aria-hidden="true" size={15} />
            {helper}
          </span>
        ) : (
          <span className={`metric-trend metric-trend-${resolvedTrendTone}`}>
            <TrendIcon aria-hidden="true" size={15} />
            {Math.abs(parsedTrend).toFixed(1)}%
          </span>
        )}
        {parsedTrend !== null && Number.isFinite(parsedTrend) ? (
          <span className="metric-helper">{helper}</span>
        ) : null}
      </div>
    </article>
  );
}
