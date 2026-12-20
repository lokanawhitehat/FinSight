"use client";

import {
  ChevronLeft,
  ChevronRight,
  Eye,
  Pencil,
  Search,
  Trash2,
} from "lucide-react";
import { useMemo, useState } from "react";
import type { TransactionResponse } from "@/types/api";
import { formatCurrency, formatDate } from "@/utils/format";
import Badge from "@/components/ui/Badge";
import EmptyState from "@/components/ui/EmptyState";

export type TransactionTableSortKey =
  | "transaction_date"
  | "category"
  | "amount_cents";

export interface RemoteTransactionControls {
  page: number;
  pageSize: number;
  totalItems: number;
  totalPages: number;
  search: string;
  sortBy: TransactionTableSortKey;
  sortOrder: "asc" | "desc";
  isLoading: boolean;
  onPageChange: (page: number) => void;
  onPageSizeChange: (pageSize: number) => void;
  onSearchChange: (search: string) => void;
  onSortChange: (sortBy: TransactionTableSortKey) => void;
}

export default function TransactionTable({
  transactions,
  showControls = true,
  initialPageSize = 10,
  title,
  description,
  emptyTitle = "No transactions found",
  emptyDescription = "Try adjusting your filters or search for a different transaction.",
  remote,
  onViewTransaction,
  onEditTransaction,
  onDeleteTransaction,
}: {
  transactions: TransactionResponse[];
  showControls?: boolean;
  initialPageSize?: number;
  title?: string;
  description?: string;
  emptyTitle?: string;
  emptyDescription?: string;
  remote?: RemoteTransactionControls;
  onViewTransaction?: (transaction: TransactionResponse) => void;
  onEditTransaction?: (transaction: TransactionResponse) => void;
  onDeleteTransaction?: (transaction: TransactionResponse) => void;
}) {
  const [search, setSearch] = useState("");
  const [sortKey, setSortKey] =
    useState<TransactionTableSortKey>("transaction_date");
  const [sortOrder, setSortOrder] = useState<"asc" | "desc">("desc");
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(initialPageSize);

  const filteredTransactions = useMemo(() => {
    if (remote) return transactions;
    const query = search.trim().toLocaleLowerCase();
    const filtered = transactions.filter((transaction) => {
      if (!query) return true;
      return [
        transaction.transaction_id,
        transaction.description,
        transaction.category,
        transaction.subcategory,
        transaction.payment_method,
      ].some((value) => value.toLocaleLowerCase().includes(query));
    });

    return filtered.sort((left, right) => {
      const primary =
        sortKey === "amount_cents"
          ? left.amount_cents - right.amount_cents
          : left[sortKey].localeCompare(right[sortKey]);
      const ordered = sortOrder === "asc" ? primary : -primary;
      return ordered || left.transaction_id.localeCompare(right.transaction_id);
    });
  }, [remote, search, sortKey, sortOrder, transactions]);

  const activeSortKey = remote?.sortBy ?? sortKey;
  const activeSortOrder = remote?.sortOrder ?? sortOrder;
  const activeSearch = remote?.search ?? search;
  const activePage = remote?.page ?? page;
  const activePageSize = remote?.pageSize ?? pageSize;
  const totalItems = remote?.totalItems ?? filteredTransactions.length;
  const totalPages =
    remote?.totalPages ?? Math.ceil(totalItems / activePageSize);
  const safePage = Math.max(1, Math.min(activePage, totalPages || 1));
  const visibleTransactions = remote
    ? transactions
    : filteredTransactions.slice(
        (safePage - 1) * activePageSize,
        safePage * activePageSize,
      );
  const showActions = Boolean(
    onViewTransaction || onEditTransaction || onDeleteTransaction,
  );

  function changeSort(key: TransactionTableSortKey) {
    if (remote) {
      remote.onSortChange(key);
      return;
    }
    if (activeSortKey === key) {
      setSortOrder((current) => (current === "asc" ? "desc" : "asc"));
    } else {
      setSortKey(key);
      setSortOrder(key === "transaction_date" ? "desc" : "asc");
    }
    setPage(1);
  }

  function sortLabel(key: TransactionTableSortKey, label: string) {
    if (activeSortKey !== key) return label;
    return `${label}, sorted ${activeSortOrder === "asc" ? "ascending" : "descending"}`;
  }

  return (
    <section
      aria-label={title ?? "Transactions"}
      className="transaction-table-card surface-card"
      aria-busy={remote?.isLoading ?? false}
    >
      {(title || description) && (
        <div className="table-card-heading">
          <div>
            {title ? <h3>{title}</h3> : null}
            {description ? <p>{description}</p> : null}
          </div>
          {showControls && (
            <label className="table-search">
              <Search aria-hidden="true" size={17} />
              <span className="sr-only">Search transactions</span>
              <input
                onChange={(event) => {
                  if (remote) {
                    remote.onSearchChange(event.target.value);
                  } else {
                    setSearch(event.target.value);
                    setPage(1);
                  }
                }}
                placeholder="Search transactions"
                type="search"
                value={activeSearch}
              />
            </label>
          )}
        </div>
      )}
      {!title && showControls && (
        <label className="table-search table-search-standalone">
          <Search aria-hidden="true" size={17} />
          <span className="sr-only">Search transactions</span>
          <input
            onChange={(event) => {
              if (remote) {
                remote.onSearchChange(event.target.value);
              } else {
                setSearch(event.target.value);
                setPage(1);
              }
            }}
            placeholder="Search transactions"
            type="search"
            value={activeSearch}
          />
        </label>
      )}

      {remote?.isLoading ? (
        <div aria-live="polite" className="table-loading" role="status">
          Loading transactions…
        </div>
      ) : visibleTransactions.length === 0 ? (
        <EmptyState description={emptyDescription} title={emptyTitle} />
      ) : (
        <>
          <div className="table-scroll">
            <table aria-label="Financial transactions">
              <thead>
                <tr>
                  <th
                    aria-sort={
                      activeSortKey === "transaction_date"
                        ? activeSortOrder === "asc"
                          ? "ascending"
                          : "descending"
                        : "none"
                    }
                  >
                    <button onClick={() => changeSort("transaction_date")} type="button">
                      Date
                      <span className="sr-only">
                        {sortLabel("transaction_date", "sort")}
                      </span>
                    </button>
                  </th>
                  <th>Description</th>
                  <th
                    aria-sort={
                      activeSortKey === "category"
                        ? activeSortOrder === "asc"
                          ? "ascending"
                          : "descending"
                        : "none"
                    }
                  >
                    <button onClick={() => changeSort("category")} type="button">
                      Category
                      <span className="sr-only">{sortLabel("category", "sort")}</span>
                    </button>
                  </th>
                  <th>Type</th>
                  <th
                    aria-sort={
                      activeSortKey === "amount_cents"
                        ? activeSortOrder === "asc"
                          ? "ascending"
                          : "descending"
                        : "none"
                    }
                    className="amount-cell"
                  >
                    <button onClick={() => changeSort("amount_cents")} type="button">
                      Amount
                      <span className="sr-only">
                        {sortLabel("amount_cents", "sort")}
                      </span>
                    </button>
                  </th>
                  {showActions ? <th scope="col">Actions</th> : null}
                </tr>
              </thead>
              <tbody>
                {visibleTransactions.map((transaction) => (
                  <tr key={transaction.transaction_id}>
                    <td className="date-cell">
                      {formatDate(transaction.transaction_date)}
                    </td>
                    <td>
                      <div className="transaction-description">
                        <strong>{transaction.description}</strong>
                        <span>{transaction.subcategory}</span>
                      </div>
                    </td>
                    <td>
                      <span className="category-cell">{transaction.category}</span>
                    </td>
                    <td>
                      <Badge
                        tone={
                          transaction.transaction_type === "income"
                            ? "income"
                            : "expense"
                        }
                      >
                        {transaction.transaction_type}
                      </Badge>
                    </td>
                    <td
                      className={`amount-cell ${
                        transaction.transaction_type === "income"
                          ? "amount-income"
                          : "amount-expense"
                      }`}
                    >
                      {transaction.transaction_type === "income" ? "+" : "-"}
                      {formatCurrency(transaction.amount_cents, transaction.currency)}
                    </td>
                    {showActions ? (
                      <td className="transaction-actions">
                        {onViewTransaction ? (
                          <button
                            aria-label={`View details for ${transaction.description}`}
                            className="icon-button"
                            onClick={() => onViewTransaction(transaction)}
                            type="button"
                          >
                            <Eye aria-hidden="true" size={16} />
                          </button>
                        ) : null}
                        {onEditTransaction ? (
                          <button
                            aria-label={`Edit ${transaction.description}`}
                            className="icon-button"
                            onClick={() => onEditTransaction(transaction)}
                            type="button"
                          >
                            <Pencil aria-hidden="true" size={16} />
                          </button>
                        ) : null}
                        {onDeleteTransaction ? (
                          <button
                            aria-label={`Delete ${transaction.description}`}
                            className="icon-button transaction-delete-button"
                            onClick={() => onDeleteTransaction(transaction)}
                            type="button"
                          >
                            <Trash2 aria-hidden="true" size={16} />
                          </button>
                        ) : null}
                      </td>
                    ) : null}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {showControls && (
            <div className="table-pagination">
              <span>
                Showing{" "}
                {totalItems === 0 ? 0 : (safePage - 1) * activePageSize + 1}
                {"–"}
                {Math.min(safePage * activePageSize, totalItems)} of {totalItems}
              </span>
              <div className="pagination-actions">
                <label>
                  <span className="sr-only">Rows per page</span>
                  <select
                    aria-label="Rows per page"
                    onChange={(event) => {
                      const nextPageSize = Number(event.target.value);
                      if (remote) {
                        remote.onPageSizeChange(nextPageSize);
                      } else {
                        setPageSize(nextPageSize);
                        setPage(1);
                      }
                    }}
                    value={activePageSize}
                  >
                    {[10, 25, 50].map((size) => (
                      <option key={size} value={size}>
                        {size} / page
                      </option>
                    ))}
                  </select>
                </label>
                <button
                  aria-label="Previous page"
                  className="pagination-button"
                  disabled={safePage <= 1}
                  onClick={() =>
                    remote
                      ? remote.onPageChange(Math.max(1, safePage - 1))
                      : setPage((current) => Math.max(1, current - 1))
                  }
                  type="button"
                >
                  <ChevronLeft aria-hidden="true" size={17} />
                </button>
                <span aria-live="polite">
                  {safePage} / {Math.max(totalPages, 1)}
                </span>
                <button
                  aria-label="Next page"
                  className="pagination-button"
                  disabled={safePage >= totalPages}
                  onClick={() =>
                    remote
                      ? remote.onPageChange(Math.min(totalPages, safePage + 1))
                      : setPage((current) => Math.min(totalPages, current + 1))
                  }
                  type="button"
                >
                  <ChevronRight aria-hidden="true" size={17} />
                </button>
              </div>
            </div>
          )}
        </>
      )}
    </section>
  );
}
