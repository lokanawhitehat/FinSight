"use client";

import { useCallback, useState } from "react";
import { CalendarRange, CircleDollarSign, Pencil, Trash2, Wallet } from "lucide-react";
import BudgetForm from "@/components/forms/BudgetForm";
import BudgetChart from "@/components/charts/BudgetChart";
import MetricCard from "@/components/cards/MetricCard";
import PageHeader from "@/components/layout/PageHeader";
import ApiErrorState from "@/components/ui/ApiErrorState";
import Button from "@/components/ui/Button";
import Dialog from "@/components/ui/Dialog";
import EmptyState from "@/components/ui/EmptyState";
import { DashboardSkeleton } from "@/components/ui/LoadingSkeleton";
import { Card } from "@/components/ui/Card";
import { useApiResource } from "@/hooks/useApiResource";
import { useFinanceMutations } from "@/hooks/useFinanceMutations";
import {
  getAvailableBudgetPeriods,
  getBudgetPageData,
} from "@/services/management";
import type { BudgetWrite } from "@/services/management";
import type { BudgetResponse } from "@/types/api";
import { formatCurrency, formatMonth, formatPercent } from "@/utils/format";

function currentMonth(): string {
  const now = new Date();
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}`;
}

function errorMessage(error: unknown, fallback: string): string {
  return error instanceof Error ? error.message : fallback;
}

export default function BudgetsPage() {
  const [selectedPeriod, setSelectedPeriod] = useState<string | null>(null);
  const [formOpen, setFormOpen] = useState(false);
  const [editing, setEditing] = useState<BudgetResponse | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<BudgetResponse | null>(null);
  const [formError, setFormError] = useState<string | null>(null);
  const [deleteError, setDeleteError] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);
  const periods = useApiResource(
    "budget-management-periods",
    getAvailableBudgetPeriods,
  );
  const period =
    selectedPeriod ??
    periods.data?.items.at(-1)?.month ??
    currentMonth();
  const load = useCallback(
    (signal: AbortSignal) => getBudgetPageData(period, signal),
    [period],
  );
  const result = useApiResource(`budget-management:${period}`, load);
  const mutations = useFinanceMutations();

  function openCreateForm() {
    setFormError(null);
    setFeedback(null);
    setEditing(null);
    setFormOpen(true);
  }

  function openEditForm(budget: BudgetResponse) {
    setFormError(null);
    setFeedback(null);
    setEditing(budget);
    setFormOpen(true);
  }

  function closeForm() {
    setFormOpen(false);
    setEditing(null);
    setFormError(null);
  }

  async function saveBudget(values: BudgetWrite) {
    setFormError(null);
    try {
      if (editing) {
        await mutations.updateBudget.mutateAsync({
          budgetId: editing.budget_id,
          values,
        });
        setFeedback("Budget updated.");
      } else {
        await mutations.createBudget.mutateAsync(values);
        setFeedback("Budget added.");
      }
      setSelectedPeriod(values.period_start.slice(0, 7));
      closeForm();
    } catch (error) {
      setFormError(errorMessage(error, "The budget could not be saved."));
    }
  }

  async function confirmDelete() {
    if (!deleteTarget) return;
    setDeleteError(null);
    try {
      await mutations.deleteBudget.mutateAsync(deleteTarget.budget_id);
      setFeedback("Budget deleted.");
      setDeleteTarget(null);
    } catch (error) {
      setDeleteError(errorMessage(error, "The budget could not be deleted."));
    }
  }

  const pageHeader = (
    <PageHeader
      action={
        <Button onClick={openCreateForm} type="button" variant="primary">
          Add budget
        </Button>
      }
      description="Create monthly category plans and compare them with recorded spending."
      title="Budgets"
    />
  );

  if (result.isLoading) {
    return (
      <div className="page-stack">
        {pageHeader}
        <BudgetPeriodFilter period={period} onChange={setSelectedPeriod} />
        <DashboardSkeleton />
      </div>
    );
  }
  if (result.error || !result.data) {
    return (
      <div className="page-stack">
        {pageHeader}
        <BudgetPeriodFilter period={period} onChange={setSelectedPeriod} />
        <ApiErrorState onRetry={result.retry} />
      </div>
    );
  }

  const budget = result.data.overview;
  const budgets = result.data.budgets.items;
  const utilizationByCategory = new Map(
    budget.items.map((item) => [item.category, item]),
  );
  const hasBudgets = budgets.length > 0;

  return (
    <div className="page-stack">
      {pageHeader}
      <BudgetPeriodFilter period={period} onChange={setSelectedPeriod} />
      {feedback ? (
        <p className="mutation-feedback" role="status">
          {feedback}
        </p>
      ) : null}
      <div className="metric-grid metric-grid-three">
        <MetricCard
          helper="persisted budgets only"
          icon={Wallet}
          label="Monthly budget"
          value={
            hasBudgets
              ? formatCurrency(budget.total_budget_cents, budget.currency)
              : "Not set"
          }
        />
        <MetricCard
          helper="within persisted budget categories"
          icon={CircleDollarSign}
          label="Budgeted spending"
          value={formatCurrency(budget.total_spent_cents, budget.currency)}
        />
        <MetricCard
          helper="selected month"
          icon={CalendarRange}
          label="Budget period"
          value={formatMonth(budget.period_start.slice(0, 7))}
        />
      </div>
      <div className="chart-grid chart-grid-two">
        <BudgetChart data={budget} />
        {!hasBudgets && (
          <Card className="budget-empty-card">
            <EmptyState
              description="No budget records exist for this month. Add a category budget to see utilization."
              icon={Wallet}
              title="No budgets yet"
            />
          </Card>
        )}
      </div>

      <section
        aria-label="Monthly category budgets"
        className="budget-management surface-card"
      >
        <div className="table-card-heading">
          <div>
            <h3>Monthly category budgets</h3>
            <p>Remaining amounts and overspending are calculated from persisted budgets.</p>
          </div>
        </div>
        {budgets.length === 0 ? (
          <EmptyState
            description="Create a budget to track spending against a monthly category limit."
            title="No category budgets"
          />
        ) : (
          <div className="table-scroll">
            <table aria-label="Persisted category budgets">
              <thead>
                <tr>
                  <th scope="col">Category</th>
                  <th scope="col">Budget</th>
                  <th scope="col">Spent</th>
                  <th scope="col">Remaining</th>
                  <th scope="col">Utilization</th>
                  <th scope="col">Actions</th>
                </tr>
              </thead>
              <tbody>
                {budgets.map((item) => {
                  const utilization = utilizationByCategory.get(item.category);
                  const percent = Number(utilization?.utilization_percent ?? 0);
                  return (
                    <tr
                      className={
                        utilization?.is_overspent ? "budget-row-overspent" : undefined
                      }
                      key={item.budget_id}
                    >
                      <td><strong>{item.category}</strong></td>
                      <td>{formatCurrency(item.amount_cents, budget.currency)}</td>
                      <td>
                        {formatCurrency(
                          utilization?.spent_cents ?? 0,
                          budget.currency,
                        )}
                      </td>
                      <td
                        className={
                          utilization?.is_overspent ? "amount-expense" : undefined
                        }
                      >
                        {formatCurrency(
                          utilization?.remaining_cents ?? item.amount_cents,
                          budget.currency,
                        )}
                      </td>
                      <td>
                        <div className="budget-utilization">
                          <span>
                            {utilization?.utilization_percent == null
                              ? "No limit"
                              : formatPercent(utilization.utilization_percent, 2)}
                            {utilization?.is_overspent ? " · Overspent" : ""}
                          </span>
                          <div
                            aria-label={`${item.category} utilization`}
                            className="budget-progress"
                            role="progressbar"
                            aria-valuemax={100}
                            aria-valuemin={0}
                            aria-valuenow={Math.min(100, Math.max(0, percent))}
                          >
                            <span
                              className={
                                utilization?.is_overspent
                                  ? "budget-progress-fill budget-progress-over"
                                  : "budget-progress-fill"
                              }
                              style={{
                                width: `${Math.min(100, Math.max(0, percent))}%`,
                              }}
                            />
                          </div>
                        </div>
                      </td>
                      <td className="transaction-actions">
                        <button
                          aria-label={`Edit ${item.category} budget`}
                          className="icon-button"
                          onClick={() => openEditForm(item)}
                          type="button"
                        >
                          <Pencil aria-hidden="true" size={16} />
                        </button>
                        <button
                          aria-label={`Delete ${item.category} budget`}
                          className="icon-button transaction-delete-button"
                          onClick={() => {
                            setDeleteError(null);
                            setDeleteTarget(item);
                          }}
                          type="button"
                        >
                          <Trash2 aria-hidden="true" size={16} />
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>
      <p className="page-footnote">
        Budget values come only from persisted records; net savings are not treated as goal contributions.
      </p>

      <Dialog
        description="A budget is unique for each expense category and calendar month."
        onClose={closeForm}
        open={formOpen}
        title={editing ? "Edit budget" : "Add monthly budget"}
      >
        <BudgetForm
          initial={editing ?? undefined}
          isSubmitting={
            mutations.createBudget.isPending || mutations.updateBudget.isPending
          }
          onCancel={closeForm}
          onSubmit={saveBudget}
          period={period}
          submitError={formError}
        />
      </Dialog>

      <Dialog
        description={
          deleteTarget
            ? `This permanently deletes the ${deleteTarget.category} budget for ${formatMonth(deleteTarget.period_start.slice(0, 7))}.`
            : undefined
        }
        onClose={() => setDeleteTarget(null)}
        open={deleteTarget !== null}
        title="Delete budget?"
      >
        {deleteError ? <p className="form-error-summary" role="alert">{deleteError}</p> : null}
        <div className="form-actions">
          <Button onClick={() => setDeleteTarget(null)} type="button" variant="ghost">
            Cancel
          </Button>
          <Button
            disabled={mutations.deleteBudget.isPending}
            onClick={() => void confirmDelete()}
            type="button"
            variant="primary"
          >
            {mutations.deleteBudget.isPending ? "Deleting…" : "Delete budget"}
          </Button>
        </div>
      </Dialog>
    </div>
  );
}

function BudgetPeriodFilter({
  period,
  onChange,
}: {
  period: string;
  onChange: (period: string) => void;
}) {
  return (
    <div className="page-filter-row">
      <label className="filter-field">
        <span>Budget month</span>
        <input
          aria-label="Budget month"
          onChange={(event) => onChange(event.target.value)}
          type="month"
          value={period}
        />
      </label>
      <span className="page-filter-note">
        {formatMonth(period)} · Persisted records only
      </span>
    </div>
  );
}
