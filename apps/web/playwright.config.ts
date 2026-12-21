import { defineConfig, devices } from "@playwright/test";

const testServerUrl = "http://localhost:3100";

export default defineConfig({
  testDir: "./tests/e2e",
  fullyParallel: false,
  workers: 1,
  expect: { timeout: 15_000 },
  reporter: [["list"], ["json", { outputFile: "test-results/e2e-results.json" }]],
  use: { baseURL: process.env.PLAYWRIGHT_BASE_URL || testServerUrl, trace: "retain-on-failure" },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  // E2E uses its own isolated Next server. The production build is checked
  // separately; its HTTPS-only origin guard requires a trusted TLS proxy.
  webServer: process.env.PLAYWRIGHT_BASE_URL ? undefined : {
    command: "node ./node_modules/next/dist/bin/next dev --hostname 127.0.0.1 --port 3100",
    url: testServerUrl,
    // A non-empty invalid value prevents Next's dotenv loader from restoring a
    // local QA URL. Web tests must exercise the owner portal, never QA auth.
    env: {
      HOSTNAME: "127.0.0.1",
      PORT: "3100",
      TRACEBACK_QA_API_URL: "disabled",
      TRACEBACK_API_URL: "http://127.0.0.1:8102/",
      TRACEBACK_WEB_BASELINE_API: process.env.TRACEBACK_WEB_BASELINE_API || "0",
      TRACEBACK_NEXT_DIST_DIR: ".next-playwright",
      NODE_OPTIONS: `${process.env.NODE_OPTIONS || ""} --max-old-space-size=2048`.trim(),
      NEXT_TELEMETRY_DISABLED: "1",
    },
    reuseExistingServer: false,
    timeout: 120_000,
    // Use Playwright's process-tree cleanup on Windows, where SIGTERM is unavailable.
    gracefulShutdown: process.platform === "win32" ? undefined : { signal: "SIGTERM", timeout: 5_000 },
  },
});
