# TraceBack phone and website QA audit — 2026-12-13

## Scope and result

Audited the USB-connected CPH2691 handset running Android 17/API 37 and the public staging site at `https://tracebackai.praxoraa.dpdns.org/download`. The installed TraceBack package is version `0.6.1` (version code 2). No login, enrollment, consent change, location upload, account-data operation, app-data reset, APK reinstall, or database migration was performed.

The app opened and its Home, Devices, Protect, Recover, and Settings tabs rendered. No recent `AndroidRuntime` fatal exception was found in the inspected error log. The handset had no registered cloud devices in the Devices screen, so the account-backed recovery workflows could not be exercised. The local Home location preview is clearly described as on-device only; it does not establish that the phone is remotely locatable.

## Screen findings

| Screen | Observed behavior | Audit result |
| --- | --- | --- |
| Home | Map, current-phone marker/accuracy circle, location-session indicator, and local-only disclosure rendered. | Pass for on-device preview. No cloud upload was claimed or tested. |
| Devices | “No devices registered” state and “Register this phone” action shown. | Enrollment, device selection, and passport need a signed-in, verified owner and backend registration; not exercised on this empty account state. |
| Protect | Protection health, location permissions, Battery Guardian, Separation Guard, Travel Guard, and app/account security entries rendered. | Screen navigation verified; settings/permissions were not changed. Device-backed checks depend on enrollment and OS evidence. |
| Recover | Locate, location history, Lost Mode, offline recovery, and Emergency Rescue entries rendered. | Navigation verified only. No remote command or share was issued. Without an enrolled device these flows cannot prove live recovery. The UI describes platform/server dependencies and unsupported capabilities. |
| Settings | Automatic location updates enabled; Location service reported running locally; last on-device observation included a timestamp and accuracy. | Values are consistent with the explicit local-only disclosure. Cloud reporting is a separate opt-in. No toggle or permission was changed. |

The displayed font scale was Android default (`1.0`). The long Settings content scrolls behind a persistent bottom navigation bar; the top-level controls remained visible and tappable in the captured view.

## Findings and remediation

### F-01 — Conflicting duplicate browser security headers (fixed on staging)

Before the change, the Next.js response and staging Nginx vhost supplied contradictory values: the app set `X-Frame-Options: DENY` and `Referrer-Policy: no-referrer`, while Nginx set `SAMEORIGIN` and `strict-origin-when-cross-origin`. This weakened/ambiguous edge policy on the deployed site.

Updated `/etc/nginx/sites-available/default` on the **staging** VM to set `DENY`, `no-referrer`, and `max-age=31536000; includeSubDomains`, backed up as `/etc/nginx/sites-available/default.pre-phone-site-audit-20261213`, passed `sudo nginx -t`, and reloaded Nginx. Fresh external responses show the same strict values from the app and proxy, including CSP `frame-ancestors 'none'` and `X-Content-Type-Options: nosniff`. Nginx is active after reload.

The staging Nginx site is maintained outside this repository; future configuration management should keep its canonical values aligned with the application middleware.

### F-02 — No registered device prevents end-to-end recovery validation (blocked)

The handset showed no registered devices. Therefore real authenticated owner selection, API location retrieval, cloud reporting, history, commands, consent revocation, and phone-to-web location matching were not tested. The safe next step is to sign into the intended verified account, confirm the Devices screen lists this phone, then test only owner-authorized flows with consent. Do not infer remote availability from the local preview.

### F-03 — Account verification/provider dependency (known staging blocker)

The staging release record reports the API database at migration `0007` and no configured production-grade SMS OTP delivery. New accounts remain phone-unverified and cannot enroll a recovery device until the supported verification provider is configured. No OTP was requested during this audit. Production remains NO-GO.

## Website and artifact verification

- `/` and `/download` returned HTTP 200. `/download` is the HTML download page; its APK link points to `/download/apk?sha256=...`.
- The APK endpoint returned 45,978,851 bytes with SHA-256 `e264f1881daa4e151b72e71fe026b723e1670679473e118254468c775ead63bc`.
- Pulled the installed handset APK read-only and compared it with a fresh public download: **both hashes matched exactly**. The phone is already running the current published artifact; no reinstall was needed.
- Unauthenticated `/dashboard` and `/admin` returned 307 to the same-origin `/login`; `/health/ready` returned 200; unauthenticated `/api/v1/auth/security-status` returned 401.
- After the Nginx fix, external headers showed `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Strict-Transport-Security: max-age=31536000; includeSubDomains`, `X-Content-Type-Options: nosniff`, and CSP `frame-ancestors 'none'`. Some headers appear twice because both layers emit the same policy; values are aligned.

## Tests run

- Android: `apps/android/gradlew.bat --no-daemon testDebugUnitTest --rerun-tasks` — **BUILD SUCCESSFUL**. `assembleDebug` also completed successfully (up to date); no APK was installed during this audit.
- Web: `npm run lint` — exit 0; `npx tsc --noEmit` — exit 0.
- Web E2E: `npm run test:e2e` — **26 passed**.
- Staging Nginx: `sudo nginx -t` — syntax successful; `sudo systemctl reload nginx`; `systemctl is-active nginx` — `active`; external header and route checks passed.
- Android recent error log: no matching `FATAL EXCEPTION`/`AndroidRuntime` entries in the inspected window.

These checks do not constitute a full authenticated-device recovery test, a production deployment, or a complete security audit. No app source or web source changed in this audit; the only deployed fix was the staging Nginx header correction. No DB, API, or customer data changed.

## Remaining release blockers

1. Verify SMS OTP delivery using the configured staging provider and a designated test account.
2. Enroll this phone with a verified owner account and test current authorized location sync in the app and website, including denial after consent revocation.
3. Exercise history and remote-command flows only after backend migrations, provider configuration, and a registered installation are verified.
4. Reconcile the staging API/database schema with the current feature set; do not run migrations against live data as part of this phone QA.
5. Keep the production readiness decision **NO-GO** until the controls in [the final audit](../recovery-intelligence/FINAL_AUDIT.md) are satisfied.

## Follow-up verification - 2026-12-13

This follow-up fixes the owner route gate in source and adds a public, synthetic-only preview. It does not deploy to the public staging site, touch either database, submit a real account, or access customer/device/location data.

| Area | Result | Verified evidence and limits |
| --- | --- | --- |
| Anonymous owner route | **PASS** | Added `/location` to protected prefixes. Playwright confirms an unauthenticated request returns 307 to same-origin `/login`; owner data is not rendered. |
| Synthetic demo | **PASS (local build)** | Added `/demo` and a landing-page entry. Fictional devices, areas, times, and accuracy labels are static client fixtures. Demo ring changes only local presentation and states no device was contacted. Browser test verified zero `/api/*` requests and no `traceback_access` cookie. No coordinates or external map tiles are included. |
| Web checks | **PASS** | `npm run lint`; `npx tsc --noEmit`; `npm run test:e2e`: **27/27 passed**. Coverage includes BFF ownership/session checks, anonymous `/location`/admin routing, consent withdrawal, stale/missing reports, map disclosure, offline hiding, history filters/deletion, headers and demo isolation. Test API responses are synthetic; they do not prove live provider behavior. |
| Optimized web build | **PASS** | `npm run build` completed; Next.js generated 39/39 static pages and included `/demo`. This is a local build; no release was deployed. |
| Database and migrations | **PASS (disposable environment only)** | `python scripts/test_backend.py`: **76 passed, 0 failed** on fresh isolated PostgreSQL/PostGIS and Redis, with migrations through the current Alembic head. The test runner removed its scoped disposable containers/network. Staging/production migration parity was not inspected or changed. |
| Android QA build | **PASS** | `apps/android/gradlew.bat --no-daemon assembleQa lintQa`: **BUILD SUCCESSFUL**. `apksigner` verified one signer and APK Signature Scheme v2. SHA-256: `AE250900D4F322A4DA91C3458F5F33FC7FFEB8D3D184F916BEA35A572B3DD934`. This local QA/debug signature is not the public release signer. |
| Connected handset | **PARTIAL** | CPH2691 / Android 17/API 37 remained connected. The QA-suffix app was installed alongside the public app, launched, and showed onboarding and sign-in without an app crash; then the QA package was removed. Package inventory afterward showed only `ai.traceback.android`. ADB reported no active mobile/Wi-Fi network. No login, account creation, enrollment, permission grant, location capture/upload, command execution or public-app data change occurred. The five screen observations above remain visual-only. |
| OTP and account creation | **NOT VERIFIED END TO END** | Mocked SMS provider tests and malformed OTP route tests pass. No live/staging SMS provider delivery or disposable account was used in this follow-up. |
| Device sync, history, remote ring/ack and offline device queue | **BACKEND TESTS PASS; PHONE FLOW NOT VERIFIED** | Disposable backend integration tests exercise persistence/authorization; web tests exercise mocked owner UI/BFF flows. The handset had no network and no loopback QA API was running on port 8102, so app-to-server sync, phone history retrieval, ring execution/device acknowledgement and offline queue replay were not exercised on the phone. Push-provider delivery remains unverified. |
| Public site/deployment | **NOT CHANGED** | No deployment or public write occurred. `/demo` is not yet available at the public staging URL until a separately authorized staging release. |

Read-only staging GET checks on 2026-12-13: `/` and `/download` returned 200; `/dashboard` redirected 307 to same-origin `/login`; `/demo` returned 404; `/qa-location` and `/api/qa/login` returned 404; `/api/devices` returned 401 without a session. The currently deployed `/location` returned 200 but its anonymous HTML contained no registered-device heading or coordinate fields; the new workspace middleware now redirects that path, so this specific route fix is **not yet deployed**. No owner session or device ID was used. Security headers on staging aligned to CSP `frame-ancestors 'none'`, `DENY`, `no-referrer`, HSTS `includeSubDomains` and `nosniff`. No staging configuration was changed.

Local standalone production smoke check: `/demo` returned 200 with the same headers; QA page/API routes returned 404. An HTTP request to `/location` without a trusted forwarded-HTTPS context returned 503 (fail closed); with the trusted HTTPS proxy headers, the middleware emitted a 307 login redirect. Release configuration must set `TRACEBACK_WEB_ORIGIN` to the exact HTTPS site origin and forward the HTTPS scheme. The development E2E suite independently verified same-origin 307 behavior.

### Verdicts

- **Competition demo:** **GO for local presentation** using the optimized build and synthetic-only `/demo`. Public staging currently returns 404 at `/demo`; staging publication requires a separately authorized release.
- **Production readiness:** **NO-GO.** Live OTP delivery, phone enrollment and consented cloud sync, physical remote command/ack, push wake-up, deployed schema parity, production secrets, backup/restore, monitoring, audit sink and rollback remain unverified or outstanding.

The sample cookie used by browser tests is a synthetic fixture, not a usable credential. The handset's public app and its data remain intact.

## Current follow-up - 2026-12-13

The current workspace shell can see one USB device: CPH2691 / Android 17 / API 37. Android package inventory shows `ai.traceback.android`, version 0.6.1. `127.0.0.1:8102` is not listening. This is a connectivity and artifact check only; no app screen interaction, account action, permission prompt, location capture/upload, remote command, or app-data mutation was performed in this follow-up. Do not infer live location or a new test result from ADB connectivity alone.

Fresh read-only staging probes returned `/demo` 404, `/location` 200, `/download` 200, `/dashboard` 307 to `https://tracebackai.praxoraa.dpdns.org/login`, and unauthenticated `/api/devices` 401. HTTPS response headers include CSP `frame-ancestors 'none'`, X-Frame-Options `DENY`, Referrer-Policy `no-referrer`, HSTS `includeSubDomains`, and `nosniff`. The stale anonymous `/location` response was not used to request or inspect any owner session/data; the workspace source fix is not deployed.

The last deployment record says staging DB revision 0007, but this follow-up did not query the live DB revision. Current repository Alembic head is 0013. The prepared [staging release checklist](../devops/STAGING_RELEASE_CHECKLIST.md) requires a read-only revision check before rollout and specifies backup/restore and application rollback evidence. No staging or production write occurred.

Physical OTP, verified enrollment, consented sync, history, ring execution/acknowledgement and offline replay remain **NOT VERIFIED**: the loopback QA API is stopped, and no approved disposable test account/device session was used. Preserve the handset's existing public app and data. RIE 2.0 remains gated on these existing flows passing first.

Regression checks run for the source/doc state: isolated backend integration **76 passed**; web TypeScript, scoped ESLint, optimized build and E2E **27 passed**; Android unit/lint/QA assembly **BUILD SUCCESSFUL**; documentation verification **PASS** (205 Markdown files, 1,073 links). The full ESLint scan did not complete and was interrupted; scoped changed-file lint passed. These are code checks, not physical phone flow results.

## Isolated QA execution update - 2026-12-13

This update supersedes earlier notes that the local QA API was stopped and no phone interaction occurred. The QA stack ran with API bound only to `127.0.0.1:8102`, private PostGIS and Redis, and synthetic disposable data. Readiness was 200; unauthenticated device API was 401; QA database migration head was `0013_append_only_audit`; backend integration passed **76/76**.

On connected CPH2691 / Android 17/API 37, QA package `ai.traceback.android.qa` was temporarily installed beside public `ai.traceback.android` 0.6.1. A disposable test account completed development phone linking and enrolled one device. Recovery history correctly displayed “Location consent required,” no saved report for the account, and zero queued offline events. User requested synthetic GPS only: **no physical coordinates were read or sent**. Local capture preview was stopped by force-stopping QA package, which was then uninstalled. Public app package/data were not changed.

Physical ring execution/acknowledgement and offline replay were not exercised: no paired authorized owner web session or consented synthetic report was submitted to this handset. A pending-command UI is not evidence of execution.

Read-only staging checks: `/demo` **404**, anonymous `/location` **200** (stale deployed route), `/download` **200**, unauthenticated `/api/devices` **401**. Recorded security headers: CSP `frame-ancestors 'none'`, X-Frame-Options `DENY`, Referrer-Policy `no-referrer`, HSTS `includeSubDomains`, and `nosniff`. Current host `130.210.115.125` rejected the available SSH identity (`Permission denied (publickey)`); older reachable VM is not the current host. Staging DB revision, role grants, backup/restore, and rollback target are **unverified**.

Tests: backend **76 passed**; Playwright **27/27**; Android forced unit tests, QA lint, QA assembly **BUILD SUCCESSFUL**; Next optimized build generated **39/39** static pages. Broad `npm run lint` has no captured successful exit and is **unverified**. No staging or production write/deployment occurred. Staging deployment requires an authorized SSH identity for `ubuntu@130.210.115.125` (do not send a private key in chat) or secure read-only DB access plus separate explicit staging deployment approval.

The local Next viewer is running at `http://localhost:3100`. Live local probes: `/demo` 200; `/location` 307 to `/login`; `/dashboard` 307 to `/login`; `/api/devices` 401; QA readiness 200. A standalone archive was verified locally (2,319 entries, no `.env*` files), SHA-256 `b27fa20b9a5e413710364c129884b3ef3f8c63fbefaeafdd8508d7f59e9ec6b9`, manifest branch `dev`, commit `6e6c75d9f29ff63cdfab08b46c8b135ed49f09da`, working tree modified. Archive: `C:\Users\ABHISH~1\AppData\Local\Temp\traceback-web-staging-20261213-3e4ccf4b3dc044a198fca52a1d2739fb.zip`. Review artifact only; no deployment or staging backup/rollback proof.

### Anonymous `/location` source remediation

The app already has a middleware route guard; added a second server-component check so `/location` redirects to `/login` before rendering its owner viewer when the access cookie is absent. TB-054 now requires this additional guard. Focused Playwright test passed **1/1**, and targeted ESLint passed. Anonymous live staging still returns 200 at `/location`; the public result therefore remains unresolved until staging is safely updated and retested. No live files or data were changed. Current staging SSH is denied; do not treat the local route test as staging proof.

A fresh production standalone build completed; production-mode local smoke tests with `Host: tracebackai.praxoraa.dpdns.org` and `X-Forwarded-Proto: https` returned `/location` **307** and `/dashboard` **307** to canonical `/login`; `/api/devices` returned **401**. Review archive verified: 2,272 files/entries, zero environment files, SHA-256 `21a6393879562f8958b39068931a5ebed153e1b93bed5cd97a6cfa2ae5620cbc`. Both previously used and laptop default SSH identities were rejected by current staging host. The public route still returns 200; source fix is not deployed. No live backup, migration, or release switch occurred.
