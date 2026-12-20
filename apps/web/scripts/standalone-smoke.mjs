import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { cpSync, existsSync, mkdirSync } from "node:fs";
import { request as httpRequest } from "node:http";
import { createServer } from "node:net";
import { join } from "node:path";
import { setTimeout as delay } from "node:timers/promises";

const root = process.cwd();
const standalone = join(root, ".next", "standalone");
const serverFile = join(standalone, "server.js");
const staticSource = join(root, ".next", "static");
const staticTarget = join(standalone, ".next", "static");
const publicSource = join(root, "public");

assert.ok(existsSync(serverFile), "Build the standalone Next.js server first.");
assert.ok(existsSync(staticSource), "Build the Next.js static assets first.");
mkdirSync(join(standalone, ".next"), { recursive: true });
cpSync(staticSource, staticTarget, { recursive: true, force: true });
if (existsSync(publicSource)) {
  cpSync(publicSource, join(standalone, "public"), { recursive: true, force: true });
}

const portServer = createServer();
await new Promise((resolve, reject) => {
  portServer.once("error", reject);
  portServer.listen(0, "127.0.0.1", resolve);
});
const address = portServer.address();
assert.ok(address && typeof address === "object");
const port = address.port;
await new Promise((resolve) => portServer.close(resolve));

const trustedHost = "traceback.invalid";
const trustedHeaders = { host: trustedHost, "x-forwarded-proto": "https" };
const base = `http://127.0.0.1:${port}`;
const output = [];
const child = spawn(process.execPath, [serverFile], {
  cwd: standalone,
  env: {
    ...process.env,
    HOSTNAME: "127.0.0.1",
    PORT: String(port),
    TRACEBACK_WEB_ORIGIN: `https://${trustedHost}`,
    TRACEBACK_API_URL: "https://api.traceback.invalid",
    TRACEBACK_QA_API_URL: "disabled",
    NEXT_TELEMETRY_DISABLED: "1",
  },
  stdio: ["ignore", "pipe", "pipe"],
});
for (const stream of [child.stdout, child.stderr]) {
  stream.setEncoding("utf8");
  stream.on("data", (chunk) => {
    output.push(chunk);
    if (output.join("").length > 8000) output.splice(0, output.length - 1);
  });
}
const childExit = new Promise((resolve) => child.once("exit", (code) => resolve(code)));

async function request(path) {
  return new Promise((resolve, reject) => {
    const outgoing = httpRequest(`${base}${path}`, {
      headers: trustedHeaders,
      method: "GET",
      timeout: 5000,
    }, (incoming) => {
      const chunks = [];
      incoming.on("data", (chunk) => chunks.push(chunk));
      incoming.on("end", () => resolve({
        status: incoming.statusCode || 0,
        headers: incoming.headers,
        body: Buffer.concat(chunks).toString("utf8"),
      }));
    });
    outgoing.on("timeout", () => outgoing.destroy(new Error("Standalone request timed out.")));
    outgoing.on("error", reject);
    outgoing.end();
  });
}

try {
  let demo;
  let lastError;
  for (let attempt = 0; attempt < 60; attempt += 1) {
    if (child.exitCode !== null) throw new Error(`Standalone server exited with code ${child.exitCode}.`);
    try {
      demo = await request("/demo");
      if (demo.status === 200) break;
      lastError = new Error(`/demo returned ${demo.status}.`);
    } catch (error) {
      lastError = error;
    }
    await delay(1000);
  }
  assert.equal(demo?.status, 200, lastError?.message || "Standalone server did not become ready.");
  assert.match(demo.body, /Recovery, with clarity\./);
  const nonce = demo.headers["content-security-policy"]?.match(/'nonce-([^']+)'/)?.[1];
  assert.ok(nonce, "/demo should receive a per-request CSP nonce.");
  assert.ok(demo.body.includes(`nonce="${nonce}"`), "/demo runtime scripts should carry the CSP nonce.");

  for (const route of ["/location", "/dashboard", "/admin"]) {
    const response = await request(route);
    assert.equal(response.status, 307, `${route} should redirect unauthenticated visitors.`);
    assert.equal(response.headers.location, `https://${trustedHost}/login`, response.body);
    assert.ok(response.headers["content-security-policy"], `${route} should include CSP.`);
    assert.ok(response.headers["strict-transport-security"], `${route} should include HSTS.`);
  }

  const devices = await request("/api/devices");
  assert.equal(devices.status, 401, "The device API must reject anonymous requests.");
  const qa = await request("/api/qa/devices");
  assert.equal(qa.status, 404, "QA APIs must be absent in production mode.");
  console.log("Standalone smoke passed: /demo 200 with nonce-bearing runtime scripts; protected routes 307 to trusted HTTPS login; devices API 401; QA API 404; security headers present.");
} catch (error) {
  console.error(error);
  if (output.length) console.error(output.join(""));
  process.exitCode = 1;
} finally {
  child.kill();
  await Promise.race([childExit, delay(3000)]);
  if (child.exitCode === null) child.kill("SIGKILL");
}
