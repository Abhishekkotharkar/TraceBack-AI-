# Phase 07 - Web applications

**Status:** In progress; existing Next.js prototype retained and OTP/session/device API wiring started. Admin/retailer workflows and remaining protected user features are not complete.
**Entry dependencies:** Phase 02/03 backend foundations and Phase 06 owner identity client; earlier phases remain partial.
**Requirement coverage:** TB-001-TB-046 and TB-048-TB-053 requirements retain their assigned lifecycle coverage in [REQUIREMENTS.md](../../REQUIREMENTS.md). RIE Phase 3 extends web recovery history; Phase 4 adds owner-authorized realtime hints; Phase 5 adds map-based owner safe-zone management; RIE Phase 6 covers remote recovery commands; and RIE Phase 7 adds the recovery assistant described in the [RIE API plan](../recovery-intelligence/RECOVERY_PLAN.md). These RIE feature-phase numbers are independent of the top-level application phase numbers.

## Tasks

| Task | Work | Reviewable output |
| --- | --- | --- |
| P07-01 | Convert public landing and authentication to real account flows | OTP registration, login, secure BFF session cookies, rate limits enforced by API |
| P07-02 | Implement owner dashboard and device/passport views | Server-authorized API data and clear unavailable states |
| P07-03 | Implement recovery, location, and privacy routes | No fabricated telemetry, attributed compliant map, no unrestricted GPS access |
| P07-04 | Implement admin dashboard and retailer portal | Server role checks, scoped operations, unavailable routes labeled |
| P07-05 | Add Playwright security and flow coverage | Authentication, protected-route, API error, input-validation E2E scenarios |
| P07-06 | Integrate an owner-authorized recovery map with provider privacy and attribution controls | MapLibre view renders only API-returned coordinates; no production sample locations |

## Current implementation and limits

The existing web screens and design system remain in `apps/web`. `/login` requests OTP using a Next.js server route; OTP verification keeps bearer and refresh tokens in HttpOnly cookies. Middleware protects owner pages and a server API route fetches the owner-scoped device list with no-store caching and refresh rotation. API host comes from server-only `TRACEBACK_API_URL`. Development OTP is surfaced only if the development API returns it.

Most existing dashboard screens are still sample previews. FastAPI provides owner-authorized GPS ingestion/history and a server Lost Mode state, and RIE Phase 2 connects normal-session location history; the portal does not execute device commands. Offline sightings, emergency dispatch, admin monitoring, retailer status lookup and feature flags remain incomplete or unavailable. Do not enumerate IMEIs publicly.

**RIE map follow-up (2026-12-08):** MapLibre GL JS 6.21.0 renders the selected API-returned point and geodesic accuracy area in the loopback-only owner QA location view. The owner must opt in before external tiles load; provider disclosure and attribution remain visible. This describes the Phase 1 baseline; Phase 2 now adds the standard OTP-session route. Phase 07 remains incomplete and production SMS/physical validation remain open. See [RIE plan](../recovery-intelligence/RECOVERY_PLAN.md).

The generic CSS map used by prototype screens now renders a neutral unavailable state in production builds; its clearly labeled illustrative version is development-only. Automated browser tests cover the QA map consent gate and no-report state. The normal OTP-session BFF is implemented in RIE Phase 2; production release still requires the separate readiness gates.

## Exit gate

Close only after owner flows and all role surfaces are real or explicitly scoped out, authorization and cookie/CSRF protections are reviewed, supported maps satisfy provider terms/attribution, Playwright E2E passes, and unavailable feature representations are reviewed.

## Verification evidence

**RIE web-map follow-up, 2026-12-08:** `npm run lint`, `npx tsc --noEmit`, `npm run build`, and `npm run test:e2e` passed; E2E reported 10 tests. `npm audit --omit=dev` reported zero production dependency vulnerabilities. Full `npm audit` reported six low/moderate advisories in the development ESLint tree; no forced breaking upgrade was applied. `python scripts/verify_docs.py` passed with 197 Markdown files and 954 relative links. The map test uses mocked QA API data and does not establish physical device or production-session integration. The isolated backend suite could not run because Docker was unavailable; its location-recovery baseline unit file passed 3 tests before implementation. No deployment or public release is authorized.

See [web architecture](../web/WEB_ARCHITECTURE.md), [authentication flows](../web/AUTH_FLOWS.md), [web tests](../testing/WEB_TESTS.md), and [API endpoint inventory](../backend/API_ENDPOINTS.md).
