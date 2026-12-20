import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";
import {
  createTransactionsThroughApi,
  newTestAccount,
  registerAndSignIn,
  signIn,
} from "./helpers";

test("isolates financial data and refreshes other tabs after account changes", async ({
  browser,
  page,
}) => {
  const accountA = await registerAndSignIn(
    page,
    newTestAccount("Isolated Account A"),
  );
  const description = "Private synthetic record for account A";
  expect(
    await createTransactionsThroughApi(page, [
      {
        transaction_date: new Date().toISOString().slice(0, 10),
        transaction_type: "expense",
        category: "Groceries",
        subcategory: "Synthetic test",
        description,
        amount_cents: 2_500,
        payment_method: "Debit Card",
        currency: "USD",
        transaction_status: "completed",
      },
    ]),
  ).toEqual([201]);
  const transactionId = await page.evaluate(async () => {
    const response = await fetch(
      "http://127.0.0.1:8001/api/v1/transactions?page=1&page_size=1",
      { credentials: "include" },
    );
    const result = (await response.json()) as {
      items: Array<{ transaction_id: string }>;
    };
    return result.items[0]?.transaction_id;
  });
  expect(transactionId).toBeTruthy();

  const isolatedContext = await browser.newContext();
  const isolatedPage = await isolatedContext.newPage();
  const accountB = await registerAndSignIn(
    isolatedPage,
    newTestAccount("Isolated Account B"),
  );
  await isolatedPage.getByRole("button", { name: "Sign out" }).click();
  await expect(isolatedPage).toHaveURL(/\/login$/);
  await isolatedContext.close();

  const secondTab = await page.context().newPage();
  await secondTab.goto("/dashboard");
  await expect(
    secondTab.getByRole("group", { name: `Signed in as ${accountA.displayName}` }),
  ).toBeVisible();
  await secondTab.getByRole("button", { name: "Sign out" }).click();
  await expect(secondTab).toHaveURL(/\/login$/);
  await expect(page).toHaveURL(/\/login$/);

  await signIn(secondTab, accountB);
  await expect(
    page.getByRole("group", { name: `Signed in as ${accountB.displayName}` }),
  ).toBeVisible();
  await page.goto("/transactions");
  await expect(page.getByText("No transactions found")).toBeVisible();
  const crossAccountStatus = await page.evaluate(async (id) => {
    const response = await fetch(
      `http://127.0.0.1:8001/api/v1/transactions/${encodeURIComponent(id)}`,
      { credentials: "include" },
    );
    return response.status;
  }, transactionId);
  expect(crossAccountStatus).toBe(404);
  await secondTab.close();
});

test("passes automated accessibility checks on login and the dashboard", async ({
  page,
}) => {
  await page.goto("/login");
  const loginAudit = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
    .analyze();
  expect(loginAudit.violations).toEqual([]);

  await registerAndSignIn(page);
  const dashboardAudit = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
    .analyze();
  expect(dashboardAudit.violations).toEqual([]);

  for (const route of [
    "/forgot-password",
    "/verify-email",
    "/reset-password?token=synthetic-test-token",
  ]) {
    await page.goto(route);
    const audit = await new AxeBuilder({ page })
      .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
      .analyze();
    expect(audit.violations, route).toEqual([]);
  }

  await page.goto("/login");
  await page.getByRole("link", { name: "Skip to content" }).focus();
  await expect(page.getByRole("link", { name: "Skip to content" })).toBeFocused();
});

test("serves nonce-based CSP and security headers for production pages", async ({
  page,
}) => {
  const response = await page.goto("/login");
  expect(response).not.toBeNull();
  const headers = response!.headers();
  const policy = headers["content-security-policy"];
  expect(policy).toContain("script-src 'self' 'nonce-");
  expect(policy).toContain("'strict-dynamic'");
  expect(policy).not.toContain("'unsafe-eval'");
  expect(policy).toContain("frame-ancestors 'none'");
  expect(headers["x-content-type-options"]).toBe("nosniff");
  expect(headers["x-frame-options"]).toBe("DENY");
  expect(headers["strict-transport-security"]).toContain("max-age=31536000");
  expect(headers["cache-control"]).toContain("no-store");
  const nonceMatch = policy.match(/'nonce-([^']+)'/);
  expect(nonceMatch?.[1]).toBeTruthy();
  const hasMatchingScriptNonce = await page.locator("script").evaluateAll(
    (scripts, expectedNonce) =>
      scripts.some(
        (script) => (script as HTMLScriptElement).nonce === expectedNonce,
      ),
    nonceMatch![1],
  );
  expect(hasMatchingScriptNonce).toBe(true);
});
