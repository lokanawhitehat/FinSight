import { execFileSync } from "node:child_process";
import { resolve } from "node:path";
import { expect, type Page } from "@playwright/test";

const PROJECT_ROOT =
  process.env.FINSIGHT_PROJECT_ROOT ?? resolve(process.cwd(), "..");
const BACKEND_PYTHON = resolve(PROJECT_ROOT, "backend/.venv/bin/python");
const PASSWORD_PREFIX = "FinSight E2E synthetic passphrase";
const MAILPIT_API = "http://127.0.0.1:18025/api/v1";

interface MailpitMessage {
  ID: string;
  To: Array<{ Address?: string }>;
}

interface MailpitMessageDetail {
  Text?: string;
  HTML?: string;
}

async function findEmailActionLink(
  email: string,
  path: "/verify-email" | "/reset-password",
): Promise<string> {
  let actionLink: string | null = null;
  await expect
    .poll(
      async () => {
        const response = await fetch(`${MAILPIT_API}/messages?limit=50`);
        if (!response.ok) return false;
        const result = (await response.json()) as {
          messages?: MailpitMessage[];
        };
        const message = result.messages?.find((item) =>
          item.To?.some(
            (recipient) => recipient.Address?.toLowerCase() === email,
          ),
        );
        if (!message) return false;
        const detailResponse = await fetch(
          `${MAILPIT_API}/message/${encodeURIComponent(message.ID)}`,
        );
        if (!detailResponse.ok) return false;
        const detail = (await detailResponse.json()) as MailpitMessageDetail;
        const body = `${detail.Text ?? ""}\n${detail.HTML ?? ""}`.replace(
          /&amp;/g,
          "&",
        );
        actionLink =
          body.match(/https?:\/\/[^\s"'<>]+/g)?.find((candidate) => {
            try {
              return new URL(candidate).pathname === path;
            } catch {
              return false;
            }
          }) ?? null;
        return actionLink !== null;
      },
      { timeout: 10_000 },
    )
    .toBe(true);
  if (!actionLink) {
    throw new Error(`Mailpit did not provide an email action link for ${path}.`);
  }
  return actionLink;
}

export interface TestAccount {
  email: string;
  password: string;
  displayName: string;
}

export function newTestAccount(displayName = "FinSight Test User"): TestAccount {
  const identifier = crypto.randomUUID();
  return {
    email: `e2e-${identifier}@example.com`,
    password: `${PASSWORD_PREFIX} ${identifier}`,
    displayName,
  };
}

export async function registerAndSignIn(
  page: Page,
  account = newTestAccount(),
): Promise<TestAccount> {
  await page.goto("/register");
  await page.locator("#register-display-name").fill(account.displayName);
  await page.locator("#register-email").fill(account.email);
  await page.locator("#register-password").fill(account.password);
  await page.locator("#register-confirm-password").fill(account.password);
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page.getByRole("status")).toContainText(
    "If the address can be registered, a verification email will be sent.",
  );
  await page.goto(await findEmailActionLink(account.email, "/verify-email"));
  await expect(page.getByRole("status")).toContainText(
    "Email address verified.",
  );
  await page.getByRole("link", { name: "Return to sign in" }).click();
  await signIn(page, account);
  await expect(page.getByRole("heading", { name: "Financial overview" })).toBeVisible();
  return account;
}

export async function requestPasswordRecovery(
  page: Page,
  account: TestAccount,
): Promise<void> {
  await page.goto("/forgot-password");
  await page.getByLabel("Email address").fill(account.email);
  await page.getByRole("button", { name: "Send reset link" }).click();
  await expect(page.getByRole("status")).toContainText(
    "If the address can be used for this request",
  );
  await page.goto(await findEmailActionLink(account.email, "/reset-password"));
}

export async function signIn(page: Page, account: TestAccount): Promise<void> {
  await page.goto("/login");
  await page.locator("#login-email").fill(account.email);
  await page.locator("#login-password").fill(account.password);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page).toHaveURL(/\/dashboard$/);
}

export async function createTransactionsThroughApi(
  page: Page,
  transactions: Array<{
    transaction_date: string;
    transaction_type: "income" | "expense";
    category: string;
    subcategory: string;
    description: string;
    amount_cents: number;
    payment_method: string;
    currency: string;
    transaction_status: "completed" | "pending" | "reversed";
  }>,
): Promise<number[]> {
  return page.evaluate(async (rows) => {
    const apiBase = "http://127.0.0.1:8001/api/v1";
    const sessionResponse = await fetch(`${apiBase}/auth/me`, {
      credentials: "include",
    });
    if (!sessionResponse.ok) {
      throw new Error("Could not read the isolated test session.");
    }
    const session = (await sessionResponse.json()) as { csrf_token: string };
    const statuses: number[] = [];
    for (const row of rows) {
      const response = await fetch(`${apiBase}/transactions`, {
        method: "POST",
        credentials: "include",
        headers: {
          "Content-Type": "application/json",
          "X-CSRF-Token": session.csrf_token,
        },
        body: JSON.stringify(row),
      });
      statuses.push(response.status);
    }
    return statuses;
  }, transactions);
}

export function expireTestAccountSessions(email: string): void {
  execFileSync(
    BACKEND_PYTHON,
    [resolve(PROJECT_ROOT, "scripts/test_database.py"), "expire-session", email],
    {
      cwd: PROJECT_ROOT,
      env: { ...process.env, POSTGRES_DB: "finsight_test" },
      stdio: "pipe",
    },
  );
}
