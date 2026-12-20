export function LoadingSkeleton({ className = "" }: { className?: string }) {
  return <div aria-hidden="true" className={`skeleton ${className}`.trim()} />;
}

export function DashboardSkeleton() {
  return (
    <div aria-label="Loading dashboard" className="dashboard-loading" role="status">
      <div className="metric-grid">
        {Array.from({ length: 7 }, (_, index) => (
          <LoadingSkeleton className="metric-skeleton" key={index} />
        ))}
      </div>
      <div className="chart-grid chart-grid-two">
        <LoadingSkeleton className="chart-skeleton" />
        <LoadingSkeleton className="chart-skeleton" />
      </div>
      <span className="sr-only">Loading financial dashboard data</span>
    </div>
  );
}
