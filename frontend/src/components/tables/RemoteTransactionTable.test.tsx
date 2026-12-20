import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import RemoteTransactionTable from "@/components/tables/RemoteTransactionTable";
import { renderWithQueryClient } from "@/test/render";

function jsonResponse(body: object): Response {
  return {
    ok: true,
    status: 200,
    json: async () => body,
  } as Response;
}

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("RemoteTransactionTable", () => {
  it("requests subsequent pages from the API and renders the server page", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const url = new URL(String(input));
      const page = Number(url.searchParams.get("page"));
      const firstIndex = (page - 1) * 10;
      const items = Array.from({ length: 10 }, (_, index) => {
        const number = firstIndex + index + 1;
        return {
          transaction_id: `tx-${number}`,
          transaction_date: "2025-01-15",
          transaction_type: "expense",
          category: "Groceries",
          subcategory: "Food",
          description: `Record ${number}`,
          amount_cents: 1000 + number,
          payment_method: "Card",
          currency: "USD",
          transaction_status: "completed",
        };
      });
      return jsonResponse({
        items,
        page,
        page_size: 10,
        total_items: 25,
        total_pages: 3,
      });
    });
    vi.stubGlobal("fetch", fetchMock);
    const user = userEvent.setup();

    renderWithQueryClient(
      <RemoteTransactionTable
        description="Server-paginated records."
        filters={{ type: "expense" }}
        title="All transactions"
      />,
    );

    expect(await screen.findByText("Record 1")).toBeInTheDocument();
    expect(screen.getByText("1 / 3")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Next page" }));

    expect(await screen.findByText("Record 11")).toBeInTheDocument();
    expect(screen.getByText("2 / 3")).toBeInTheDocument();
    await waitFor(() => {
      const requestedPages = fetchMock.mock.calls.map(([input]) =>
        new URL(String(input)).searchParams.get("page"),
      );
      expect(requestedPages).toContain("2");
    });
  });
});
