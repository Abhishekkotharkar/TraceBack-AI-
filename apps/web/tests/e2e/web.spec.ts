import { test, expect } from "@playwright/test";

test("one recovery portal offers owner sign-in and registration", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: /find your phone/i })).toBeVisible();
  await expect(page.getByText(/last server-synced location/i)).toBeVisible();
  await page.goto("/login");
  await expect(page.getByText(/LOCAL QA PORTAL|OWNER PORTAL/i)).toHaveCount(0);
  await expect(page.getByRole("heading", { name: /find your phone/i })).toBeVisible();
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page.getByRole("heading", { name: /create your account/i })).toBeVisible();
  await expect(page.getByLabel("Confirm password")).toBeVisible();
  await page.getByRole("button", { name: "Phone OTP" }).click();
  await expect(page.getByLabel("Mobile number")).toBeVisible();
});

test("failed password sign-in shows a clear message and keeps the email for correction", async ({ page }) => {
  await page.route("**/api/auth/password", (route) => route.fulfill({ status: 401, json: { error: "Email or password is incorrect." } }));
  await page.goto("/login");
  await page.getByLabel("Email address").fill("login-check@example.invalid");
  await page.getByLabel("Password").fill("synthetic-invalid-password");
  await page.getByRole("button", { name: "Sign in securely" }).click();
  await expect(page.locator('p[role="alert"]')).toHaveText("Email or password is incorrect.");
  await expect(page.getByLabel("Email address")).toHaveValue("login-check@example.invalid");
  await expect(page).toHaveURL(/\/login$/);
});

test("public demo is isolated, clearly synthetic, and uses no account or API", async ({ page, context }) => {
  const apiRequests: string[] = [];
  page.on("request", (request) => {
    if (request.url().includes("/api/")) apiRequests.push(request.url());
  });
  await page.goto("/demo");
  await expect(page.getByRole("heading", { name: "Recovery, with clarity." })).toBeVisible();
  await expect(page.getByText(/synthetic demo.*no account required/i)).toBeVisible();
  await expect(page.getByText(/fictional/i).first()).toBeVisible();
  await expect(page.getByText("Illustrative location · no coordinates")).toBeVisible();
  await expect(page.getByRole("button").filter({ hasText: "Demo tablet" })).toBeVisible();
  await page.getByRole("button", { name: "Preview ring command" }).click();
  await expect(page.getByRole("status")).toHaveText("Demo only. No device was contacted.");
  await page.getByRole("button").filter({ hasText: "Demo tablet" }).click();
  await expect(page.getByRole("heading", { name: "Demo tablet" })).toBeVisible();
  expect(apiRequests).toEqual([]);
  expect((await context.cookies()).some((cookie) => cookie.name === "traceback_access")).toBe(false);
});

test("guest recovery still requires the phone owner to authenticate", async ({ page }) => {
  await page.goto("/login?guest=1");
  await expect(page.getByRole("heading", { name: /help a friend recover their phone/i })).toBeVisible();
  await expect(page.getByText(/owner must sign in with their own account/i)).toBeVisible();
  await expect(page.getByRole("button", { name: /continue as phone owner/i })).toBeVisible();
});

test("found-phone guidance does not expose owner data", async ({ page }) => {
  await page.goto("/found-phone");
  await expect(page.getByRole("heading", { name: /found a phone/i })).toBeVisible();
  await expect(page.getByText(/finder cannot search for a device/i)).toBeVisible();
});

test("single location portal requires owner authentication before showing devices", async ({ page }) => {
  const response = await page.request.get("/location", { maxRedirects: 0 });
  expect(response.status()).toBe(307);
  expect(new URL(response.headers().location, response.url()).pathname).toBe("/login");
  await page.goto("/location");
  await expect(page).toHaveURL(/\/login$/);
  await expect(page.getByRole("heading", { name: /find your phone/i })).toBeVisible();
  await expect(page.getByText("Registered devices")).toHaveCount(0);
});

test("owner map loads tiles automatically and renders only the mocked API report", async ({ page }) => {
  await page.route("**/api/devices", (route) => route.fulfill({ json: [{ id: "5d9e9c92-a5cb-4b9c-b20f-45e305770ef2", label: "QA test phone", platform: "android" }] }));
  await page.route("**/api/locations?*", (route) => route.fulfill({ json: { items: [{ id: "a0000000-0000-4000-8000-000000000001", latitude: 37.7749, longitude: -122.4194, accuracy_m: 35, observed_at: "2026-12-08T10:00:00Z", received_at: "2026-12-08T10:00:03Z", fresh: false }], latest_telemetry: null, retention_days: 7 } }));
  const styleRequests: string[] = [];
  await page.route("https://tiles.openfreemap.org/styles/liberty**", async (route) => {
    styleRequests.push(route.request().url());
    await route.fulfill({ json: { version: 8, name: "test style", sources: {}, layers: [{ id: "background", type: "background", paint: { "background-color": "#eaf0f1" } }] } });
  });

  await setSyntheticOwnerSession(page);
  await page.goto("/location");
  await expect(page.getByRole("heading", { name: "Find your phone", exact: true })).toBeVisible();
  await expect(page.getByText("Last seen", { exact: true })).toBeVisible();
  await expect(page.getByText("Accuracy ±35 m", { exact: true })).toBeVisible();
  await expect(page.getByText(/Last Known Location · one server-recorded observation/)).toBeVisible();
  await expect(page.getByText(/Map tiles load automatically from OpenFreeMap/)).toBeVisible();
  await expect(page.locator(".maplibregl-canvas")).toBeVisible({ timeout: 15000 });
  await expect(page.getByRole("button", { name: "Center on selected device" })).toBeVisible();
  expect(styleRequests).toHaveLength(1);
  expect(styleRequests[0]).not.toContain("5d9e9c92-a5cb-4b9c-b20f-45e305770ef2");
  expect(styleRequests[0]).not.toContain("37.7749");
  expect(styleRequests[0]).not.toContain("-122.4194");
});

test("owner with no server report sees Not synced and no map marker", async ({ page }) => {
  await page.route("**/api/devices", (route) => route.fulfill({ json: [{ id: "5d9e9c92-a5cb-4b9c-b20f-45e305770ef2", label: "QA test phone", platform: "android" }] }));
  await page.route("**/api/locations?*", (route) => route.fulfill({ json: { items: [], latest_telemetry: null, retention_days: 7 } }));
  await setSyntheticOwnerSession(page);
  await page.goto("/location");
  await expect(page.getByText("Not synced")).toBeVisible();
  await expect(page.locator(".maplibregl-canvas")).toHaveCount(0);
});

test("protected owner route redirects unauthenticated visitors", async ({ page }) => {
  const response = await page.request.get("/dashboard", { maxRedirects: 0 });
  expect(response.status()).toBe(307);
  const destination = new URL(response.headers().location, response.url());
  expect(destination.origin).toBe(new URL(response.url()).origin);
  expect(destination.pathname).toBe("/login");
  await page.goto("/dashboard");
  await expect(page).toHaveURL(/\/login$/);
  await page.goto("/retailer");
  await expect(page).toHaveURL(/\/login$/);
  const locationResponse = await page.request.get("/location", { maxRedirects: 0 });
  expect(locationResponse.status()).toBe(307);
  const locationDestination = new URL(locationResponse.headers().location, locationResponse.url());
  expect(locationDestination.origin).toBe(new URL(locationResponse.url()).origin);
  expect(locationDestination.pathname).toBe("/login");
  const historyResponse = await page.request.get("/history", { maxRedirects: 0 });
  expect(historyResponse.status()).toBe(307);
  const historyDestination = new URL(historyResponse.headers().location, historyResponse.url());
  expect(historyDestination.origin).toBe(new URL(historyResponse.url()).origin);
  expect(historyDestination.pathname).toBe("/login");
});

test("admin entry uses the same login and exposes no anonymous admin data", async ({ request, page }) => {
  const pageResponse = await request.get("/admin", { maxRedirects: 0 });
  expect(pageResponse.status()).toBe(307);
  const destination = new URL(pageResponse.headers().location, pageResponse.url());
  expect(destination.pathname).toBe("/login");
  expect(destination.origin).toBe(new URL(pageResponse.url()).origin);
  expect((await request.get("/api/admin/overview")).status()).toBe(401);
  await page.goto(destination.toString());
  await expect(page.getByRole("heading", { name: /find your phone/i })).toBeVisible();
});

test("same sign-in routes administrators only when the server reports the admin role", async ({ page }) => {
  await page.route("**/api/auth/password", (route) => route.fulfill({
    status: 200,
    headers: { "content-type": "application/json", "set-cookie": "traceback_access=admin-test; Path=/; HttpOnly; SameSite=Lax" },
    body: JSON.stringify({ signed_in: true }),
  }));
  await page.route("**/api/auth/security-status", (route) => route.fulfill({ json: { is_admin: true } }));
  await page.route("**/admin", (route) => route.fulfill({ status: 200, contentType: "text/html", body: "<h1>Administrator portal</h1>" }));
  await page.goto("/login");
  await page.getByLabel("Email address").fill("administrator@example.test");
  await page.getByLabel("Password").fill("test-password");
  await page.getByRole("button", { name: "Sign in securely" }).click();
  await expect(page).toHaveURL(/\/admin$/);
});

test("admin query parameters cannot give an ordinary account administrator navigation", async ({ page }) => {
  await page.route("**/api/auth/password", (route) => route.fulfill({
    status: 200,
    headers: { "content-type": "application/json", "set-cookie": "traceback_access=user-test; Path=/; HttpOnly; SameSite=Lax" },
    body: JSON.stringify({ signed_in: true }),
  }));
  await page.route("**/api/auth/security-status", (route) => route.fulfill({ json: { is_admin: false } }));
  await page.route("**/api/devices", (route) => route.fulfill({ status: 401, json: { error: "Sign in required." } }));
  await page.goto("/login?next=admin");
  await page.getByLabel("Email address").fill("owner@example.test");
  await page.getByLabel("Password").fill("test-password");
  await page.getByRole("button", { name: "Sign in securely" }).click();
  await expect(page).toHaveURL(/\/location$/);
});

test("browser security headers are present and no-store recovery stays protected", async ({ page }) => {
  const response = await page.goto("/");
  expect(response?.headers()["content-security-policy"]).toContain("frame-ancestors 'none'");
  expect(response?.headers()["x-content-type-options"]).toBe("nosniff");
  expect(response?.headers()["permissions-policy"]).toContain("geolocation=()");
});

test("retailer API refuses unauthenticated access and malformed checks", async ({ request }) => {
  const account = await request.get("/api/retailer/account");
  expect(account.status()).toBe(401);
  const check = await request.post("/api/retailer/device-checks", { data: { token: "bad", imei: "123" } });
  expect(check.status()).toBe(422);
});

test("OTP server route rejects malformed phone numbers", async ({ request }) => {
  const response = await request.post("/api/auth/otp", { data: { phone: "123" } });
  expect(response.status()).toBe(422);
});

test("OTP verify rejects malformed challenges", async ({ request }) => {
  const response = await request.post("/api/auth/verify", { data: { challenge_id: "bad", code: "12" } });
  expect(response.status()).toBe(422);
});

const ownerDevice = { id: "5d9e9c92-a5cb-4b9c-b20f-45e305770ef2", label: "Owner phone", platform: "android" };
const savedPoint = { id: "a0000000-0000-4000-8000-000000000001", latitude: 1.5, longitude: 12.5, accuracy_m: 32, observed_at: "2026-12-08T10:00:00Z", received_at: "2026-12-08T10:00:04Z", source: "fused", fresh: false };

async function setSyntheticOwnerSession(page: import("@playwright/test").Page) {
  await page.context().addCookies([{ name: "traceback_access", value: "synthetic-owner-session", url: process.env.PLAYWRIGHT_BASE_URL || "http://localhost:3100", httpOnly: true, sameSite: "Lax" }]);
}

test("normal owner session hides the map on consent withdrawal and restores it after consent returns", async ({ page }) => {
  let revoked = false;
  let qaCalls = 0;
  await page.route("**/api/qa/**", (route) => { qaCalls++; return route.fulfill({ status: 401, json: {} }); });
  await page.route("**/api/devices", (route) => route.fulfill({ json: [ownerDevice] }));
  await page.route("**/api/locations?*", (route) => revoked
    ? route.fulfill({ status: 403, json: { detail: { code: "location_consent_required", message: "Location consent was revoked or has not been granted." } } })
    : route.fulfill({ json: { items: [savedPoint], connection_status: "online", last_contact_at: "2026-12-08T10:00:04Z", latest_telemetry: { battery_percent: 42, charging: false, network_type: "wifi", observed_at: savedPoint.observed_at, received_at: "2026-12-08T10:00:04Z", fresh: false } } }));
  await setSyntheticOwnerSession(page);
  await page.goto("/location");
  await expect(page.getByText("1.500000, 12.500000")).toBeVisible();
  await expect(page.getByText("42% · older report · Not charging", { exact: true })).toBeVisible();
  await expect(page.getByRole("button", { name: "Refresh device and location" })).toBeVisible();
  await expect(page.getByText(/Online at last contact/)).toBeVisible({ timeout: 15_000 });
  await expect(page.getByText("POLLING", { exact: true })).toBeVisible();
  await expect(page.getByText("fused", { exact: true })).toBeVisible();
  await expect(page.getByText("Last seen", { exact: true })).toBeVisible();
  revoked = true;
  await page.getByRole("button", { name: "Refresh device and location" }).click();
  await expect(page.getByText(/Location consent was revoked/)).toBeVisible();
  await expect(page.getByText("Restore sharing from the enrolled phone")).toBeVisible();
  await expect(page.getByText("1.500000, 12.500000")).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Load map tiles" })).toHaveCount(0);
  revoked = false;
  await page.getByRole("button", { name: "Refresh device and location" }).click();
  await expect(page.getByText("Location consent was revoked or has not been granted.")).toHaveCount(0);
  await expect(page.getByText("1.500000, 12.500000")).toBeVisible();
  expect(qaCalls).toBe(0);
});

test("owner dashboard exposes an opt-in nearby address lookup, directions, and theme controls", async ({ page }) => {
  let geocoderCalls = 0;
  await page.route("**/api/devices", (route) => route.fulfill({ json: [ownerDevice] }));
  await page.route("**/api/locations?*", (route) => route.fulfill({ json: { items: [savedPoint], connection_status: "online", latest_telemetry: null } }));
  await page.route("**/api/locations/address?*", (route) => {
    geocoderCalls++;
    return route.fulfill({ json: { address: "Sample mapped street, Example City", provider: "https://nominatim.openstreetmap.org/reverse", attribution: "© OpenStreetMap contributors", approximate: true } });
  });
  await page.route("https://tiles.openfreemap.org/styles/liberty**", (route) => route.fulfill({ json: { version: 8, name: "test style", sources: {}, layers: [{ id: "background", type: "background", paint: { "background-color": "#eaf0f1" } }] } }));
  await setSyntheticOwnerSession(page);
  await page.goto("/location", { waitUntil: "domcontentloaded" });
  await expect(page.getByRole("button", { name: "Refresh device and location" })).toBeVisible();
  await expect(page.getByText(/Online at last contact/)).toBeVisible({ timeout: 15_000 });
  await expect(page.getByText(/Only when you choose lookup, TraceBack resolves this selected saved point/)).toBeVisible();
  expect(geocoderCalls).toBe(0);
  const directions = page.getByRole("link", { name: "Get directions" });
  await expect(directions).toHaveAttribute("href", /google\.com\/maps\/dir.*destination=1\.5%2C12\.5/);
  await page.getByRole("button", { name: "Show nearby address" }).click();
  await expect(page.getByText("Sample mapped street, Example City")).toBeVisible();
  await expect(page.getByText(/OpenStreetMap contributors/)).toBeVisible();
  expect(geocoderCalls).toBe(1);
  await page.getByRole("button", { name: "Switch to dark theme" }).click();
  await expect(page.locator("main")).toHaveAttribute("data-theme", "dark");
  await expect(page.getByRole("button", { name: "Switch to light theme" })).toBeVisible();
});

test("selection does not retain the previous phone report and a failed refresh hides coordinates", async ({ page }) => {
  const secondId = "6d9e9c92-a5cb-4b9c-b20f-45e305770ef3";
  let failed = false;
  await page.route("**/api/devices", (route) => route.fulfill({ json: [ownerDevice, { ...ownerDevice, id: secondId, label: "Second phone" }] }));
  await page.route("**/api/locations?*", (route) => {
    if (failed) return route.fulfill({ status: 502, json: { error: "Recovery service is unavailable." } });
    const other = route.request().url().includes(secondId);
    return route.fulfill({ json: { items: other ? [] : [savedPoint], latest_telemetry: null } });
  });
  await setSyntheticOwnerSession(page);
  await page.goto("/location");
  await expect(page.getByText("1.500000, 12.500000")).toBeVisible();
  await page.getByRole("combobox", { name: "Device", exact: true }).selectOption(secondId);
  await expect(page.getByText("Not synced", { exact: true })).toBeVisible();
  await expect(page.getByText("1.500000, 12.500000")).toHaveCount(0);
  await page.getByRole("combobox", { name: "Device", exact: true }).selectOption(ownerDevice.id);
  await expect(page.getByText("1.500000, 12.500000")).toBeVisible();
  failed = true;
  await page.getByRole("button", { name: "Refresh device and location" }).click();
  await expect(page.getByRole("alert").getByText("Recovery service is unavailable.", { exact: true })).toBeVisible();
  await expect(page.getByText("1.500000, 12.500000")).toHaveCount(0);
});

test("offline browser hides the report and explains reconnection", async ({ page, context }) => {
  await page.route("**/api/devices", (route) => route.fulfill({ json: [ownerDevice] }));
  await page.route("**/api/locations?*", (route) => route.fulfill({ json: { items: [savedPoint] } }));
  await setSyntheticOwnerSession(page);
  await page.goto("/location");
  await expect(page.getByText("1.500000, 12.500000")).toBeVisible();
  await context.setOffline(true);
  await expect(page.getByText(/Offline — reconnect this browser to check the saved report/)).toBeVisible();
  await expect(page.getByText("1.500000, 12.500000")).toHaveCount(0);
});

test("history filters, retention and deletion use owner-authorized recovery APIs", async ({ page }) => {
  const fixes = [
    { id: "a0000000-0000-4000-8000-000000000001", latitude: 18.51, longitude: 73.81, accuracy_m: 14, observed_at: "2026-12-08T09:00:00Z", received_at: "2026-12-08T09:00:02Z", fresh: false, source: "fused" },
    { id: "a0000000-0000-4000-8000-000000000002", latitude: 18.52, longitude: 73.82, accuracy_m: 22, observed_at: "2026-12-08T10:00:00Z", received_at: "2026-12-08T10:00:02Z", fresh: false, source: "fused" },
  ];
  const forwarded: { method: string; url: string; body?: unknown }[] = [];
  let activeRetention = 7;
  await page.route("**/api/devices", (route) => route.fulfill({ json: [ownerDevice] }));
  await page.route("**/api/locations**", async (route) => {
    const request = route.request();
    const bodyText = request.postData();
    forwarded.push({ method: request.method(), url: request.url(), ...(bodyText ? { body: JSON.parse(bodyText) as unknown } : {}) });
    if (request.method() === "DELETE") return route.fulfill({ json: { deleted_locations: 2, deleted_telemetry: 2 } });
    if (request.method() === "PUT") {
      activeRetention = Number((JSON.parse(bodyText || "{}") as { retention_days?: number }).retention_days || 7);
      return route.fulfill({ json: { retention_days: activeRetention, max_retention_days: 7 } });
    }
    return route.fulfill({ json: { items: fixes, retention_days: activeRetention, next_cursor: null, latest_telemetry: null } });
  });
  page.on("dialog", (dialog) => dialog.accept());
  await setSyntheticOwnerSession(page);
  await page.goto("/location");
  await expect(page.getByRole("heading", { name: "Location history", exact: true })).toBeVisible();
  await expect(page.getByRole("button", { name: "Play recorded fixes" })).toBeEnabled();
  await expect(page.getByLabel("Playback position")).toHaveAttribute("max", "1");
  await expect(page.getByRole("button", { name: "1x" })).toHaveAttribute("aria-pressed", "true");
  await page.getByRole("button", { name: "2x" }).click();
  await expect(page.getByRole("button", { name: "2x" })).toHaveAttribute("aria-pressed", "true");
  await expect(page.getByText("Accuracy ±14 m", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: /22 m/ }).click();
  await expect(page.getByText(/Fix 2 of 2/)).toBeVisible();
  await expect(page.getByRole("application", { name: /18\.52000, 73\.82000/ })).toBeVisible();
  await page.getByRole("button", { name: "5x" }).click();
  await expect(page.getByRole("button", { name: "5x" })).toHaveAttribute("aria-pressed", "true");
  // Keep the two-fix playback window long enough to observe the pause state;
  // speed button selection is covered above.
  await page.getByRole("button", { name: "1x" }).click();
  await page.getByRole("button", { name: "Play recorded fixes" }).click();
  await expect(page.getByRole("button", { name: "Pause playback" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Play recorded fixes" })).toBeVisible({ timeout: 10_000 });
  await expect(page.getByLabel("Playback position")).toHaveValue("1");
  await page.getByLabel("From", { exact: true }).fill("2026-12-08T08:00");
  await page.getByLabel("To", { exact: true }).fill("2026-12-08T11:00");
  await page.getByRole("button", { name: "Apply range" }).click();
  await expect.poll(() => forwarded.some((item) => item.url.includes("start_at=") && item.url.includes("end_at="))).toBe(true);
  await page.getByLabel("Keep location history").selectOption("3");
  await expect.poll(() => forwarded.some((item) => item.method === "PUT" && JSON.stringify(item.body).includes("3"))).toBe(true);
  await expect(page.getByRole("button", { name: "Delete this device’s history" })).toBeEnabled();
  await page.getByRole("button", { name: "Delete this device’s history" }).click();
  await expect.poll(() => forwarded.some((item) => item.method === "DELETE")).toBe(true);
  await expect(page.getByText("History deleted", { exact: true })).toBeVisible();
  expect(forwarded.some((item) => new URL(item.url).searchParams.has("device_id"))).toBe(true);
});

test("dedicated history uses owner reports and disables playback with one saved point", async ({ page }) => {
  const singleFix = { id: "a0000000-0000-4000-8000-000000000003", latitude: 18.53, longitude: 73.83, accuracy_m: 18, observed_at: "2026-12-08T11:00:00Z", received_at: "2026-12-08T11:00:04Z", fresh: false, source: "fused" };
  const rangeQueries: URL[] = [];
  await page.route("**/api/devices", (route) => route.fulfill({ json: [ownerDevice] }));
  await page.route("**/api/locations?*", (route) => {
    const url = new URL(route.request().url());
    if (url.searchParams.has("start_at")) {
      rangeQueries.push(url);
      return route.fulfill({ json: { items: [], retention_days: 7 } });
    }
    return route.fulfill({ json: { items: [singleFix], retention_days: 7, latest_telemetry: null } });
  });
  await setSyntheticOwnerSession(page);
  await page.goto("/history");
  await expect(page.getByRole("heading", { name: "Location history", exact: true })).toBeVisible();
  await expect(page.getByText("1 recorded location", { exact: true })).toBeVisible();
  await expect(page.getByRole("button", { name: "Play recorded fixes" })).toBeDisabled();
  await expect(page.getByLabel("Playback position")).toBeDisabled();
  await page.getByRole("button", { name: "Today" }).click();
  await expect.poll(() => rangeQueries.length).toBe(1);
  await expect(page.getByText("No saved fixes in this range")).toBeVisible();
});

test("background polling refreshes device status without replacing the selected history snapshot", async ({ page }) => {
  const fixes = [
    { id: "a0000000-0000-4000-8000-000000000011", latitude: 18.51, longitude: 73.81, accuracy_m: 14, observed_at: "2026-12-08T09:00:00Z", received_at: "2026-12-08T09:00:02Z", fresh: false, source: "fused" },
    { id: "a0000000-0000-4000-8000-000000000012", latitude: 18.52, longitude: 73.82, accuracy_m: 22, observed_at: "2026-12-08T10:00:00Z", received_at: "2026-12-08T10:00:02Z", fresh: false, source: "fused" },
  ];
  let locationReads = 0;
  await page.addInitScript(() => {
    const scope = window as unknown as {
      setInterval: (handler: unknown, timeout?: number, ...args: unknown[]) => number;
      clearInterval: (id: number) => void;
      __tracebackPoll?: () => void;
      __tracebackPolls?: Map<number, () => void>;
    };
    const original = scope.setInterval.bind(window);
    const originalClear = scope.clearInterval.bind(window);
    scope.__tracebackPolls = new Map();
    scope.setInterval = (handler, timeout, ...args) => {
      if (timeout === 30_000 && typeof handler === "function") {
        const callback = handler as () => void;
        const id = original(handler, timeout, ...args);
        scope.__tracebackPolls?.set(id, callback);
        scope.__tracebackPoll = callback;
        return id;
      }
      return original(handler, timeout, ...args);
    };
    scope.clearInterval = (id) => {
      scope.__tracebackPolls?.delete(id);
      originalClear(id);
    };
  });
  await page.route("**/api/devices", (route) => route.fulfill({ json: [ownerDevice] }));
  await page.route("**/api/locations?*", (route) => {
    locationReads += 1;
    const items = locationReads === 1 ? fixes : [fixes[1]];
    return route.fulfill({ json: { items, retention_days: 7, next_cursor: null, latest_telemetry: null } });
  });
  await setSyntheticOwnerSession(page);
  await page.goto("/history");
  await expect(page.getByText("2 recorded locations", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: /22 m/ }).click();
  await expect(page.getByText(/Fix 2 of 2/)).toBeVisible();

  await expect.poll(() => page.evaluate(() => (window as unknown as { __tracebackPolls?: Map<number, () => void> }).__tracebackPolls?.size ?? 0)).toBeGreaterThan(0);
  await page.evaluate(() => {
    const scope = window as unknown as { __tracebackPolls?: Map<number, () => void> };
    if (!navigator.onLine || document.visibilityState !== "visible") throw new Error("The visible online polling precondition is not met.");
    // Both the selected location report and remote command status use 30s
    // intervals on this page. Trigger active callbacks only; a callback from
    // a cleaned-up React effect must not stand in for the current poll.
    for (const poll of scope.__tracebackPolls?.values() ?? []) poll();
  });
  await expect.poll(() => locationReads).toBe(2);
  await expect(page.getByText(/Fix 2 of 2/)).toBeVisible();
  await expect(page.getByLabel("Playback position")).toHaveAttribute("max", "1");
  await expect(page.getByRole("application", { name: /18\.52000, 73\.82000/ })).toBeVisible();
});

test("history view exposes the owner-confirmed Ring control and shows backend command state", async ({ page }) => {
  const fix = { id: "a0000000-0000-4000-8000-000000000021", latitude: 18.53, longitude: 73.83, accuracy_m: 18, observed_at: "2026-12-08T11:00:00Z", received_at: "2026-12-08T11:00:04Z", fresh: false, source: "fused" };
  const command = { command_id: "b0000000-0000-4000-8000-000000000021", action: "ring", status: "pending", push_state: "not_configured", created_at: "2026-12-08T11:01:00Z", expires_at: "2026-12-08T11:02:00Z", delivered_at: null, completed_at: null };
  const submitted: Record<string, unknown>[] = [];
  await page.route("**/api/devices", (route) => route.fulfill({ json: [ownerDevice] }));
  await page.route("**/api/locations?*", (route) => route.fulfill({ json: { items: [fix], retention_days: 7, latest_telemetry: null } }));
  await page.route("**/api/remote-commands?*", async (route) => {
    if (route.request().method() === "POST") submitted.push(JSON.parse(route.request().postData() || "{}") as Record<string, unknown>);
    return route.fulfill({ status: route.request().method() === "POST" ? 202 : 200, json: { items: submitted.length ? [command] : [] } });
  });
  page.on("dialog", (dialog) => dialog.accept());
  await setSyntheticOwnerSession(page);
  await page.goto("/history");
  await page.getByRole("button", { name: "Ring device" }).click();
  await expect.poll(() => submitted[0]?.action).toBe("ring");
  expect(submitted[0]?.expires_in_seconds).toBe(60);
  expect(submitted[0]?.idempotency_key).toEqual(expect.any(String));
  await expect(page.getByText("pending", { exact: true })).toBeVisible();
  await expect(page.getByText(/Push hint: not configured/)).toBeVisible();
});
