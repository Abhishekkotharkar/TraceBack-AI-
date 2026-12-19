import { defineConfig, devices } from "@playwright/test";

const useProductionServer = process.env.PLAYWRIGHT_USE_PRODUCTION_SERVER === "1";
const testServerUrl = "http://127.0.0.1:3100";

export default defineConfig({
  testDir: "./tests/e2e",
  fullyParallel: false,
  workers: 1,
  reporter: [["list"], ["json", { outputFile: "test-results/e2e-results.json" }]],
  use: { baseURL: process.env.PLAYWRIGHT_BASE_URL || testServerUrl, trace: "retain-on-failure" },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  // CI opts into the standalone artifact built earlier in the workflow. Local
  // runs keep their isolated Next dev output and never reuse a user's server.
  webServer: process.env.PLAYWRIGHT_BASE_URL ? undefined : {
    command: useProductionServer
      ? "node .next/standalone/server.js"
      : "node ./node_modules/next/dist/bin/next dev --hostname 127.0.0.1 --port 3100",
    url: testServerUrl,
    // A non-empty invalid value prevents Next's dotenv loader from restoring a
    // local QA URL. Web tests must exercise the owner portal, never QA auth.
    env: {
      HOSTNAME: "127.0.0.1",
      PORT: "3100",
      TRACEBACK_QA_API_URL: "disabled",
      TRACEBACK_API_URL: "http://127.0.0.1:8102/",
      ...(useProductionServer ? {} : { TRACEBACK_NEXT_DIST_DIR: ".next-playwright" }),
      NEXT_TELEMETRY_DISABLED: "1",
    },
    reuseExistingServer: false,
    timeout: 120_000,
    // Use Playwright's process-tree cleanup on Windows, where SIGTERM is unavailable.
    gracefulShutdown: process.platform === "win32" ? undefined : { signal: "SIGTERM", timeout: 5_000 },
  },
});
