import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import TransactionForm from "@/components/forms/TransactionForm";

describe("TransactionForm", () => {
  it("converts decimal dollars to integer cents before submitting", async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn().mockResolvedValue(undefined);
    render(
      <TransactionForm
        onCancel={vi.fn()}
        onSubmit={onSubmit}
      />,
    );

    await user.type(screen.getByLabelText("Description"), "Market purchase");
    await user.type(screen.getByLabelText("Amount in dollars"), "12.34");
    await user.click(screen.getByRole("button", { name: "Add transaction" }));

    await waitFor(() =>
      expect(onSubmit.mock.calls[0]?.[0]).toEqual(
        expect.objectContaining({
          amount_cents: 1234,
          transaction_type: "expense",
          category: "Groceries",
          description: "Market purchase",
          currency: "USD",
        }),
      ),
    );
  });

  it("rejects fractional-cent amounts and invalid calendar dates", async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn();
    render(
      <TransactionForm
        onCancel={vi.fn()}
        onSubmit={onSubmit}
      />,
    );

    await user.type(screen.getByLabelText("Description"), "Invalid amount");
    await user.type(screen.getByLabelText("Amount in dollars"), "4.999");
    fireEvent.change(screen.getByLabelText("Date"), {
      target: { value: "" },
    });
    await user.click(screen.getByRole("button", { name: "Add transaction" }));

    expect(await screen.findByText("Enter an amount with up to two decimal places."))
      .toBeInTheDocument();
    expect(await screen.findByText("Choose a transaction date."))
      .toBeInTheDocument();
    expect(onSubmit).not.toHaveBeenCalled();
  });

  it("switches to a category compatible with the selected transaction type", async () => {
    const user = userEvent.setup();
    render(
      <TransactionForm
        onCancel={vi.fn()}
        onSubmit={vi.fn()}
      />,
    );

    await user.selectOptions(screen.getByLabelText("Type"), "income");

    expect(screen.getByLabelText("Category")).toHaveValue("Salary");
    expect(screen.getByRole("option", { name: "Freelance Income" }))
      .toBeInTheDocument();
    expect(screen.queryByRole("option", { name: "Groceries" })).not.toBeInTheDocument();
  });
});
