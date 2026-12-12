import { test, expect } from "@playwright/test";
import { createServer, type Server } from "node:http";
import { NextRequest } from "next/server";

let server: Server;
let locationRoute: typeof import("../../app/api/locations/route");
let requests: { url: string; method?: string; authorization?: string; body?: string }[] = [];
let outcome = 200;
const id = "5d9e9c92-a5cb-4b9c-b20f-45e305770ef2";
let ticketRoute: typeof import("../../app/api/realtime/location-ticket/route");
let safeZonesRoute: typeof import("../../app/api/safe-zones/route");
let geofenceAlertsRoute: typeof import("../../app/api/geofence-alerts/route");
let remoteCommandsRoute: typeof import("../../app/api/remote-commands/route");

test.beforeAll(async () => {
  server = createServer((req, res) => {
    let body = "";
    req.on("data", (chunk) => { body += chunk.toString(); });
    req.on("end", () => {
      requests.push({ url: req.url || "", method: req.method, authorization: req.headers.authorization, ...(body ? { body } : {}) });
      res.setHeader("Content-Type", "application/json");
      if (req.url === "/api/v1/auth/refresh") {
        res.end(JSON.stringify({ access_token: "rotated-fixture", refresh_token: "rotated-refresh-fixture" })); return;
      }
      res.statusCode = outcome;
      res.end(JSON.stringify(outcome === 200 ? { items: [], latest_telemetry: null } : { detail: "Resource not available" }));
    });
  });
  await new Promise<void>((resolve) => server.listen(0, "127.0.0.1", resolve));
  const address = server.address();
  if (!address || typeof address === "string") throw new Error("Missing test listener");
  process.env.TRACEBACK_API_URL = `http://127.0.0.1:${address.port}`;
  locationRoute = await import("../../app/api/locations/route");
  ticketRoute = await import("../../app/api/realtime/location-ticket/route");
  safeZonesRoute = await import("../../app/api/safe-zones/route");
  geofenceAlertsRoute = await import("../../app/api/geofence-alerts/route");
  remoteCommandsRoute = await import("../../app/api/remote-commands/route");
});
test.afterAll(async () => {
  server.closeAllConnections();
  server.closeIdleConnections();
  server.close();
});
test.beforeEach(() => { requests = []; outcome = 200; });

function request(cookie = "", device = id) {
  return new NextRequest(`http://localhost/api/locations?device_id=${device}`, { headers: { cookie } });
}

test("location BFF requires session and validates device UUID before contacting backend", async () => {
  expect((await locationRoute.GET(request())).status).toBe(401);
  expect((await locationRoute.GET(request("traceback_access=fixture", "bad"))).status).toBe(422);
  expect(requests).toHaveLength(0);
});
test("location BFF forwards bearer identity and denies revoked or non-owner access without caching", async () => {
  for (const status of [200, 403, 404]) {
    outcome = status;
    const response = await locationRoute.GET(request("traceback_access=owner-fixture"));
    expect(response.status).toBe(status);
    expect(response.headers.get("cache-control")).toBe("no-store");
    expect(requests.at(-1)).toEqual({ url: `/api/v1/devices/${id}/locations?limit=100`, method: "GET", authorization: "Bearer owner-fixture" });
  }
});
test("location BFF renews an expired access cookie using the existing refresh flow", async () => {
  const response = await locationRoute.GET(request("traceback_refresh=refresh-fixture"));
  expect(response.status).toBe(200);
  expect(requests.map((r) => r.url)).toEqual(["/api/v1/auth/refresh", `/api/v1/devices/${id}/locations?limit=100`]);
  expect(requests[1].authorization).toBe("Bearer rotated-fixture");
  expect(response.cookies.get("traceback_access")?.httpOnly).toBe(true);
  expect(response.cookies.get("traceback_refresh")?.path).toBe("/api");
});

test("realtime ticket BFF keeps authentication out of the URL and scopes the request body", async () => {
  const unauthorized = new NextRequest("http://localhost/api/realtime/location-ticket", { method: "POST", headers: { origin: "http://localhost", "sec-fetch-site": "same-origin", "content-type": "application/json" }, body: JSON.stringify({ device_id: id }) });
  expect((await ticketRoute.POST(unauthorized)).status).toBe(401);
  const invalid = new NextRequest("http://localhost/api/realtime/location-ticket", { method: "POST", headers: { cookie: "traceback_access=owner-fixture", origin: "http://localhost", "sec-fetch-site": "same-origin", "content-type": "application/json" }, body: JSON.stringify({ device_id: "bad" }) });
  expect((await ticketRoute.POST(invalid)).status).toBe(422);
  const request = new NextRequest("http://localhost/api/realtime/location-ticket", { method: "POST", headers: { cookie: "traceback_access=owner-fixture", origin: "http://localhost", "sec-fetch-site": "same-origin", "content-type": "application/json" }, body: JSON.stringify({ device_id: id }) });
  expect((await ticketRoute.POST(request)).status).toBe(200);
  expect(requests.at(-1)).toEqual({ url: "/api/v1/realtime/location-ticket", method: "POST", authorization: "Bearer owner-fixture", body: JSON.stringify({ device_id: id }) });
  expect(requests.at(-1)?.url).not.toContain("owner-fixture");
});

test("location BFF forwards bounded history filters and owner deletion method", async () => {
  const filtered = new NextRequest(`http://localhost/api/locations?device_id=${id}&start_at=2026-12-01T00%3A00%3A00.000Z&end_at=2026-12-02T00%3A00%3A00.000Z&cursor=opaque`, { headers: { cookie: "traceback_access=owner-fixture" } });
  expect((await locationRoute.GET(filtered)).status).toBe(200);
  const upstream = new URL(requests.at(-1)?.url || "", "http://backend");
  expect(upstream.searchParams.get("start_at")).toBe("2026-12-01T00:00:00.000Z");
  expect(upstream.searchParams.get("end_at")).toBe("2026-12-02T00:00:00.000Z");
  expect(upstream.searchParams.get("cursor")).toBe("opaque");
  const deletion = new NextRequest(`http://localhost/api/locations?device_id=${id}`, { method: "DELETE", headers: { cookie: "traceback_access=owner-fixture", origin: "http://localhost", "sec-fetch-site": "same-origin" } });
  expect((await locationRoute.DELETE(deletion)).status).toBe(200);
  expect(requests.at(-1)?.method).toBe("DELETE");
  expect(requests.at(-1)?.url).toBe(`/api/v1/devices/${id}/locations`);
});

test("safe-zone BFF validates resource IDs, forwards mutations with owner session, and keeps responses private", async () => {
  const unauthorized = await safeZonesRoute.GET(new NextRequest("http://localhost/api/safe-zones?device_id=" + id));
  expect(unauthorized.status).toBe(401);
  const invalid = await safeZonesRoute.GET(new NextRequest("http://localhost/api/safe-zones?device_id=invalid", { headers: { cookie: "traceback_access=owner-fixture" } }));
  expect(invalid.status).toBe(422);
  const read = await safeZonesRoute.GET(new NextRequest("http://localhost/api/safe-zones?device_id=" + id, { headers: { cookie: "traceback_access=owner-fixture" } }));
  expect(read.status).toBe(200);
  expect(requests.at(-1)?.url).toBe(`/api/v1/devices/${id}/safe-zones`);
  const payload = { name: "Home", latitude: 18.5, longitude: 73.8, radius_m: 300, enabled: true, notify_entry: true, notify_exit: false };
  const write = await safeZonesRoute.POST(new NextRequest("http://localhost/api/safe-zones?device_id=" + id, { method: "POST", headers: { cookie: "traceback_access=owner-fixture", origin: "http://localhost", "sec-fetch-site": "same-origin", "content-type": "application/json" }, body: JSON.stringify(payload) }));
  expect(write.status).toBe(200);
  expect(requests.at(-1)?.method).toBe("POST");
  expect(requests.at(-1)?.authorization).toBe("Bearer owner-fixture");
  expect(requests.at(-1)?.body).toBe(JSON.stringify(payload));
  expect(write.headers.get("cache-control")).toBe("no-store");
});

test("geofence alert BFF forwards only bounded owner-selected alert reads", async () => {
  const invalid = await geofenceAlertsRoute.GET(new NextRequest("http://localhost/api/geofence-alerts?device_id=" + id + "&limit=101", { headers: { cookie: "traceback_access=owner-fixture" } }));
  expect(invalid.status).toBe(422);
  const response = await geofenceAlertsRoute.GET(new NextRequest("http://localhost/api/geofence-alerts?device_id=" + id + "&limit=20", { headers: { cookie: "traceback_access=owner-fixture" } }));
  expect(response.status).toBe(200);
  expect(requests.at(-1)?.url).toBe(`/api/v1/devices/${id}/geofence-alerts?limit=20`);
  expect(response.headers.get("cache-control")).toBe("no-store");
});

test("remote-command BFF requires owner session, validates payload, and keeps mutation same-origin", async () => {
  const path = `http://localhost/api/remote-commands?device_id=${id}`;
  const noSession = await remoteCommandsRoute.GET(new NextRequest(path));
  expect(noSession.status).toBe(401);
  const invalid = await remoteCommandsRoute.GET(new NextRequest("http://localhost/api/remote-commands?device_id=invalid", { headers: { cookie: "traceback_access=owner-fixture" } }));
  expect(invalid.status).toBe(422);
  const read = await remoteCommandsRoute.GET(new NextRequest(path + "&limit=30", { headers: { cookie: "traceback_access=owner-fixture" } }));
  expect(read.status).toBe(200);
  expect(requests.at(-1)?.url).toBe(`/api/v1/devices/${id}/remote-commands?limit=30`);
  const denied = await remoteCommandsRoute.POST(new NextRequest(path, { method: "POST", headers: { cookie: "traceback_access=owner-fixture", origin: "https://evil.test", "sec-fetch-site": "cross-site", "content-type": "application/json" }, body: JSON.stringify({ action: "ring" }) }));
  expect(denied.status).toBe(403);
  const badMessage = await remoteCommandsRoute.POST(new NextRequest(path, { method: "POST", headers: { cookie: "traceback_access=owner-fixture", origin: "http://localhost", "sec-fetch-site": "same-origin", "content-type": "application/json" }, body: JSON.stringify({ action: "lost_contact_message", message: "  " }) }));
  expect(badMessage.status).toBe(422);
  const body = { action: "lost_contact_message", message: "Please call my contact", expires_in_seconds: 300, idempotency_key: "a3fe88fb-d573-4e69-b20e-3676e9b8e989" };
  const sent = await remoteCommandsRoute.POST(new NextRequest(path, { method: "POST", headers: { cookie: "traceback_access=owner-fixture", origin: "http://localhost", "sec-fetch-site": "same-origin", "content-type": "application/json" }, body: JSON.stringify(body) }));
  expect(sent.status).toBe(200);
  expect(requests.at(-1)?.url).toBe(`/api/v1/devices/${id}/remote-commands`);
  expect(requests.at(-1)?.method).toBe("POST");
  expect(JSON.parse(requests.at(-1)?.body || "{}")).toEqual(body);
  expect(sent.headers.get("cache-control")).toBe("no-store");
});
