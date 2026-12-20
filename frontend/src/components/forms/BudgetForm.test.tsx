import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import BudgetForm from "@/components/forms/BudgetForm";

describe("BudgetForm", () => {
  it("converts monthly amounts to cents and sends the first day of the selected month", async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn().mockResolvedValue(undefined);
    render(
      <BudgetForm
        onCancel={vi.fn()}
        onSubmit={onSubmit}
        period="2025-03"
      />,
    );

    await user.selectOptions(screen.getByLabelText("Expense category"), "Groceries");
    await user.type(screen.getByLabelText("Budget amount in dollars"), "450.75");
    await user.click(screen.getByRole("button", { name: "Add budget" }));

    await waitFor(() =>
      expect(onSubmit.mock.calls[0]?.[0]).toEqual({
        category: "Groceries",
        amount_cents: 45075,
        period_start: "2025-03-01",
      }),
    );
  });

  it("rejects negative budget values", async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn();
    render(
      <BudgetForm
        onCancel={vi.fn()}
        onSubmit={onSubmit}
        period="2025-03"
      />,
    );

    await user.type(screen.getByLabelText("Budget amount in dollars"), "-1.00");
    await user.click(screen.getByRole("button", { name: "Add budget" }));

    expect(await screen.findByText("Enter an amount with up to two decimal places."))
      .toBeInTheDocument();
    expect(onSubmit).not.toHaveBeenCalled();
  });
});
