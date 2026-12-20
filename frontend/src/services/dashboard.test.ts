import { afterEach, describe, expect, it, vi } from "vitest";
import {
  getDashboardAvailability,
  getDashboardData,
} from "@/services/dashboard";
import type { DashboardFilters } from "@/types/api";

function jsonResponse(body: object, status = 200): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: async () => body,
  } as Response;
}

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("dashboard API services", () => {
  it("derives the default date range and available periods from API responses", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const url = new URL(String(input));
      if (url.pathname.endsWith("/dashboard/trends")) {
        return jsonResponse({
          currency: "USD",
          metric: "expenses",
          items: [
            { month: "2024-12", income_cents: 0, expenses_cents: 0, net_cash_flow_cents: 0, growth_percent: null },
            { month: "2025-01", income_cents: 0, expenses_cents: 0, net_cash_flow_cents: 0, growth_percent: null },
          ],
        });
      }

      const date =
        url.searchParams.get("sort_order") === "asc"
          ? "2024-12-15"
          : "2025-01-29";
      return jsonResponse({
        items: [
          {
            transaction_id: `tx-${date}`,
            transaction_date: date,
            transaction_type: "expense",
            category: "Groceries",
            subcategory: "Food",
            description: "Market",
            amount_cents: 100,
            payment_method: "Card",
            currency: "USD",
            transaction_status: "completed",
          },
        ],
        page: 1,
        page_size: 1,
        total_items: 2,
        total_pages: 2,
      });
    });
    vi.stubGlobal("fetch", fetchMock);

    const availability = await getDashboardAvailability();
    expect(availability.defaultFilters.startDate).toBe("2024-12-15");
    expect(availability.defaultFilters.endDate).toBe("2025-01-29");
    expect(availability.defaultFilters.year).toBe("all");
    expect(availability.periods).toEqual(["2024-12", "2025-01"]);
  });

  it("requests every dashboard visualization using the selected date, type, and category filters", async () => {
    const filters: DashboardFilters = {
      startDate: "2025-01-01",
      endDate: "2025-12-31",
      month: "all",
      year: "all",
      type: "expense",
      category: "Groceries",
    };
    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const url = new URL(String(input));
      const path = url.pathname;
      if (path.endsWith("/dashboard/summary") || path.endsWith("/reports/summary")) {
        return jsonResponse({
          currency: "USD",
          total_income_cents: 0,
          total_expenses_cents: 12_500,
          net_savings_cents: -12_500,
          savings_rate_percent: null,
          average_monthly_income_cents: "0.00",
          average_monthly_expenses_cents: "12.50",
          transaction_count: 1,
          highest_spending_category: "Groceries",
          ...(path.endsWith("/reports/summary")
            ? {
                generated_at: "2026-12-16T12:00:00Z",
                period_start: "2025-01-01",
                period_end: "2025-12-31",
              }
            : {}),
        });
      }
      if (path.endsWith("/dashboard/trends")) {
        return jsonResponse({
          currency: "USD",
          metric: "expenses",
          items: [],
        });
      }
      if (path.endsWith("/dashboard/cash-flow")) {
        return jsonResponse({
          currency: "USD",
          net_cash_flow_cents: -12_500,
          items: [],
        });
      }
      if (path.endsWith("/dashboard/savings")) {
        return jsonResponse({
          currency: "USD",
          total_savings_cents: -12_500,
          savings_rate_percent: null,
          items: [],
        });
      }
      if (path.endsWith("/dashboard/categories")) {
        return jsonResponse({
          currency: "USD",
          transaction_type: "expense",
          total_cents: 12_500,
          items: [{ category: "Groceries", amount_cents: 12_500, share_percent: "100.00" }],
        });
      }
      if (path.endsWith("/income/breakdown") || path.endsWith("/expenses/breakdown")) {
        return jsonResponse({
          currency: "USD",
          transaction_type: path.endsWith("/income/breakdown") ? "income" : "expense",
          total_cents: path.endsWith("/income/breakdown") ? 0 : 12_500,
          items: [],
        });
      }
      if (path.endsWith("/budgets/overview")) {
        return jsonResponse({
          period_start: "2025-12-01",
          currency: "USD",
          total_budget_cents: 0,
          total_spent_cents: 0,
          items: [],
        });
      }
      return jsonResponse({
        items: [],
        page: 1,
        page_size: 6,
        total_items: 0,
        total_pages: 0,
      });
    });
    vi.stubGlobal("fetch", fetchMock);

    const data = await getDashboardData(filters);
    expect(data.summary.highest_spending_category).toBe("Groceries");
    expect(data.categories.items[0]?.amount_cents).toBe(12_500);

    const urls = fetchMock.mock.calls.map(([input]) => new URL(String(input)));
    expect(urls).toHaveLength(10);
    for (const url of urls) {
      if (url.pathname.endsWith("/budgets/overview")) continue;
      expect(url.searchParams.get("start_date")).toBe("2025-01-01");
      expect(url.searchParams.get("end_date")).toBe("2025-12-31");
      if (!url.pathname.endsWith("/transactions")) {
        expect(url.searchParams.get("transaction_type")).toBe("expense");
        expect(url.searchParams.get("category")).toBe("Groceries");
      }
    }
    expect(
      urls.find((url) => url.pathname.endsWith("/transactions"))?.searchParams.get("type"),
    ).toBe("expense");
    expect(
      urls.find((url) => url.pathname.endsWith("/budgets/overview"))?.searchParams.get("month"),
    ).toBe("12");
  });
});
