import type { ReactNode } from "react";
import { Card, CardHeading } from "@/components/ui/Card";

export default function ChartPanel({
  title,
  description,
  children,
  className = "",
}: {
  title: string;
  description: string;
  children: ReactNode;
  className?: string;
}) {
  return (
    <Card className={`chart-panel ${className}`.trim()}>
      <CardHeading description={description} title={title} />
      {children}
    </Card>
  );
}
