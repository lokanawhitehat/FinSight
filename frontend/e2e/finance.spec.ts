import { expect, test } from "@playwright/test";
import {
  createTransactionsThroughApi,
  registerAndSignIn,
} from "./helpers";

function today(): string {
  return new Date().toISOString().slice(0, 10);
}

function expense(
  description: string,
  amountCents: number,
  transactionDate = today(),
) {
  return {
    transaction_date: transactionDate,
    transaction_type: "expense" as const,
    category: "Groceries",
    subcategory: "Synthetic test",
    description,
    amount_cents: amountCents,
    payment_method: "Debit Card",
    currency: "USD",
    transaction_status: "completed" as const,
  };
}

test("creates, edits, and deletes a transaction and refreshes dashboard metrics", async ({
  page,
}) => {
  await registerAndSignIn(page);
  const description = `E2E transaction ${crypto.randomUUID()}`;
  await page.goto("/transactions");
  await page.getByRole("button", { name: "Add transaction" }).click();
  const dialog = page.getByRole("dialog", { name: "Add transaction" });
  await dialog.getByLabel("Description").fill(description);
  await dialog.getByLabel("Amount in dollars").fill("75.00");
  await dialog.getByRole("button", { name: "Add transaction" }).click();
  await expect(page.locator(".mutation-feedback")).toContainText("Transaction added.");
  await expect(page.getByText(description)).toBeVisible();

  await page.goto("/dashboard");
  await expect(page.getByText("$75.00").first()).toBeVisible();
  await page.goto("/transactions");
  await page.getByRole("button", { name: `Edit ${description}` }).click();
  const editDialog = page.getByRole("dialog", { name: "Edit transaction" });
  await editDialog.getByLabel("Amount in dollars").fill("90.00");
  await editDialog.getByRole("button", { name: "Save changes" }).click();
  await expect(page.locator(".mutation-feedback")).toContainText("Transaction updated.");

  await page.goto("/dashboard");
  await expect(page.getByText("$90.00").first()).toBeVisible();
  await page.goto("/transactions");
  await page.getByRole("button", { name: `View details for ${description}` }).click();
  await expect(page.getByRole("dialog", { name: "Transaction details" })).toContainText(
    description,
  );
  await page.getByRole("button", { name: "Close dialog" }).click();
  await page.getByRole("button", { name: `Delete ${description}` }).click();
  const deleteDialog = page.getByRole("dialog", { name: "Delete transaction?" });
  await deleteDialog.getByRole("button", { name: "Delete transaction" }).click();
  await expect(page.locator(".mutation-feedback")).toContainText("Transaction deleted.");
  await expect(page.getByText(description)).toHaveCount(0);
  await page.goto("/dashboard");
  await expect(page.getByText("No transactions match the current dashboard filters.")).toBeVisible();
});

test("searches, sorts, and paginates server-backed transactions", async ({ page }) => {
  await registerAndSignIn(page);
  const rows = Array.from({ length: 12 }, (_, index) =>
    expense(`Page item ${String(index).padStart(2, "0")}`, 100 + index),
  );
  expect(await createTransactionsThroughApi(page, rows)).toEqual(
    Array.from({ length: 12 }, () => 201),
  );

  await page.goto("/transactions");
  const tableSection = page.getByRole("region", { name: "All transactions" });
  await expect(tableSection.getByText("Showing 1–10 of 12")).toBeVisible();
  await tableSection.getByRole("button", { name: /Amount/ }).click();
  await expect(
    tableSection.getByRole("columnheader", { name: /Amount/ }),
  ).toHaveAttribute("aria-sort", "ascending");
  await expect(tableSection.locator("tbody tr").first()).toContainText("Page item 00");

  await tableSection.getByRole("button", { name: "Next page" }).click();
  await expect(tableSection.getByText("2 / 2")).toBeVisible();
  await expect(tableSection.locator("tbody tr")).toHaveCount(2);
  await tableSection.getByRole("searchbox", { name: "Search transactions" }).fill(
    "Page item 11",
  );
  await expect(tableSection.getByText("Showing 1–1 of 1")).toBeVisible();
  await expect(tableSection.locator("tbody tr")).toContainText("Page item 11");
});

test("filters dashboard transactions by date, type, and category", async ({ page }) => {
  await registerAndSignIn(page);
  const statuses = await createTransactionsThroughApi(page, [
    {
      ...expense("Date filter grocery", 5_000, "2025-02-01"),
    },
    {
      ...expense("Date filter dining", 2_500, "2025-02-02"),
      category: "Dining",
    },
    {
      ...expense("Date filter housing", 100_000, "2025-03-01"),
      category: "Housing",
    },
  ]);
  expect(statuses).toEqual([201, 201, 201]);

  await page.goto("/dashboard");
  await page.getByLabel("Start date").fill("2025-02-01");
  await page.getByLabel("End date").fill("2025-02-01");
  await page.getByLabel("Filter by transaction type").selectOption("expense");
  await page.getByLabel("Filter by category").selectOption("Groceries");
  await expect(page.getByText("Date filter grocery")).toBeVisible();
  await expect(page.getByText("Date filter dining")).toHaveCount(0);
  await expect(page.getByText("Date filter housing")).toHaveCount(0);
  await page.getByRole("button", { name: "Reset dashboard filters" }).click();
  await expect(page.getByText("Date filter dining")).toBeVisible();
  await expect(page.getByText("Date filter housing")).toBeVisible();
});

test("creates, edits, and deletes persisted budgets with overspending feedback", async ({
  page,
}) => {
  await registerAndSignIn(page);
  const transactionDate = today();
  const period = transactionDate.slice(0, 7);
  expect(
    await createTransactionsThroughApi(page, [
      expense("Overspending fixture", 7_500, transactionDate),
    ]),
  ).toEqual([201]);

  await page.goto("/budgets");
  await page.getByRole("button", { name: "Add budget" }).click();
  const dialog = page.getByRole("dialog", { name: "Add monthly budget" });
  await dialog.getByLabel("Expense category").selectOption("Groceries");
  await dialog.getByLabel("Budget amount in dollars").fill("50.00");
  await dialog.getByLabel("Budget month").fill(period);
  await dialog.getByRole("button", { name: "Add budget" }).click();
  await expect(page.locator(".mutation-feedback")).toContainText("Budget added.");
  await expect(page.getByText("Overspent")).toBeVisible();

  await page.getByRole("button", { name: "Edit Groceries budget" }).click();
  const editDialog = page.getByRole("dialog", { name: "Edit budget" });
  await editDialog.getByLabel("Budget amount in dollars").fill("100.00");
  await editDialog.getByRole("button", { name: "Save changes" }).click();
  await expect(page.locator(".mutation-feedback")).toContainText("Budget updated.");
  await expect(page.getByText("Overspent")).toHaveCount(0);

  await page.getByRole("button", { name: "Delete Groceries budget" }).click();
  const deleteDialog = page.getByRole("dialog", { name: "Delete budget?" });
  await deleteDialog.getByRole("button", { name: "Delete budget" }).click();
  await expect(page.locator(".mutation-feedback")).toContainText("Budget deleted.");
  await expect(page.getByText("No category budgets")).toBeVisible();
});

test("recovers from a dashboard API failure and supports themes and responsive layouts", async ({
  page,
}) => {
  await registerAndSignIn(page);
  await page.route("**/api/v1/dashboard/trends*", (route) => route.abort());
  await page.reload();
  await expect(page.getByText("Dashboard data unavailable")).toBeVisible();
  await page.unroute("**/api/v1/dashboard/trends*");
  await page.getByRole("button", { name: "Retry" }).click();
  await expect(page.getByRole("heading", { name: "Financial overview" })).toBeVisible();

  await page.getByRole("button", { name: "Switch to dark mode" }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await page.getByRole("button", { name: "Switch to light mode" }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");

  for (const viewport of [
    { width: 390, height: 844 },
    { width: 768, height: 1024 },
    { width: 1440, height: 1000 },
  ]) {
    await page.setViewportSize(viewport);
    await expect(page.locator(".app-main")).toHaveCSS(
      "margin-left",
      viewport.width <= 900 ? "0px" : "252px",
    );
    const dimensions = await page.evaluate(() => {
      const clientWidth = document.documentElement.clientWidth;
      const offenders = Array.from(document.querySelectorAll("*"))
        .map((element) => {
          const rect = element.getBoundingClientRect();
          return {
            element: `${element.tagName.toLowerCase()}${element.id ? `#${element.id}` : ""}${typeof element.className === "string" && element.className ? `.${element.className.trim().replaceAll(/\s+/g, ".")}` : ""}`,
            right: Math.round(rect.right),
            width: Math.round(rect.width),
            scrollWidth: element.scrollWidth,
          };
        })
        .filter((element) => element.right > clientWidth + 1)
        .slice(0, 8);
      return {
        clientWidth,
        scrollWidth: document.documentElement.scrollWidth,
        innerWidth: window.innerWidth,
        scrollX: window.scrollX,
        layout: [".app-shell", ".sidebar", ".app-main", ".topbar", ".topbar-left", ".topbar-actions"].map((selector) => {
          const element = document.querySelector(selector);
          if (!element) return { selector, missing: true };
          const rect = element.getBoundingClientRect();
          const style = getComputedStyle(element);
          return {
            selector,
            left: Math.round(rect.left),
            right: Math.round(rect.right),
            width: Math.round(rect.width),
            cssWidth: style.width,
            marginLeft: style.marginLeft,
            transform: style.transform,
          };
        }),
        offenders,
      };
    });
    expect(
      dimensions.scrollWidth,
      `Horizontal overflow at ${viewport.width}px: ${JSON.stringify(dimensions)}`,
    ).toBeLessThanOrEqual(dimensions.clientWidth);
  }
});
