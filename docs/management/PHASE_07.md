# Phase 07 - Web applications

**Status:** In progress; existing Next.js prototype retained and OTP/session/device API wiring started. Admin/retailer workflows and remaining protected user features are not complete.
**Entry dependencies:** Phase 02/03 backend foundations and Phase 06 owner identity client; earlier phases remain partial.
**Requirement coverage:** TB-001-TB-046 requirements retain their assigned lifecycle coverage in [REQUIREMENTS.md](../../REQUIREMENTS.md).

## Tasks

| Task | Work | Reviewable output |
| --- | --- | --- |
| P07-01 | Convert public landing and authentication to real account flows | OTP registration, login, secure BFF session cookies, rate limits enforced by API |
| P07-02 | Implement owner dashboard and device/passport views | Server-authorized API data and clear unavailable states |
| P07-03 | Implement recovery, location, and privacy routes | No fabricated telemetry, attributed compliant map, no unrestricted GPS access |
| P07-04 | Implement admin dashboard and retailer portal | Server role checks, scoped operations, unavailable routes labeled |
| P07-05 | Add Playwright security and flow coverage | Authentication, protected-route, API error, input-validation E2E scenarios |

## Current implementation and limits

The existing web screens and design system remain in `apps/web`. `/login` requests OTP using a Next.js server route; OTP verification keeps bearer and refresh tokens in HttpOnly cookies. Middleware protects owner pages and a server API route fetches the owner-scoped device list with no-store caching and refresh rotation. API host comes from server-only `TRACEBACK_API_URL`. Development OTP is surfaced only if the development API returns it.

Most existing dashboard screens are still sample previews. The backend does not provide GPS history/ingestion, battery/connectivity, Lost Mode, offline sightings, cases, trusted contacts, ownership transfer, emergency dispatch, admin monitoring, retailer status lookup, or feature flags. These must be unavailable until endpoints and role policies exist. Do not enumerate IMEIs publicly. No compliant map provider is configured; the map remains illustrative and cannot be presented as live telemetry.

## Exit gate

Close only after owner flows and all role surfaces are real or explicitly scoped out, authorization and cookie/CSRF protections are reviewed, supported maps satisfy provider terms/attribution, Playwright E2E passes, and unavailable feature representations are reviewed.

## Verification evidence

The Next.js production build passed on 2026-12-01 and ESLint passed. Four Playwright E2E cases now cover public landing, protected-route redirect and malformed OTP requests. The initial E2E attempt could not launch Chromium because the browser was not installed; Chromium was installed and all four tests reported pass, but the runner hung during web-server shutdown and needed interruption, so command exit status was nonzero. A clean rerun is still required. No deployment or public release is authorized. Record actual command outputs and outstanding server capabilities before closing.

See [web architecture](../web/WEB_ARCHITECTURE.md), [authentication flows](../web/AUTH_FLOWS.md), [web tests](../testing/WEB_TESTS.md), and [API endpoint inventory](../backend/API_ENDPOINTS.md).
