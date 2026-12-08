import { test, expect } from "@playwright/test";

test("one recovery portal offers owner sign-in and registration", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: /find your phone/i })).toBeVisible();
  await expect(page.getByText(/last server-synced location/i)).toBeVisible();
  await page.goto("/login");
  await expect(page.getByRole("heading", { name: /find your phone/i })).toBeVisible();
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page.getByRole("heading", { name: /create your account/i })).toBeVisible();
  await expect(page.getByLabel("Confirm password")).toBeVisible();
  await page.getByRole("button", { name: "Phone OTP" }).click();
  await expect(page.getByLabel("Mobile number")).toBeVisible();
});

test("guest recovery still requires the phone owner to authenticate", async ({ page }) => {
  await page.goto("/login?guest=1");
  await expect(page.getByRole("heading", { name: /help a friend recover their phone/i })).toBeVisible();
  await expect(page.getByText(/owner must sign in here with their own account/i)).toBeVisible();
  await expect(page.getByRole("button", { name: /continue as phone owner/i })).toBeVisible();
});

test("found-phone guidance does not expose owner data", async ({ page }) => {
  await page.goto("/found-phone");
  await expect(page.getByRole("heading", { name: /found a phone/i })).toBeVisible();
  await expect(page.getByText(/finder cannot search for a device/i)).toBeVisible();
});

test("location portal requires QA owner authentication before showing devices", async ({ page }) => {
  await page.goto("/location");
  await expect(page.getByRole("heading", { name: /find your phone/i })).toBeVisible();
  await expect(page.getByRole("link", { name: "Sign in" })).toBeVisible({ timeout: 15000 });
  await expect(page.getByText("Registered devices")).toHaveCount(0);
});

test("protected owner route redirects unauthenticated visitors", async ({ page }) => {
  await page.goto("/dashboard");
  await expect(page).toHaveURL(/\/login$/);
  await page.goto("/retailer");
  await expect(page).toHaveURL(/\/login$/);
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
