import { beforeEach, describe, expect, it, vi } from "vitest";
import {
  createBudget,
  createTransaction,
  deleteBudget,
  deleteTransaction,
  getAvailableBudgetPeriods,
  getBudgetPageData,
  getTransactionDetails,
  updateBudget,
  updateTransaction,
} from "@/services/management";

const { apiDeleteMock, apiGetMock, apiWriteMock } = vi.hoisted(() => ({
  apiDeleteMock: vi.fn(),
  apiGetMock: vi.fn(),
  apiWriteMock: vi.fn(),
}));

vi.mock("@/services/api", () => ({
  apiDelete: apiDeleteMock,
  apiGet: apiGetMock,
  apiWrite: apiWriteMock,
}));

beforeEach(() => {
  apiDeleteMock.mockReset();
  apiGetMock.mockReset();
  apiWriteMock.mockReset();
});

describe("financial mutation and management API services", () => {
  it("requests transaction details with an encoded identifier and abort signal", async () => {
    const signal = new AbortController().signal;
    apiGetMock.mockResolvedValue({ transaction_id: "txn/one?x" });

    await getTransactionDetails("txn/one?x", signal);

    expect(apiGetMock).toHaveBeenCalledWith(
      "/transactions/txn%2Fone%3Fx",
      undefined,
      signal,
    );
  });

  it("forwards transaction create, update, and delete operations", async () => {
    const createValues = {
      transaction_date: "2026-03-10",
      transaction_type: "expense" as const,
      category: "Groceries" as const,
      subcategory: "Food",
      description: "Synthetic market purchase",
      amount_cents: 1_234,
      payment_method: "Debit Card",
      currency: "USD",
      transaction_status: "completed" as const,
    };

    await createTransaction(createValues);
    await updateTransaction("transaction/1", { amount_cents: 1_500 });
    await deleteTransaction("transaction/1");

    expect(apiWriteMock.mock.calls).toEqual([
      ["/transactions", "POST", createValues],
      ["/transactions/transaction%2F1", "PATCH", { amount_cents: 1_500 }],
    ]);
    expect(apiDeleteMock).toHaveBeenCalledWith(
      "/transactions/transaction%2F1",
    );
  });

  it("loads monthly budgets and overview with matching period filters", async () => {
    const signal = new AbortController().signal;
    const budgets = { items: [] };
    const overview = {
      period_start: "2026-03-01",
      currency: "USD",
      total_budget_cents: 0,
      total_spent_cents: 0,
      items: [],
    };
    apiGetMock
      .mockResolvedValueOnce(budgets)
      .mockResolvedValueOnce(overview);

    const result = await getBudgetPageData("2026-03", signal);

    expect(result).toEqual({ budgets, overview });
    expect(apiGetMock.mock.calls).toEqual([
      [
        "/budgets",
        new URLSearchParams({ year: "2026", month: "3" }),
        signal,
      ],
      [
        "/budgets/overview",
        new URLSearchParams({ year: "2026", month: "3" }),
        signal,
      ],
    ]);
  });

  it("forwards budget create, update, and delete operations", async () => {
    const budget = {
      category: "Groceries" as const,
      amount_cents: 45_000,
      period_start: "2026-03-01",
    };

    await createBudget(budget);
    await updateBudget(7, { amount_cents: 50_000 });
    await deleteBudget(7);

    expect(apiWriteMock.mock.calls).toEqual([
      ["/budgets", "POST", budget],
      ["/budgets/7", "PATCH", { amount_cents: 50_000 }],
    ]);
    expect(apiDeleteMock).toHaveBeenCalledWith("/budgets/7");
  });

  it("requests available budget periods with the provided abort signal", async () => {
    const signal = new AbortController().signal;
    apiGetMock.mockResolvedValue({ months: [] });

    await getAvailableBudgetPeriods(signal);

    expect(apiGetMock).toHaveBeenCalledWith(
      "/dashboard/trends",
      undefined,
      signal,
    );
  });
});
