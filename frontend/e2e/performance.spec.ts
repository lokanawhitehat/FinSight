import { expect, test } from "@playwright/test";
import { registerAndSignIn } from "./helpers";

test("records local production dashboard navigation timings", async ({ page }) => {
  await registerAndSignIn(page);
  await page.evaluate(() => performance.clearResourceTimings());
  await page.goto("/dashboard");
  await expect(page.getByRole("heading", { name: "Financial overview" })).toBeVisible();
  const metrics = await page.evaluate(() => {
    const navigation = performance.getEntriesByType(
      "navigation",
    )[0] as PerformanceNavigationTiming;
    const scripts = performance
      .getEntriesByType("resource")
      .filter((entry) => {
        const path = new URL(entry.name).pathname;
        return path.includes("/_next/static/") && path.endsWith(".js");
      }) as PerformanceResourceTiming[];
    return {
      responseStartMs: Math.round(navigation.responseStart),
      domContentLoadedMs: Math.round(navigation.domContentLoadedEventEnd),
      loadEventMs: Math.round(navigation.loadEventEnd),
      javascriptResourceCount: scripts.length,
      javascriptEncodedBytes: scripts.reduce(
        (total, entry) => total + entry.encodedBodySize,
        0,
      ),
    };
  });
  console.log(`BROWSER_PERFORMANCE ${JSON.stringify(metrics)}`);
  expect(metrics.domContentLoadedMs).toBeGreaterThan(0);
  expect(metrics.loadEventMs).toBeGreaterThan(0);
});
