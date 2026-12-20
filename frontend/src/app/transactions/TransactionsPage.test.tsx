import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import TransactionsPage from "@/app/transactions/page";

const mocks = vi.hoisted(() => ({
  createTransaction: vi.fn(),
  updateTransaction: vi.fn(),
  deleteTransaction: vi.fn(),
}));

vi.mock("@/hooks/useApiResource", () => ({
  useApiResource: () => ({
    data: null,
    error: null,
    isLoading: false,
    retry: vi.fn(),
  }),
}));

vi.mock("@/hooks/useFinanceMutations", () => ({
  useFinanceMutations: () => ({
    createTransaction: { isPending: false, mutateAsync: mocks.createTransaction },
    updateTransaction: { isPending: false, mutateAsync: mocks.updateTransaction },
    deleteTransaction: { isPending: false, mutateAsync: mocks.deleteTransaction },
    createBudget: { isPending: false, mutateAsync: vi.fn() },
    updateBudget: { isPending: false, mutateAsync: vi.fn() },
    deleteBudget: { isPending: false, mutateAsync: vi.fn() },
  }),
}));

vi.mock("@/components/tables/RemoteTransactionTable", () => ({
  default: ({
    onDeleteTransaction,
  }: {
    onDeleteTransaction?: (transaction: {
      transaction_id: string;
      description: string;
    }) => void;
  }) => (
    <button
      onClick={() =>
        onDeleteTransaction?.({
          transaction_id: "txn-test",
          description: "Test purchase",
        })
      }
      type="button"
    >
      Request delete
    </button>
  ),
}));

describe("TransactionsPage deletion confirmation", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mocks.deleteTransaction.mockResolvedValue(undefined);
  });

  it("only sends the delete request after confirmation", async () => {
    render(<TransactionsPage />);

    fireEvent.click(screen.getByRole("button", { name: "Request delete" }));
    expect(await screen.findByRole("dialog", { name: "Delete transaction?" }))
      .toBeInTheDocument();
    expect(mocks.deleteTransaction).not.toHaveBeenCalled();

    fireEvent.click(screen.getByRole("button", { name: "Delete transaction" }));
    await waitFor(() =>
      expect(mocks.deleteTransaction).toHaveBeenCalledWith("txn-test"),
    );
    expect(await screen.findByRole("status")).toHaveTextContent(
      "Transaction deleted.",
    );
  });
});
