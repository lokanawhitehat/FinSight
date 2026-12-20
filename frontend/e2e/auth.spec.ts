import { expect, test } from "@playwright/test";
import {
  expireTestAccountSessions,
  requestPasswordRecovery,
  registerAndSignIn,
  signIn,
} from "./helpers";

test("registers an empty account, protects routes, and signs out safely", async ({
  page,
}) => {
  const account = await registerAndSignIn(page);
  await expect(page.getByText("No transactions match the current dashboard filters.")).toBeVisible();
  await expect(page.getByRole("group", { name: `Signed in as ${account.displayName}` })).toBeVisible();

  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page).toHaveURL(/\/login$/);
  await page.goto("/dashboard");
  await expect(page).toHaveURL(/\/login$/);

  await page.locator("#login-email").fill(account.email);
  await page.locator("#login-password").fill("wrong-passphrase-for-this-test");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.locator(".auth-error")).toContainText(
    "Email or password is incorrect.",
  );
  await signIn(page, account);
  await expect(page.getByRole("heading", { name: "Financial overview" })).toBeVisible();
});

test("expires a database session and redirects the protected workspace", async ({
  page,
}) => {
  const account = await registerAndSignIn(page);
  expireTestAccountSessions(account.email);

  await page.reload();
  await expect(page).toHaveURL(/\/login$/);
  await expect(page.getByRole("heading", { name: "Welcome back" })).toBeVisible();
  await signIn(page, account);
});

test("changes the password without losing the current session", async ({ page }) => {
  const account = await registerAndSignIn(page);
  const nextPassword = `${account.password} updated`;
  await page.goto("/settings");
  await page.locator("#current-password").fill(account.password);
  await page.locator("#new-password").fill(nextPassword);
  await page.locator("#confirm-new-password").fill(nextPassword);
  await page.getByRole("button", { name: "Change password" }).click();

  await expect(page.locator(".auth-success-message")).toContainText(
    "Your password has been changed.",
  );
  await expect(page.getByRole("group", { name: `Signed in as ${account.displayName}` })).toBeVisible();

  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page).toHaveURL(/\/login$/);
  await page.locator("#login-email").fill(account.email);
  await page.locator("#login-password").fill(account.password);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.locator(".auth-error")).toContainText(
    "Email or password is incorrect.",
  );
  await signIn(page, { ...account, password: nextPassword });
});

test("recovers an account using the expiring email link and requires the new password", async ({
  page,
}) => {
  const account = await registerAndSignIn(page);
  const resetPassword = `${account.password} recovered`;
  await requestPasswordRecovery(page, account);
  await page
    .getByRole("textbox", { name: "New password", exact: true })
    .fill(resetPassword);
  await page
    .getByRole("textbox", { name: "Confirm new password", exact: true })
    .fill(resetPassword);
  await page.getByRole("button", { name: "Update password" }).click();
  await expect(page.getByRole("status")).toContainText("Password updated.");
  await expect
    .poll(() =>
      page.evaluate(async () => {
        const response = await fetch(
          "http://127.0.0.1:8001/api/v1/auth/me",
          { credentials: "include" },
        );
        return response.status;
      }),
    )
    .toBe(401);
  await page.getByRole("link", { name: "Continue to sign in" }).click();
  await expect(page).toHaveURL(/\/login$/);

  await page.locator("#login-email").fill(account.email);
  await page.locator("#login-password").fill(account.password);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.locator(".auth-error")).toContainText(
    "Email or password is incorrect.",
  );
  await signIn(page, { ...account, password: resetPassword });
});
