import { resolve } from "node:path";
import { defineConfig, devices } from "@playwright/test";

const frontendPort = 3001;
const backendPort = 8001;
const frontendUrl = `http://127.0.0.1:${frontendPort}`;
const backendUrl = `http://127.0.0.1:${backendPort}`;

export default defineConfig({
  testDir: "./e2e",
  fullyParallel: false,
  workers: 1,
  forbidOnly: Boolean(process.env.CI),
  retries: 0,
  reporter: [["list"]],
  timeout: 45_000,
  expect: { timeout: 8_000 },
  use: {
    baseURL: frontendUrl,
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
    video: "retain-on-failure",
    ...devices["Desktop Chrome"],
  },
  projects: [
    {
      name: "chromium",
      use: { ...devices["Desktop Chrome"] },
    },
  ],
  webServer: [
    {
      command:
        "../backend/.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8001",
      cwd: resolve(process.cwd(), "../backend"),
      url: `${backendUrl}/api/v1/health`,
      reuseExistingServer: false,
      timeout: 120_000,
      env: {
        APP_ENVIRONMENT: "development",
        AUTH_RATE_LIMIT_SECRET: "isolated-e2e-rate-limit-secret-change-me",
        EMAIL_BASE_URL: frontendUrl,
        SMTP_HOST: "127.0.0.1",
        SMTP_PORT: "11025",
        SMTP_STARTTLS: "false",
        POSTGRES_DB: "finsight_test",
        POSTGRES_HOST: "localhost",
        POSTGRES_PORT: "5433",
        CORS_ORIGINS: JSON.stringify([frontendUrl]),
      },
    },
    {
      command: "npm run start -- --port 3001",
      cwd: process.cwd(),
      url: `${frontendUrl}/login`,
      reuseExistingServer: false,
      timeout: 120_000,
      env: {
        NEXT_PUBLIC_FINSIGHT_API_URL: `${backendUrl}/api/v1`,
        NEXT_DIST_DIR: process.env.NEXT_DIST_DIR ?? ".next",
      },
    },
  ],
});
