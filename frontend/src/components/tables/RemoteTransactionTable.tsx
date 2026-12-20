"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { useApiResource } from "@/hooks/useApiResource";
import { getTransactionPage, type TransactionPageQuery } from "@/services/transactions";
import type { DashboardFilters } from "@/types/api";
import type { TransactionResponse } from "@/types/api";
import Button from "@/components/ui/Button";
import EmptyState from "@/components/ui/EmptyState";
import { Card } from "@/components/ui/Card";
import TransactionTable, {
  type TransactionTableSortKey,
} from "@/components/tables/TransactionTable";

export default function RemoteTransactionTable({
  filters,
  title,
  description,
  initialPageSize = 10,
  showControls = true,
  emptyDescription,
  onViewTransaction,
  onEditTransaction,
  onDeleteTransaction,
}: {
  filters: Partial<DashboardFilters>;
  title: string;
  description: string;
  initialPageSize?: number;
  showControls?: boolean;
  emptyDescription?: string;
  onViewTransaction?: (transaction: TransactionResponse) => void;
  onEditTransaction?: (transaction: TransactionResponse) => void;
  onDeleteTransaction?: (transaction: TransactionResponse) => void;
}) {
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(initialPageSize);
  const [search, setSearch] = useState("");
  const [debouncedSearch, setDebouncedSearch] = useState("");
  const [sortBy, setSortBy] =
    useState<TransactionTableSortKey>("transaction_date");
  const [sortOrder, setSortOrder] = useState<"asc" | "desc">("desc");
  const request = useMemo(
    () =>
      ({
        filters,
        page,
        pageSize,
        search: debouncedSearch,
        sortBy,
        sortOrder,
      }) satisfies TransactionPageQuery,
    [debouncedSearch, filters, page, pageSize, sortBy, sortOrder],
  );
  const requestKey = JSON.stringify(request);
  const load = useCallback(
    (signal: AbortSignal) => getTransactionPage(request, signal),
    [request],
  );
  const result = useApiResource(requestKey, load);

  useEffect(() => {
    const timer = window.setTimeout(
      () => setDebouncedSearch(search),
      250,
    );
    return () => window.clearTimeout(timer);
  }, [search]);

  function updateSearch(value: string) {
    setSearch(value);
    setPage(1);
  }

  function updateSort(key: TransactionTableSortKey) {
    if (sortBy === key) {
      setSortOrder((current) => (current === "asc" ? "desc" : "asc"));
    } else {
      setSortBy(key);
      setSortOrder(key === "transaction_date" ? "desc" : "asc");
    }
    setPage(1);
  }

  if (result.error) {
    return (
      <Card className="dashboard-error" role="alert">
        <EmptyState
          description="Transaction records could not be loaded from the local FinSight API."
          title="Transactions unavailable"
        />
        <Button onClick={result.retry} type="button">
          Retry
        </Button>
      </Card>
    );
  }

  const data = result.data;
  return (
    <TransactionTable
      description={description}
      emptyDescription={emptyDescription}
      remote={{
        page,
        pageSize,
        totalItems: data?.total_items ?? 0,
        totalPages: data?.total_pages ?? 0,
        search,
        sortBy,
        sortOrder,
        isLoading: result.isLoading,
        onPageChange: setPage,
        onPageSizeChange: (size) => {
          setPageSize(size);
          setPage(1);
        },
        onSearchChange: updateSearch,
        onSortChange: updateSort,
      }}
      showControls={showControls}
      title={title}
      transactions={data?.items ?? []}
      onViewTransaction={onViewTransaction}
      onEditTransaction={onEditTransaction}
      onDeleteTransaction={onDeleteTransaction}
    />
  );
}
