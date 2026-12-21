import { expect, test } from "@playwright/test";

test("older staging API shows saved fixes without unsupported controls", async ({ page }) => {
  test.skip(process.env.TRACEBACK_WEB_BASELINE_API !== "1", "Runs against the baseline staging API capability mode.");
  const device = { id: "5d9e9c92-a5cb-4b9c-b20f-45e305770ef2", label: "Synthetic phone", platform: "android" };
  const points = [
    { id: "a0000000-0000-4000-8000-000000000001", latitude: 1.5, longitude: 12.5, accuracy_m: 25, observed_at: "2026-12-08T10:00:00Z", received_at: "2026-12-08T10:00:03Z", fresh: false },
    { id: "a0000000-0000-4000-8000-000000000002", latitude: 1.6, longitude: 12.6, accuracy_m: 35, observed_at: "2026-12-08T11:00:00Z", received_at: "2026-12-08T11:00:03Z", fresh: false },
  ];
  await page.route("**/api/devices", (route) => route.fulfill({ json: [device] }));
  await page.route("**/api/locations?*", (route) => route.fulfill({ json: { items: points } }));
  await page.context().addCookies([{ name: "traceback_access", value: "synthetic-owner-session", url: "http://localhost:3100", httpOnly: true, sameSite: "Lax" }]);
  await page.goto("/location");
  await expect(page.getByRole("heading", { name: "Synthetic phone" })).toBeVisible();
  await expect(page.getByText(/Remote controls, address lookup, and advanced recovery tools are unavailable/)).toBeVisible();
  await expect(page.getByRole("button", { name: "Ring device" })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Show nearby address" })).toHaveCount(0);
  await page.getByRole("link", { name: "Location history" }).click();
  await expect(page.getByText(/most recent saved fixes only/)).toBeVisible();
  await expect(page.getByRole("button", { name: "Play recorded fixes" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Delete this device’s history" })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Apply range" })).toHaveCount(0);
});
