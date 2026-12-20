"use client";

import { useCallback, useMemo, useState } from "react";
import Button from "@/components/ui/Button";
import Dialog from "@/components/ui/Dialog";
import EmptyState from "@/components/ui/EmptyState";
import PageHeader from "@/components/layout/PageHeader";
import RemoteTransactionTable from "@/components/tables/RemoteTransactionTable";
import TransactionForm from "@/components/forms/TransactionForm";
import { useApiResource } from "@/hooks/useApiResource";
import { useFinanceMutations } from "@/hooks/useFinanceMutations";
import {
  getTransactionDetails,
} from "@/services/management";
import type {
  CategoryFilter,
  DashboardFilters,
  TransactionResponse,
  TransactionType,
  TransactionWrite,
} from "@/types/api";
import { TRANSACTION_CATEGORIES } from "@/types/api";
import { formatCurrency, formatDate } from "@/utils/format";

export default function TransactionsPage() {
  const [type, setType] = useState<TransactionType | "all">("all");
  const [category, setCategory] = useState<CategoryFilter>("All");
  const [formMode, setFormMode] = useState<"create" | "edit" | null>(null);
  const [editing, setEditing] = useState<TransactionResponse | null>(null);
  const [detailsId, setDetailsId] = useState<string | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<TransactionResponse | null>(null);
  const [formError, setFormError] = useState<string | null>(null);
  const [deleteError, setDeleteError] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);
  const filters = useMemo<Partial<DashboardFilters>>(
    () => ({ type, category }),
    [category, type],
  );
  const tableKey = JSON.stringify(filters);
  const mutations = useFinanceMutations();
  const loadDetails = useCallback(
    (signal: AbortSignal) =>
      detailsId
        ? getTransactionDetails(detailsId, signal)
        : Promise.resolve(null),
    [detailsId],
  );
  const details = useApiResource(
    `transaction-details:${detailsId ?? "none"}`,
    loadDetails,
    detailsId !== null,
  );

  function openCreateForm() {
    setFeedback(null);
    setFormError(null);
    setEditing(null);
    setFormMode("create");
  }

  function openEditForm(transaction: TransactionResponse) {
    setFeedback(null);
    setFormError(null);
    setEditing(transaction);
    setFormMode("edit");
  }

  function closeForm() {
    setFormMode(null);
    setEditing(null);
    setFormError(null);
  }

  async function saveTransaction(values: TransactionWrite) {
    setFormError(null);
    try {
      if (formMode === "edit" && editing) {
        await mutations.updateTransaction.mutateAsync({
          transactionId: editing.transaction_id,
          values,
        });
        setFeedback("Transaction updated.");
      } else {
        await mutations.createTransaction.mutateAsync(values);
        setFeedback("Transaction added.");
      }
      closeForm();
    } catch (error) {
      setFormError(
        error instanceof Error ? error.message : "The transaction could not be saved.",
      );
    }
  }

  async function confirmDelete() {
    if (!deleteTarget) return;
    setDeleteError(null);
    try {
      await mutations.deleteTransaction.mutateAsync(deleteTarget.transaction_id);
      setFeedback("Transaction deleted.");
      setDeleteTarget(null);
    } catch (error) {
      setDeleteError(
        error instanceof Error ? error.message : "The transaction could not be deleted.",
      );
    }
  }

  return (
    <div className="page-stack">
      <PageHeader
        action={
          <Button onClick={openCreateForm} type="button" variant="primary">
            Add transaction
          </Button>
        }
        description="Review and manage transactions belonging to your account."
        title="Transactions"
      />
      {feedback ? (
        <p className="mutation-feedback" role="status">
          {feedback}
        </p>
      ) : null}
      <div className="page-filter-row">
        <label className="filter-field">
          <span>Transaction type</span>
          <select
            onChange={(event) =>
              setType(event.target.value as TransactionType | "all")
            }
            value={type}
          >
            <option value="all">All types</option>
            <option value="income">Income</option>
            <option value="expense">Expense</option>
          </select>
        </label>
        <label className="filter-field">
          <span>Category</span>
          <select
            onChange={(event) =>
              setCategory(event.target.value as CategoryFilter)
            }
            value={category}
          >
            <option value="All">All categories</option>
            {TRANSACTION_CATEGORIES.map((value) => (
              <option key={value} value={value}>
                {value}
              </option>
            ))}
          </select>
        </label>
        <span className="page-filter-note">
          Filters apply to the server-configured demo user only.
        </span>
      </div>
      <RemoteTransactionTable
        key={tableKey}
        description="Search, view, edit, or delete persisted transactions."
        filters={filters}
        onDeleteTransaction={(transaction) => {
          setDeleteError(null);
          setDeleteTarget(transaction);
        }}
        onEditTransaction={openEditForm}
        onViewTransaction={(transaction) => setDetailsId(transaction.transaction_id)}
        title="All transactions"
      />

      <Dialog
        description="Amounts are entered in dollars and saved as integer cents."
        onClose={closeForm}
        open={formMode !== null}
        title={formMode === "edit" ? "Edit transaction" : "Add transaction"}
      >
        {formMode ? (
          <TransactionForm
            initial={formMode === "edit" ? editing ?? undefined : undefined}
            isSubmitting={
              mutations.createTransaction.isPending ||
              mutations.updateTransaction.isPending
            }
            onCancel={closeForm}
            onSubmit={saveTransaction}
            submitError={formError}
          />
        ) : null}
      </Dialog>

      <Dialog
        onClose={() => setDetailsId(null)}
        open={detailsId !== null}
        title="Transaction details"
      >
        {details.isLoading ? (
          <p aria-live="polite" className="dialog-message" role="status">
            Loading transaction details…
          </p>
        ) : details.error ? (
          <EmptyState
            description="The transaction could not be loaded from the local API."
            title="Details unavailable"
          />
        ) : details.data ? (
          <dl className="transaction-detail-list">
            <div><dt>Date</dt><dd>{formatDate(details.data.transaction_date)}</dd></div>
            <div><dt>Description</dt><dd>{details.data.description}</dd></div>
            <div><dt>Type and category</dt><dd>{details.data.transaction_type} · {details.data.category}</dd></div>
            <div><dt>Amount</dt><dd>{formatCurrency(details.data.amount_cents, details.data.currency)}</dd></div>
            <div><dt>Subcategory</dt><dd>{details.data.subcategory}</dd></div>
            <div><dt>Payment method</dt><dd>{details.data.payment_method}</dd></div>
            <div><dt>Status</dt><dd>{details.data.transaction_status}</dd></div>
            <div><dt>Transaction ID</dt><dd>{details.data.transaction_id}</dd></div>
          </dl>
        ) : null}
      </Dialog>

      <Dialog
        description={
          deleteTarget
            ? `This permanently deletes “${deleteTarget.description}” from your account.`
            : undefined
        }
        onClose={() => setDeleteTarget(null)}
        open={deleteTarget !== null}
        title="Delete transaction?"
      >
        {deleteError ? <p className="form-error-summary" role="alert">{deleteError}</p> : null}
        <div className="form-actions">
          <Button onClick={() => setDeleteTarget(null)} type="button" variant="ghost">
            Cancel
          </Button>
          <Button
            disabled={mutations.deleteTransaction.isPending}
            onClick={() => void confirmDelete()}
            type="button"
            variant="primary"
          >
            {mutations.deleteTransaction.isPending ? "Deleting…" : "Delete transaction"}
          </Button>
        </div>
      </Dialog>
    </div>
  );
}
