# Deployment plan

Build immutable artifacts from reviewed source with locked dependencies and environment-specific configuration. Deploy to staging first, run migrations with the approved strategy, then verify readiness, authorization, command expiry, and synthetic recovery flows.

Nginx exposes approved origins and routes; database/cache remain private. Mobile binaries use their platform signing and store/release processes separately from backend rollout.

Production activation follows Phase 12 evidence review and Phase 13 staged rollout. Feature flags keep unapproved BLE/enterprise/intelligence paths off. Record release manifest, supported capability matrix, rollback point, operator, and verification result.

## Current staging bootstrap (2026-12-04)

An Oracle Ubuntu 24.04 VM at `STAGING_HOST_OR_IP` serves the FastAPI staging API through Nginx. Public `/health/live` and `/health/ready` checks returned HTTP 200 over a publicly trusted Letâ€™s Encrypt IP certificate (six-day lifetime); HTTP redirects to HTTPS. Certbot's renewal timer is enabled with Nginx stop/start hooks, but a renewal dry run did not complete, so renewal is not yet verified.

The API runs as a non-root systemd service on `127.0.0.1:8001`. PostgreSQL/PostGIS has an isolated `traceback` database at migration `0007_unverified_contact_phone`; Redis listens only on loopback. Existing `jarvis` PostgreSQL data was left untouched. Staging API registration/login and an authenticated owner-device-list check passed using synthetic data that was deleted after the test. The Android staging APK was built against this HTTPS origin and installed on CPH2691, but interactive phone login and location upload were not verified. Do not use this endpoint for real user data or treat it as production. Production activation and app publication still need separate approval. See [CI/CD](CI_CD.md), [rollback](ROLLBACK.md), [migration plan](../database/MIGRATIONS.md), and [Phase 13](../management/PHASE_13.md).

## Phase 13 account-security endpoint update - 2026-12-05

Deployed the current backend application source to this staging VM after confirming the database was already at migration head `0007_unverified_contact_phone`; no schema migration was run. The prior application directory is retained at `/srv/traceback/backups/app-pre-phase13-security-status-20261205/app`. `traceback-api` restarted as the restricted service user and is active. Local readiness and external `/health/live` and `/health/ready` returned 200. Unauthenticated `GET /api/v1/auth/security-status` returns 401, confirming the route is now present and protected. The authenticated route has passed the local full backend suite but was not tested with a live staging account. This remains a staging-only change; no production deployment was performed.

## Staging hardware telemetry schema update - 2026-12-05

The device hardware schema was updated to accept the Android-supported `charging` field and nullable battery values. The database remained at migration head `0007_unverified_contact_phone`; no migration was required. The `traceback-api` service is active, local readiness returned 200, the protected security-status route returned 401 without authentication, and the deployed `schemas.py` SHA-256 matched the workspace. A physical CPH2691 registration attempt passed hardware validation but was rejected with 403 `Verified mobile number required`, which is the server's ownership-verification requirement. The shared staging environment is configured as `staging`, so it does not expose development OTP codes; no SMS provider is wired into the OTP challenge route. Do not change staging to `development` to bypass verification. No production deployment or app publication occurred.

## SMS gateway provider configuration

The TraceBack website and Android client already call the TraceBack OTP challenge and verification routes. To deliver those server-generated challenges through the Free OTP Gateway phone, configure the TraceBack API environment with `TRACEBACK_SMS_PROVIDER=free_otp_gateway`, `TRACEBACK_SMS_GATEWAY_URL=https://<private-gateway-host>`, and `TRACEBACK_SMS_GATEWAY_API_KEY=<phone-app-api-key>`. The key belongs only in the backend secret store. The gateway URL must use HTTPS outside local development; use a private VPN or authenticated TLS tunnel between the API and phone. For local Docker development only, an ADB loopback forward may expose the phone gateway at `http://host.docker.internal:18080`; the backend accepts this host alias only when `TRACEBACK_ENVIRONMENT=development`. Never expose the phone's port 8080 publicly. After setting secrets, restart the API and test using a designated QA phone. A gateway HTTP acknowledgement means queued, not confirmed delivery. Real OTP sending has not been configured or tested in staging/production.

## Staging phone-link security update - 2026-12-05

Deployed the account-bound phone-link endpoints and hardware telemetry schema to the staging VM after the isolated 38-test backend suite passed. No database migration was required. The API service is active; local readiness returned 200 and an unauthenticated phone-link request returned 401. The prior app source is backed up at `/srv/traceback/backups/app-pre-phone-link-20261205/app`. An updated v0.6.0 staging APK was installed over the existing app on CPH2691 with app data preserved, and the new phone-verification UI was opened. An authenticated request from the app returned 503 before creating an OTP challenge. Staging is deliberately not in development mode and has no SMS delivery integration, so it cannot send a code; the app must not be described as having completed verification. Production was not changed.

## 2026-12-09 - Public staging web preview

- Built the current `apps/web` source as a Next.js 15 standalone artifact and deployed it to the existing Oracle staging VM `130.210.115.125` as the non-root `traceback-web` systemd service on `127.0.0.1:3000`. Node.js `24.24.0` is installed. Nginx serves the UI over HTTPS and keeps `/api/v1/` plus `/health/` routed to the existing FastAPI service. Previous Nginx site config is backed up at `/etc/nginx/sites-available/default.pre-traceback-web-20261209`.
- External checks: `https://130.210.115.125/` returned HTTP 200 with TLS verification success; `/health/ready` returned 200; unauthenticated `/api/v1/auth/security-status` returned 401. The certificate renewal timer is active; the Certbot renewal dry-run succeeded on 2026-12-09.
- This is a public staging preview, not production. The API/database remain at migration `0007`; current uncommitted web changes include features whose migrations `0008` and `0009` have not been run on staging. SMS OTP delivery is not configured. Do not use real accounts, IMEIs, location history, or recovery evidence; do not claim the full recovery workflow is live. Production readiness remains no-go.


## 2026-12-09 - TraceBack domain and HTTPS activation

- Confirmed the DNS A record for `tracebackai.praxoraa.dpdns.org` resolves to `130.210.115.125`. Certbot issued a hostname certificate at `/etc/letsencrypt/live/tracebackai.praxoraa.dpdns.org/`; it is valid through 2027-03-09 and the Certbot scheduled renewal is enabled.
- Nginx now serves the web UI at `https://tracebackai.praxoraa.dpdns.org/`, keeps `/api/v1/` and `/health/` on FastAPI, and redirects HTTP plus the IP HTTPS endpoint to the domain. External checks returned domain UI HTTP 200 with TLS verification success and API health HTTP 200. Nginx backup: `/etc/nginx/sites-available/default.pre-traceback-domain-20261209`.
- The limitations in the public staging preview entry above still apply; this domain does not make the service production-ready.

## 2026-12-13 - Unified portal and Android download deployment

The production-mode Next.js standalone build was deployed to the existing public staging VM at `/srv/traceback-web/releases/20261213-1`; `/srv/traceback-web/current` points to it. The previous artifact `/srv/traceback-web/releases/20261209-1` was retained. The environment file backup is `/etc/traceback-web.env.pre-web-20261213.bak`. The service now has `NODE_ENV=production`, the canonical `TRACEBACK_WEB_ORIGIN`, and `TRACEBACK_ANDROID_DOWNLOAD_DIR=/srv/traceback-web/downloads`; the API origin setting was preserved. Nginx and FastAPI were not changed.

The website serves one owner/admin login portal with email/password registration, with role decisions remaining server-side. `/dashboard` and `/admin` redirect to same-origin sign-in for anonymous requests. `/qa-location` and `/api/qa/*` return 404 in the production process. The download page serves the signed Android 0.6.1 artifact. External verification returned web/download/login 200, correct anonymous redirects, QA 404, unauthenticated security-status 401 and readiness 200. Browser automation confirmed visible registration fields and the download link. The downloaded APK matched SHA-256 `e264f1881daa4e151b72e71fe026b723e1670679473e118254468c775ead63bc`; the APK signature verified with v2/v3.

Web lint, TypeScript, production build and Playwright E2E (26/26) passed. No sign-up was submitted and no real account or location data was used. The API database remains at migration `0007`; no migration or production data changed. SMS OTP provider delivery is unconfigured, so phone verification and device enrollment remain unavailable for new accounts. Phone-to-web location sync was not tested. This remains a public staging preview; production stays NO-GO. Rollback: point `/srv/traceback-web/current` back to `/srv/traceback-web/releases/20261209-1`, restore `/etc/traceback-web.env.pre-web-20261213.bak`, then restart `traceback-web`.