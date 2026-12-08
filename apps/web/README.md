# TraceBack web

Next.js 15 / React 18 / TypeScript app that reuses the existing design system. The single portal provides owner sign-in, registration, phone OTP, help-a-friend guest sign-in, and found-phone guidance. The Location page reads only owner-authorized server reports; guest mode requires the owner’s own login and expires after 30 minutes. The public found-phone page does not expose owner identity or location. FastAPI remains the authorization authority.

Set `TRACEBACK_API_URL` in the server environment for the existing phone OTP flow. For isolated Stage 1 local recovery checks, set `TRACEBACK_QA_API_URL=http://127.0.0.1:8102/` only in the local Next development process. QA login/registration routes reject staging/production mode and non-loopback API targets. Do not prefix server URLs with `NEXT_PUBLIC_`.

Run `npm install`, `npm run dev`, `npm run build`, and `npm run test:e2e`. Playwright setup and current availability are documented in [web testing](../../docs/testing/WEB_TESTS.md).

The existing admin/retailer and most recovery screens remain design previews; unavailable backend functions must not be represented as successful operations. This web phase is not production-ready.

Run the isolated owner recovery portal steps in [QA and recovery setup](../../docs/testing/QA_RECOVERY_SETUP.md). This is a local QA workflow, not a deployed or production-ready recovery service. Account registration does not verify phone ownership, and public QR/contact relay for found devices is not implemented.
