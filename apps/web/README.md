# TraceBack web

Next.js 15 / React 18 / TypeScript app that reuses the existing design system. The single portal provides owner sign-in, registration, phone OTP, help-a-friend guest sign-in, and found-phone guidance. The Location page reads only owner-authorized server reports; guest mode requires the owner’s own login and expires after 30 minutes. The public found-phone page does not expose owner identity or location. FastAPI remains the authorization authority.

Set `TRACEBACK_API_URL` in the server environment for the existing phone OTP flow. For isolated Stage 1 local recovery checks, set `TRACEBACK_QA_API_URL=http://127.0.0.1:8102/` only in the local Next development process. QA login/registration routes reject staging/production mode and non-loopback API targets. Do not prefix server URLs with `NEXT_PUBLIC_`.

The owner recovery view uses MapLibre GL JS for an API-saved location. Map creation is client-side and starts only after the owner chooses **Load map tiles**. `NEXT_PUBLIC_TRACEBACK_MAP_STYLE_LIGHT`, `NEXT_PUBLIC_TRACEBACK_MAP_STYLE_DARK`, and `NEXT_PUBLIC_TRACEBACK_MAP_PROVIDER_NAME` select public styles/provider label; these URLs are public configuration, not secrets. The provider receives requested tile coordinates and ordinary request metadata that can reveal the viewed area. No TraceBack account/device ID is appended. Preserve the style's attribution control. Normal OTP sessions now read `/api/devices` and `/api/locations`; FastAPI enforces ownership and current consent. QA is a separate development-only fallback. Failed or denied refreshes clear coordinates. Battery/network are reported snapshots and current connectivity stays unknown. No coordinates are fabricated when the API is unavailable.

Realtime map refresh is optional: set `NEXT_PUBLIC_TRACEBACK_WS_URL` to the public `wss://<api-host>/api/v1/realtime/locations` endpoint at web build/runtime, and set FastAPI `TRACEBACK_WEBSOCKET_ALLOWED_ORIGINS` to the exact web Origin. Nginx must proxy the `/api/v1/realtime/` upgrade path to FastAPI. The client receives metadata hints only, fetches coordinates over the normal BFF and uses slow polling as a fallback/anti-entropy path. If the URL is unset, it uses polling. QA remains polling-only.

Run `npm install`, `npm run dev`, `npm run build`, and `npm run test:e2e`. Playwright setup and current availability are documented in [web testing](../../docs/testing/WEB_TESTS.md).

The existing admin/retailer and most recovery screens remain design previews; unavailable backend functions must not be represented as successful operations. This web phase is not production-ready.

Run the isolated owner recovery portal steps in [QA and recovery setup](../../docs/testing/QA_RECOVERY_SETUP.md). This is a local QA workflow, not a deployed or production-ready recovery service. Account registration does not verify phone ownership, and public QR/contact relay for found devices is not implemented.
