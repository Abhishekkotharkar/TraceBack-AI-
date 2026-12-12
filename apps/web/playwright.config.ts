import { defineConfig, devices } from "@playwright/test";
export default defineConfig({
  testDir: "./tests/e2e",
  fullyParallel: false,
  workers: 1,
  reporter: "list",
  use: { baseURL: "http://localhost:3100", trace: "retain-on-failure" },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  // Launch Next directly so Playwright can terminate its owned server without
  // leaving an npm wrapper or child process behind on Windows.
  webServer: { command: "node ./node_modules/next/dist/bin/next dev --hostname localhost --port 3100", url: "http://localhost:3100", env: { TRACEBACK_QA_API_URL: "" }, reuseExistingServer: !process.env.CI, timeout: 120_000, gracefulShutdown: { signal: "SIGTERM", timeout: 5_000 } },
});
