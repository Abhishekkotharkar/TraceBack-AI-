import { defineConfig, devices } from "@playwright/test";
export default defineConfig({
  testDir: "./tests/e2e",
  fullyParallel: false,
  workers: 1,
  reporter: "list",
  use: { baseURL: process.env.PLAYWRIGHT_BASE_URL || "http://localhost:3100", trace: "retain-on-failure" },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  // Launch Next directly so Playwright can terminate its owned server without
  // leaving an npm wrapper or child process behind on Windows.
  webServer: process.env.PLAYWRIGHT_BASE_URL ? undefined : {
    command: "node ./node_modules/next/dist/bin/next dev --hostname localhost --port 3100",
    url: "http://localhost:3100",
    // A non-empty invalid value prevents Next's dotenv loader from restoring a
    // local QA URL. Web tests must exercise the owner portal, never QA auth.
    env: { TRACEBACK_QA_API_URL: "disabled", TRACEBACK_API_URL: "http://127.0.0.1:8102/", TRACEBACK_NEXT_DIST_DIR: ".next-playwright", NEXT_TELEMETRY_DISABLED: "1" },
    reuseExistingServer: false,
    timeout: 120_000,
    // Use Playwright's process-tree cleanup on Windows, where SIGTERM is unavailable.
    gracefulShutdown: process.platform === "win32" ? undefined : { signal: "SIGTERM", timeout: 5_000 },
  },
});
