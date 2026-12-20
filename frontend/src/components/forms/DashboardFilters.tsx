"use client";

import { RotateCcw } from "lucide-react";
import type {
  CategoryFilter,
  DashboardFilters as FilterValues,
} from "@/types/api";
import { TRANSACTION_CATEGORIES } from "@/types/api";
import Button from "@/components/ui/Button";

const monthNameFormatter = new Intl.DateTimeFormat("en-US", {
  month: "long",
  timeZone: "UTC",
});

export default function DashboardFilters({
  filters,
  availablePeriods,
  availableStartDate,
  availableEndDate,
  onChange,
  onReset,
}: {
  filters: FilterValues;
  availablePeriods: string[];
  availableStartDate?: string;
  availableEndDate?: string;
  onChange: (filters: FilterValues) => void;
  onReset: () => void;
}) {
  const years = [...new Set(availablePeriods.map((period) => Number(period.slice(0, 4))))]
    .sort((left, right) => left - right);
  const months = [
    ...new Set(
      availablePeriods
        .filter(
          (period) =>
            filters.year === "all" ||
            Number(period.slice(0, 4)) === filters.year,
        )
        .map((period) => Number(period.slice(5, 7))),
    ),
  ].sort((left, right) => left - right);

  const setDate = (key: "startDate" | "endDate", value: string) => {
    onChange({
      ...filters,
      [key]: value,
      month: "all",
      year: "all",
    });
  };

  const setPeriod = (key: "month" | "year", value: number | "all") => {
    let month = key === "month" ? value : filters.month;
    let year = key === "year" ? value : filters.year;

    if (key === "year" && value === "all") month = "all";
    if (key === "month" && value !== "all" && year === "all") {
      year = years.at(-1) ?? "all";
    }

    onChange({
      ...filters,
      month,
      year,
      startDate: "",
      endDate: "",
    });
  };

  return (
    <section aria-label="Dashboard filters" className="filter-toolbar surface-card">
      <div className="filter-toolbar-title">
        <span className="filter-title-mark" />
        <strong>Filters</strong>
      </div>
      <div className="filter-controls">
        <label className="filter-field">
          <span>Date from</span>
          <input
            aria-label="Start date"
            max={filters.endDate || availableEndDate}
            min={availableStartDate}
            onChange={(event) => setDate("startDate", event.target.value)}
            type="date"
            value={filters.startDate}
          />
        </label>
        <label className="filter-field">
          <span>Date to</span>
          <input
            aria-label="End date"
            max={availableEndDate}
            min={filters.startDate || availableStartDate}
            onChange={(event) => setDate("endDate", event.target.value)}
            type="date"
            value={filters.endDate}
          />
        </label>
        <label className="filter-field">
          <span>Month</span>
          <select
            aria-label="Filter by month"
            onChange={(event) =>
              setPeriod(
                "month",
                event.target.value === "all" ? "all" : Number(event.target.value),
              )
            }
            value={filters.month}
          >
            <option value="all">All months</option>
            {months.map((month) => (
              <option key={month} value={month}>
                {monthNameFormatter.format(
                  new Date(Date.UTC(2025, month - 1, 1)),
                )}
              </option>
            ))}
          </select>
        </label>
        <label className="filter-field">
          <span>Year</span>
          <select
            aria-label="Filter by year"
            onChange={(event) =>
              setPeriod(
                "year",
                event.target.value === "all" ? "all" : Number(event.target.value),
              )
            }
            value={filters.year}
          >
            <option value="all">All years</option>
            {years.map((year) => (
              <option key={year} value={year}>
                {year}
              </option>
            ))}
          </select>
        </label>
        <label className="filter-field">
          <span>Type</span>
          <select
            aria-label="Filter by transaction type"
            onChange={(event) =>
              onChange({
                ...filters,
                type: event.target.value as FilterValues["type"],
              })
            }
            value={filters.type}
          >
            <option value="all">All types</option>
            <option value="income">Income</option>
            <option value="expense">Expense</option>
          </select>
        </label>
        <label className="filter-field filter-field-category">
          <span>Category</span>
          <select
            aria-label="Filter by category"
            onChange={(event) =>
              onChange({
                ...filters,
                category: event.target.value as CategoryFilter,
              })
            }
            value={filters.category}
          >
            <option value="All">All categories</option>
            {TRANSACTION_CATEGORIES.map((category) => (
              <option key={category} value={category}>
                {category}
              </option>
            ))}
          </select>
        </label>
        <Button
          aria-label="Reset dashboard filters"
          className="filter-reset"
          onClick={onReset}
          size="small"
          type="button"
          variant="ghost"
        >
          <RotateCcw aria-hidden="true" size={15} />
          Reset
        </Button>
      </div>
    </section>
  );
}
