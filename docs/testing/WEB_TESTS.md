# Web end-to-end tests

Playwright tests in `apps/web/tests/e2e/web.spec.ts` cover the public landing/sign-in entry, protected owner-route redirection, and malformed phone/OTP input against Next server routes. Run from `apps/web` using `npm run test:e2e`; Playwright starts Next dev on `127.0.0.1:3100`. Install the matching browser with `npx playwright install chromium`.

The tests include BFF session/authorization forwarding fixtures, owner location clearing, Phase 3 history filter/retention/deletion, and the realtime ticket BFF's owner-session forwarding and URL-credential exclusion. They verify polling fallback copy when no WebSocket URL is configured. They do not establish WebSocket delivery/reconnect, PostgreSQL authorization or migration behavior; those need the isolated FastAPI/PostGIS/Redis integration environment. Never use production personal data or live location in browser tests.

On 2026-12-01, after installing Chromium, all four test cases reported pass: public landing, protected-route redirect, invalid phone, invalid OTP challenge. Playwright printed all four results, but its web-server shutdown did not exit within the tool session and required interruption; the enclosing command therefore did not return a clean zero exit. Rerun in CI or a macOS/Linux shell to verify clean process shutdown before treating the suite as a phase gate.

On 2026-12-09, 18 cases all printed `ok`, including history UI behavior. The Playwright process again did not exit after printing the final case; it was interrupted and returned no clean zero exit. Thus case-level results are positive, but the command-level E2E gate remains partial until shutdown completes cleanly.

On 2026-12-09 Phase 4 verification added the BFF location-ticket case and polling-fallback assertion. All 19 cases printed `ok` in repeated runs, but the Windows Playwright worker/browser teardown remained alive after the final case even when Next was pre-started; the test session was interrupted and did not return a clean exit code. This is a runner shutdown limitation, not a reported case failure. Backend live WebSocket behavior still needs the disposable PostgreSQL/Redis integration stack.

RIE Phase 5 BFF E2E cases validate safe-zone/alert UUID and limit checks, authenticated same-origin writes, bearer forwarding and no-store responses. MapLibre click selection and tile disclosure have not yet been exercised in a browser E2E run; BFF fixture success does not verify geofence calculations or push delivery.
