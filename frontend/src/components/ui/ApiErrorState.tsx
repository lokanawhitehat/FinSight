import { ChartNoAxesCombined } from "lucide-react";
import Button from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import EmptyState from "@/components/ui/EmptyState";

export default function ApiErrorState({
  title = "Financial data unavailable",
  description = "The local FinSight API could not load this data. Check that FastAPI and PostgreSQL are running.",
  onRetry,
}: {
  title?: string;
  description?: string;
  onRetry: () => void;
}) {
  return (
    <Card className="dashboard-error" role="alert">
      <EmptyState
        description={description}
        icon={ChartNoAxesCombined}
        title={title}
      />
      <Button onClick={onRetry} type="button">
        Retry
      </Button>
    </Card>
  );
}
