# TraceBack AI feature and verification matrix

This matrix summarizes the current workspace and the latest read-only staging and handset checks. A local test pass does not mean a feature is deployed or externally configured.

| Capability | Workspace evidence | Staging / physical evidence | Release status |
|---|---|---|---|
| Unified owner/admin portal | Same-origin sign-in, server-derived role and protected owner/admin route checks; web E2E coverage | `/dashboard` redirects to same-origin `/login`; unauthenticated device API is 401. `/location` still returns 200 from the older deployed artifact. | Source ready for staging review; staging artifact stale |
| Isolated synthetic `/demo` | Static fictional fixture; no account, cookie, API request, coordinates, tile provider or real command | Public staging `/demo` is 404 | Local demo only; staging deployment pending |
| OTP and account registration | TraceBack OTP routes and provider adapters exist; mocked provider coverage only | No QA API at 127.0.0.1:8102; live provider delivery not verified in this audit | Blocked for physical end-to-end verification |
| Device enrollment | Owner/installation proof and verification checks implemented | Current handset reports Android 17/API 37 and installed app 0.6.1; no eligible verified QA session used | Not verified on physical device |
| Consented location synchronization | Owner/epoch/consent/permission checks and PostgreSQL/PostGIS integration coverage | No network-backed QA session; no cloud location was captured or uploaded | Backend coverage only; phone-to-web flow unverified |
| History and freshness | Retained, owner-authorized observations and explicit stale/missing states | Not exercised with an enrolled test device | Backend/web fixtures only |
| Remote ring and acknowledgement | Signed command endpoint, expiry, status and authorization integration tests | No enrolled installation or connected QA API/provider session | Not verified on physical device |
| Offline replay | Idempotent signed location event and queue handling in source/tests | No connected QA session to create and replay a disposable queued event | Not verified on physical device |
| Recovery Intelligence 2.0 | Not implemented | Existing recovery flows have not passed physical end-to-end gate | Deferred until existing flows pass and separate requirements are recorded |
| Database migrations | Current source contains Alembic revisions through 0013; isolated backend harness previously passed all 76 tests through source head | Last documented staging head is 0007; no current live migration query was made in this audit | Staging schema parity is unverified; no migration run |
| Production OTP/push providers | Provider adapters and mocked tests exist; no secret values are read or inferred | No live OTP or push-provider delivery was tested; last staging record says OTP delivery is unconfigured | Provider configuration and delivery unverified |
| Database security, backup and restore | Disposable suite verifies application integration behavior, not live PostgreSQL grants or backup settings | No production/staging DB session, role audit, backup, restore or data read occurred | Live grants/encryption/backup security unverified |
| Owner/non-owner isolation | Backend integration suite and web BFF E2E exercise owner, non-owner, consent and session denial | No owner account or private resource was used on staging | Automated isolation tests pass; live isolation not tested |
| Android signing | Prior public artifact signing evidence exists in the deployment QA record; no new APK was generated here | Connected device has package `ai.traceback.android`, version 0.6.1; signing certificate was not revalidated in this follow-up, and no reinstall occurred | Existing installed release left intact; current signature evidence is historical |
| RIE 2.0 | Explainable triage score, anomaly analysis, battery trend, freshness intelligence, timeline, security health and recommendations are not implemented | No synthetic RIE presentation is live; `/demo` returns 404 | Deferred until existing physical recovery flows pass and TB requirements/security review are recorded |

## Evidence boundary

Read-only HTTP probes on 2026-12-13 returned `/demo` 404, `/location` 200, `/download` 200, `/dashboard` 307 to the same-origin `/login`, and unauthenticated `/api/devices` 401. Staging security headers include CSP `frame-ancestors 'none'`, X-Frame-Options `DENY`, Referrer-Policy `no-referrer`, HSTS with `includeSubDomains`, and `nosniff`.

ADB found a USB-connected CPH2691 handset (Android 17/API 37) with TraceBack `0.6.1` installed. The local QA API on `127.0.0.1:8102` is not listening. No account was submitted, no new permission was requested, no location was collected, and no app data was changed. Therefore the listed physical recovery flows are **not verified**.

See [staging release checklist](docs/devops/STAGING_RELEASE_CHECKLIST.md), [phone/site QA audit](docs/testing/PHONE_AND_SITE_QA_AUDIT.md), [status](STATUS.md), and [final audit](docs/recovery-intelligence/FINAL_AUDIT.md).

## Regression checks for this audit

- Backend disposable PostgreSQL/PostGIS/Redis integration: **76 passed**, 3 upstream deprecation warnings.
- Web TypeScript: **pass**; targeted ESLint for updated route/demo files: **pass**; Playwright E2E: **27 passed**; optimized build: **pass**, 39/39 static pages generated.
- Android `testDebugUnitTest lintQa assembleQa`: **BUILD SUCCESSFUL**.
- Documentation validator: **pass**, 205 Markdown files and 1,073 relative links.
- Full `npm run lint`: **not completed**; stopped after prolonged no-output execution. The scoped lint command passed.

## Execution correction - 2026-12-13

Local QA API/PostGIS/Redis was started and healthy on loopback port 8102. On connected CPH2691, a disposable QA account completed development phone linking and one-device enrollment; history required consent and contained no report for that account. User required synthetic GPS only, so physical coordinates were not read or uploaded. QA app was stopped and uninstalled; public app remained intact.

Evidence: backend integration 76 passed; web E2E 27/27; Android forced unit tests, QA lint and assembly succeeded; Next build generated 39/39 static pages. Physical owner-consented report sync, command acknowledgement, and offline replay remain unverified. Public staging returns `/demo` 404 and anonymous `/location` 200. SSH to current staging host was denied; DB revision, privileges, backup/restore, and rollback remain unverified. No staging/production deployment occurred. Broad web lint is unverified.

Local web viewer: `http://localhost:3100` (demo 200; protected routes redirect to login; unauthenticated API 401). Standalone review archive hash: `b27fa20b9a5e413710364c129884b3ef3f8c63fbefaeafdd8508d7f59e9ec6b9`; 2,319 entries, no environment files. It is not deployed.

`/location` has an additional route-level no-access-cookie redirect guard; focused Playwright unauthenticated route test passed 1/1. The deployed staging route still returns 200 and remains an open deployment blocker.

Fresh standalone production build and local smoke checks passed: protected routes redirect to canonical login and unauthenticated devices API returns 401. Candidate archive SHA-256 `21a6393879562f8958b39068931a5ebed153e1b93bed5cd97a6cfa2ae5620cbc`. The current staging host rejected both available SSH keys, so the candidate remains undeployed and the live route blocker remains.
