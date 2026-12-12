# Web architecture

The user website uses the existing Next.js 15.5.29, React 18.3.1 and TypeScript app in `apps/web`. Current UI retains the Phase 01 responsive design system. Server routes under `app/api` call FastAPI using server-only `TRACEBACK_API_URL`; never expose this variable with a `NEXT_PUBLIC_` prefix.

OTP verification keeps short-lived access and rotating refresh tokens in HttpOnly, same-site cookies. Protected route middleware is a usability boundary; FastAPI owner/resource/role checks remain mandatory. Sensitive responses use `no-store`. Mutating routes need CSRF/origin validation before production. Rate limits are enforced by FastAPI; add edge limits as defense in depth.

OTP, normal-session device/location BFF routes and separate loopback QA routes are wired. FastAPI checks current ownership, epoch, account consent and active installation permission on every location read. The MapLibre recovery page supports normal HttpOnly sessions; production never uses the QA fallback. Failed/denied refreshes clear displayed reports; current connectivity is unknown without a live heartbeat. Production SMS and physical end-to-end validation remain open. Most dashboards remain prototype content. The configured OpenFreeMap style is loaded only after an explicit user action; tile requests reveal the viewed area and standard network metadata. Keep MapLibre attribution visible and do not add account/device identifiers to provider URLs. Admin and retailer entry must wait for actual server roles and endpoints.

See [auth flows](AUTH_FLOWS.md), [API inventory](../backend/API_ENDPOINTS.md), [test plan](../testing/WEB_TESTS.md), and [Phase 07](../management/PHASE_07.md).
