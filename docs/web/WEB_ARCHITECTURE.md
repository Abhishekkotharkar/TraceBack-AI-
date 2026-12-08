# Web architecture

The user website uses the existing Next.js 14, React 18 and TypeScript app in `apps/web`. Current UI retains the Phase 01 responsive design system. Server routes under `app/api` call FastAPI using server-only `TRACEBACK_API_URL`; never expose this variable with a `NEXT_PUBLIC_` prefix.

OTP verification keeps short-lived access and rotating refresh tokens in HttpOnly, same-site cookies. Protected route middleware is a usability boundary; FastAPI owner/resource/role checks remain mandatory. Sensitive responses use `no-store`. Mutating routes need CSRF/origin validation before production. Rate limits are enforced by FastAPI; add edge limits as defense in depth.

The current website only wires OTP and device-list API requests. Most dashboards remain prototype content. Location/map views must not imply current evidence until a location endpoint and owner authorization exist. Choose a tile provider only after terms, attribution and privacy review. Admin and retailer entry must wait for actual server roles and endpoints.

See [auth flows](AUTH_FLOWS.md), [API inventory](../backend/API_ENDPOINTS.md), [test plan](../testing/WEB_TESTS.md), and [Phase 07](../management/PHASE_07.md).
