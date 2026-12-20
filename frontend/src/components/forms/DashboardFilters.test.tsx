import { useState } from "react";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import DashboardFilters from "@/components/forms/DashboardFilters";
import type { DashboardFilters as FilterValues } from "@/types/api";

const periods = ["2024-12", "2025-01", "2025-03", "2026-02"];

function FilterHarness() {
  const [filters, setFilters] = useState<FilterValues>({
    startDate: "2024-12-15",
    endDate: "2026-02-20",
    month: "all",
    year: "all",
    type: "all",
    category: "All",
  });

  return (
    <>
      <DashboardFilters
        availableEndDate="2026-02-20"
        availablePeriods={periods}
        availableStartDate="2024-12-15"
        filters={filters}
        onChange={setFilters}
        onReset={() => setFilters({
          startDate: "2024-12-15",
          endDate: "2026-02-20",
          month: "all",
          year: "all",
          type: "all",
          category: "All",
        })}
      />
      <output aria-label="Current filters">{JSON.stringify(filters)}</output>
    </>
  );
}

describe("DashboardFilters", () => {
  it("only offers years and months present in the API period data", async () => {
    const user = userEvent.setup();
    render(<FilterHarness />);

    const year = screen.getByRole("combobox", { name: "Filter by year" });
    expect(year).toHaveValue("all");
    expect(screen.queryByRole("option", { name: "2023" })).not.toBeInTheDocument();

    await user.selectOptions(year, "2025");
    expect(screen.getByLabelText("Current filters")).toHaveTextContent(
      '"startDate":"","endDate":"","month":"all","year":2025',
    );

    const month = screen.getByRole("combobox", { name: "Filter by month" });
    expect(screen.getByRole("option", { name: "January" })).toBeInTheDocument();
    expect(screen.queryByRole("option", { name: "February" })).not.toBeInTheDocument();
    await user.selectOptions(month, "3");
    expect(screen.getByLabelText("Current filters")).toHaveTextContent(
      '"month":3,"year":2025',
    );
  });

  it("keeps the default date range inside the available data and clears period filters when dates change", async () => {
    const user = userEvent.setup();
    render(<FilterHarness />);

    const startDate = screen.getByLabelText("Start date");
    const endDate = screen.getByLabelText("End date");
    expect(startDate).toHaveValue("2024-12-15");
    expect(endDate).toHaveValue("2026-02-20");
    expect(startDate).toHaveAttribute("min", "2024-12-15");
    expect(endDate).toHaveAttribute("max", "2026-02-20");

    await user.selectOptions(
      screen.getByRole("combobox", { name: "Filter by year" }),
      "2025",
    );
    await user.clear(startDate);
    await user.type(startDate, "2025-02-01");
    expect(screen.getByLabelText("Current filters")).toHaveTextContent(
      '"startDate":"2025-02-01","endDate":"","month":"all","year":"all"',
    );
  });
});
