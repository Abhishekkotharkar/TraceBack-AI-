# Web end-to-end tests

Playwright tests in `apps/web/tests/e2e/web.spec.ts` cover the public landing/sign-in entry, protected owner-route redirection, and malformed phone/OTP input against Next server routes. Run from `apps/web` using `npm run test:e2e`; Playwright starts Next dev on `127.0.0.1:3100`. Install the matching browser with `npx playwright install chromium`.

The tests do not establish authenticated device isolation, role separation, CSRF behavior, refresh races or real API integration. Add those after the corresponding user/admin/retailer workflows and test fixtures exist. Tests need a FastAPI integration environment to exercise OTP delivery and owner authorization beyond validation. Never use production personal data or live location in browser tests.

On 2026-12-01, after installing Chromium, all four test cases reported pass: public landing, protected-route redirect, invalid phone, invalid OTP challenge. Playwright printed all four results, but its web-server shutdown did not exit within the tool session and required interruption; the enclosing command therefore did not return a clean zero exit. Rerun in CI or a macOS/Linux shell to verify clean process shutdown before treating the suite as a phase gate.
