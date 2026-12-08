# Deployment plan

Build immutable artifacts from reviewed source with locked dependencies and environment-specific configuration. Deploy to staging first, run migrations with the approved strategy, then verify readiness, authorization, command expiry, and synthetic recovery flows.

Nginx exposes approved origins and routes; database/cache remain private. Mobile binaries use their platform signing and store/release processes separately from backend rollout.

Production activation follows Phase 12 evidence review and Phase 13 staged rollout. Feature flags keep unapproved BLE/enterprise/intelligence paths off. Record release manifest, supported capability matrix, rollback point, operator, and verification result.

## Current staging bootstrap (2026-12-04)

An Oracle Ubuntu 24.04 VM at `STAGING_HOST_OR_IP` serves the FastAPI staging API through Nginx. Public `/health/live` and `/health/ready` checks returned HTTP 200 over a publicly trusted Let’s Encrypt IP certificate (six-day lifetime); HTTP redirects to HTTPS. Certbot's renewal timer is enabled with Nginx stop/start hooks, but a renewal dry run did not complete, so renewal is not yet verified.

The API runs as a non-root systemd service on `127.0.0.1:8001`. PostgreSQL/PostGIS has an isolated `traceback` database at migration `0007_unverified_contact_phone`; Redis listens only on loopback. Existing `jarvis` PostgreSQL data was left untouched. Staging API registration/login and an authenticated owner-device-list check passed using synthetic data that was deleted after the test. The Android staging APK was built against this HTTPS origin and installed on CPH2691, but interactive phone login and location upload were not verified. Do not use this endpoint for real user data or treat it as production. Production activation and app publication still need separate approval. See [CI/CD](CI_CD.md), [rollback](ROLLBACK.md), [migration plan](../database/MIGRATIONS.md), and [Phase 13](../management/PHASE_13.md).

## Phase 13 account-security endpoint update - 2026-12-05

Deployed the current backend application source to this staging VM after confirming the database was already at migration head `0007_unverified_contact_phone`; no schema migration was run. The prior application directory is retained at `/srv/traceback/backups/app-pre-phase13-security-status-20261205/app`. `traceback-api` restarted as the restricted service user and is active. Local readiness and external `/health/live` and `/health/ready` returned 200. Unauthenticated `GET /api/v1/auth/security-status` returns 401, confirming the route is now present and protected. The authenticated route has passed the local full backend suite but was not tested with a live staging account. This remains a staging-only change; no production deployment was performed.

## Staging hardware telemetry schema update - 2026-12-05

The device hardware schema was updated to accept the Android-supported `charging` field and nullable battery values. The database remained at migration head `0007_unverified_contact_phone`; no migration was required. The `traceback-api` service is active, local readiness returned 200, the protected security-status route returned 401 without authentication, and the deployed `schemas.py` SHA-256 matched the workspace. A physical CPH2691 registration attempt passed hardware validation but was rejected with 403 `Verified mobile number required`, which is the server's ownership-verification requirement. The shared staging environment is configured as `staging`, so it does not expose development OTP codes; no SMS provider is wired into the OTP challenge route. Do not change staging to `development` to bypass verification. No production deployment or app publication occurred.

## Staging phone-link security update - 2026-12-05

Deployed the account-bound phone-link endpoints and hardware telemetry schema to the staging VM after the isolated 38-test backend suite passed. No database migration was required. The API service is active; local readiness returned 200 and an unauthenticated phone-link request returned 401. The prior app source is backed up at `/srv/traceback/backups/app-pre-phone-link-20261205/app`. An updated v0.6.0 staging APK was installed over the existing app on CPH2691 with app data preserved, and the new phone-verification UI was opened. An authenticated request from the app returned 503 before creating an OTP challenge. Staging is deliberately not in development mode and has no SMS delivery integration, so it cannot send a code; the app must not be described as having completed verification. Production was not changed.
