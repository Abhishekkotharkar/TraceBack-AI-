# Changelog

## 2026-12-20 - Prepare staging web update for deployed API

- Confirmed the staging VM runs web release `20261213-1` and a healthy API against PostGIS at migration `0007_unverified_contact_phone`. Its OpenAPI contract lacks newer command, address, safe-zone and advanced-history endpoints; the public site still serves `/demo` as 404 and anonymous `/location` as 200.
- Added a server-controlled baseline API view for the public staging web release. It keeps saved devices, map and reported fixes available while identifying or hiding unsupported controls. No API or database migration is part of this change.
- Added a focused synthetic browser check for the baseline view; it passed 1/1. Web TypeScript and lint passed. CI now packages the tested Linux standalone artifact with its commit revision for a web-only release. No artifact activation or public service change has occurred yet.

## 2026-12-20 - Verify release candidate and synchronize branches

- GitHub Actions run [50617544513](https://github.com/Abhishekkotharkar/TraceBack-AI-/actions/runs/50617544513) passed all CI jobs on `04cdbdf`: backend integration, web build/production smoke/Playwright E2E, and Android QA unit tests/lint/assembly.
- Fast-forwarded `main` to the green `dev` commit. The only repository workflow is CI; no deployment workflow ran and the public deployment was not changed.
- Confirmed the local portal serves `/login` and `/demo` with 200 and redirects anonymous `/location` to `/login` with 307. The isolated phone QA stack remains unavailable because Docker Compose is unavailable, Redis and port 8102 are closed, and `adb` is missing from this shell. No phone location was collected.
- Public read-only probes still show `/demo` 404, anonymous `/location` 200, and anonymous devices API 401. Production remains **NO-GO**; the source/deployment mismatch and release controls are unresolved.

## 2026-12-20 - CSP nonce and isolated browser verification

- Render the web root layout per request so script-bearing routes, including `/demo`, receive the nonce emitted by the strict-dynamic CSP. Add the acceptance rule to TB-054.
- Run E2E in its own QA-disabled Next dev server. Add a standalone production smoke command for nonce-bearing demo scripts, protected redirects, anonymous API denial, QA route absence, and CSP/HSTS headers.
- Local focused Playwright checks passed for demo isolation (1/1) and the registration/sign-in UI flow (1/1); local login returned HTTP 200. The local build stalled during trace collection under workstation memory pressure, but CI run [50606659395](https://github.com/Abhishekkotharkar/TraceBack-AI-/actions/runs/50606659395) passed the standalone build and nonce/security smoke check.
- Android QA tests, lint and assembly passed locally. The full backend suite was not run in this follow-up. Live staging remains unchanged and mismatched (`/demo` 404; anonymous `/location` 200); no deployment or production data change occurred. Production remains **NO-GO**.

## 2026-12-20 - Align E2E origin and synthetic session

- CI run [50606659395](https://github.com/Abhishekkotharkar/TraceBack-AI-/actions/runs/50606659395) on `6398854` passed web audit, lint, TypeScript, the standalone production build and smoke check, backend integration, and Android QA. E2E failed: synthetic owner cookies were scoped to `localhost` while the test server URL used `127.0.0.1`, and anonymous redirect checks compared those different origins.
- Align the E2E server URL and synthetic-cookie default to `localhost`, matching the development middleware's canonical redirect origin. The 11 affected owner/admin/offline/history browser cases passed locally. CI run [50608206393](https://github.com/Abhishekkotharkar/TraceBack-AI-/actions/runs/50608206393) then passed backend, Android, web build and production smoke, but two history/selection tests still failed on visibility assertions. Increase Playwright's assertion timeout to 15 seconds and include concise assertion details in failure annotations; a rerun is pending. No full-suite green result is claimed.
- Align the E2E server URL and synthetic-cookie default to `localhost`, matching the development middleware's canonical redirect origin. The 11 affected owner/admin/offline/history browser cases passed locally. CI run [50608206393](https://github.com/Abhishekkotharkar/TraceBack-AI-/actions/runs/50608206393) passed backend, Android, web build and production smoke, but two history/selection tests still failed. Run [50612157163](https://github.com/Abhishekkotharkar/TraceBack-AI-/actions/runs/50612157163) exposed the details: 5x playback moved too quickly for the pause-state test, and a recovery error locator matched duplicate text. Playback now uses 1x for the state-transition assertion and waits 10 seconds for completion; its test passes locally. The selection error check now chooses the first exact matching message; its test passes locally. Failure annotations include concise locator details up to 700 characters. The last selector/annotation update awaits CI; no full-suite green result is claimed.
- No staging or production deployment occurred. `/demo` is still absent and anonymous `/location` still returns 200 on the public deployment; production remains **NO-GO**.

## 2026-12-20 - Stabilize web release verification

- Fix the background-poll E2E harness to call active interval callbacks only; the page has independent location and command-status polling timers, and React may replace them during the test. The focused polling test passed after this correction.
- Keep the standalone production build and smoke check before browser tests, and run E2E against a separate QA-disabled Next dev server because the production origin guard requires a trusted HTTPS proxy. Upgrade `actions/setup-node` to v5 for the runner's Node 24 runtime.
- Local web lint and TypeScript passed. Focused map, security-header, date-filter and polling checks passed. A full run against the already-running local QA portal had a QA/owner login-fixture mismatch and later `ERR_CONNECTION_REFUSED` navigation failures (17/32 failed); the cause is unverified and it is not counted as a product-suite pass.
- CI run [50530087477](https://github.com/Abhishekkotharkar/TraceBack-AI-/actions/runs/50530087477) on `c34faa3` passed the standalone web build, backend tests, and Android QA tasks, but E2E failed. Run [50531027611](https://github.com/Abhishekkotharkar/TraceBack-AI-/actions/runs/50531027611) also passed those jobs. Sanitized failure annotations were added in the follow-up; run [50531912672](https://github.com/Abhishekkotharkar/TraceBack-AI-/actions/runs/50531912672) still failed web E2E. Authenticated job logs are unavailable from this workstation. No deployment occurred. Live still returns `/demo` 404 and anonymous `/location` 200; production remains **NO-GO**.

## 2026-12-20 - CI follow-up for dev release

- Pushed `d4d64b5` to `dev`; GitHub CI passed backend tests, failed web E2E, and failed Android SDK setup before Android unit/lint tasks ran. The web build was skipped after E2E failed. See [CI run 50526269205](https://github.com/Abhishekkotharkar/TraceBack-AI-/actions/runs/50526269205).
- Updated GitHub Actions checkout, Java, and Android SDK setup actions to Node 24-compatible releases after the Android SDK setup step failed under the runner's Node 24 migration. This is a CI compatibility remediation; the exact action error details are not exposed by the unauthenticated run page.
- The follow-up run confirmed SDK setup succeeds and Gradle runs, but the debug test/lint step fails. The wrapper was tracked as mode `100644`; it is now `100755`. CI now runs the locally verified QA tasks (`testQaUnitTest lintQa assembleQa`) to validate the isolated QA build. The web E2E job failed in that run.
- `main` remains unchanged pending a passing web and Android CI run. Production remains NO-GO.

## 2026-12-20 - Recheck production release gate (read-only)

- Public anonymous probes: `/demo` returned 404, `/location` returned 200, and `/api/v1/devices` returned 401. HTML responses included the expected browser security headers.
- Source/deployment mismatch is confirmed for the demo and protected location route. No production deployment, migration, database write, or service restart occurred.
- Latest full web E2E run: 28 passed, 4 failed (two navigation timeouts and two history-refresh assertions). Two isolated reruns hit Next.js dev-server memory-allocation errors; the one-worker run exited before the test body. Afterward, local port 3100 refused connections, port 3001 redirected anonymous `/location` to `/login` (307), and `/demo` on port 3001 timed out after 10 seconds. `git diff --check` passed.
- `dev` is at `031a5d5`; the 52-file tracked diff and 5 new files are not committed. `main` remains at `bd9f177`. No branch was pushed and the CI workflow has no deploy job.
- Production remains NO-GO pending live database/privilege verification, a verified backup/restore and rollback, production providers, physical-device acceptance, and a passing regression run.

## 2026-12-19 - Recheck public release gates (read-only)

- Confirmed the public HTTPS origin is reachable: `/`, `/login`, and `/health/ready` returned 200; anonymous protected APIs returned 401; `/history` and legacy admin/portal routes redirected to same-origin login. Tested HTML routes returned CSP, HSTS, Permissions-Policy, Referrer-Policy, nosniff and frame-denial headers.
- Found two release blockers: anonymous `/location` returned 200 rather than redirecting to login, and `/demo` returned 404. The deployed revision cannot be matched to the local checkout; the `dev` checkout has 52 modified tracked files and 5 untracked paths.
- No credentials, private account/location data, or write endpoints were used. No deployment, migration, or live mutation occurred. Production remains **NO-GO**; see the current evidence in `STATUS.md` and unresolved controls in `docs/recovery-intelligence/FINAL_AUDIT.md`.

## 2026-12-19 - Upgrade owner location history

- Replace the simulated `/history` page with the owner-authenticated history viewer and add a full-width responsive history workspace to `/location`: quick/custom time filters, chronological server fixes, GPS accuracy and receipt time, map-synchronized playback with 1x/2x/5x controls, pagination-aware counts, address disclosure, and confirmed deletion.
- Expose the existing owner-confirmed Ring/Stop controls on `/history`, using the same authenticated command API and signed acknowledgement status as `/location`.
- Keep playback available across automatic device-status polling without replacing its loaded or date-filtered history snapshot. Preserve the snapshot through transient poll errors; clear it when owner access is denied.
- Verification: web Playwright E2E **31/31 passed**, including selected-point/map playback and a forced poll regression; focused Ring control E2E **1/1 passed** with a mocked API, asserting the 60-second request and pending state. TypeScript, lint on changed web files, and documentation validation passed. Browser tests used mocked fixtures only. The handset did not receive a ring command, so actual notification sound/acknowledgement is unverified; no staging or production deployment occurred.

## 2026-12-19 - Upgrade the owner recovery dashboard

- Add server-report freshness and battery state, 30-second visible-page refresh, light/dark theme, animated stationary last-known marker with accuracy circle, and owner-selected saved-point directions.
- Add on-demand, consent/ownership-checked reverse geocoding with attribution, approximation and third-party sharing disclosure; disable address lookup for isolated QA fixtures.
- Keep the existing map, owner authentication, history APIs and signed Android command controls. Respect reduced-motion preferences; disable the Next.js development indicator.
- Verification: local web E2E 28/28; production build, type check and lint passed; disposable backend integration suite 76 passed. No physical-device, staging or production deployment was performed.

## 2026-12-19 - Automatically load the owner recovery map

- Remove the extra Load map tiles button from the authenticated web owner view. A server-authorized location now loads automatically, with map provider viewport disclosure and attribution kept visible. No-report states still show no map.
- Update the E2E expectation for automatic loading. Product tests were not run and no site was deployed.

## 2026-12-19 - Match web recovery basemap to Android

- Change the web owner recovery map's default light basemap from OpenFreeMap Positron to Liberty, matching the Android map style. Update its E2E tile mock to the same style URL. The location marker remains sourced from the server-authorized device report.
- This aligns map appearance; it does not change which location report is displayed or make the synthetic QA fixture the phone's current position. No live site was deployed.

## 2026-12-19 - Show the server-saved report on Android Home

- Make Home's selected-device map use the latest owner-authorized server report, matching Recovery and the local web portal. Show a clear last-seen timestamp and accuracy; keep this handset's in-memory preview behind a separate choice and its one-shot location action out of the saved-device view.
- Clear saved reports on failed refresh or consent withdrawal, and reconcile the phone's stale consent cache only after an authorized history response for the same user, device and ownership epoch. Guard against an older read restoring data after consent changes.
- Require explicit acceptance of the configured OpenFreeMap viewport disclosure before constructing Android's map view or loading tiles. Correct Home's outdated automatic-location explanation.
- Verification: QA unit tests and APK assembly passed; the updated APK installed on the connected phone. Home rendered the same synthetic report seen earlier in the local web portal: `19 Dec, 13:20`, ±18 m. The local database retained one saved report. A transient handset-only automatic session was observed during testing, then stopped; the final QA preference was off and no service was running. Fresh map-disclosure acceptance and real GPS sync were not exercised. No staging or production change was made.

## 2026-12-19 - Confirm the same synthetic map on the QA phone and web

- Reinstalled the local QA APK and verified Recovery > Locate a device renders the same server-saved synthetic fix as the local owner portal: observation time `2026-12-19T07:50:54.852Z`, accuracy 18 m; web coordinates `37.422000, -122.084058` and one history entry.
- During sign-in, the Home screen unexpectedly started an on-device-only location session. No point was uploaded. Disabled Automatic location updates, restarted the app, and confirmed no new local fix was captured while the saved synthetic map still rendered. Foreground permission remains allowed; background access is denied.
- This verifies only the fixed synthetic fixture, not the phone's current location. Production and staging were untouched.

## 2026-12-19 - Separate location consent and verify local phone-to-web sync

- Keep owner location-sharing consent separate from Android's per-installation OS permission. Android reports its current foreground permission state through an owner/installation-scoped endpoint; the backend requires both grants for location upload and read. Consent withdrawal still revokes the permission record and location access.
- Record the explicitly authorized product consent on the connected QA phone and confirm approximate foreground location is allowed; background access stays off.
- Verification: local API readiness returned HTTP 200 with PostgreSQL/PostGIS/Redis healthy. The connected Android 17 synthetic-only instrumentation test passed (1 test, 0 failures, 0 skips); it signed, uploaded, and read back fixed coordinates `37.4219999, -122.0840575` at 18 m accuracy. The local owner portal rendered `37.422000, -122.084058`, ±18 m, with one history fix for the same device. No GPS was read. QA test build/unit checks previously passed and the isolated backend suite passed 76 tests with three dependency deprecation warnings.
- Limitation: the test runner returned to the launcher and the QA package was absent from the active package list afterward, so post-upload rendering inside the Android UI was not independently observed. Real-location upload, background tracking and production sync remain unverified; production remains **NO-GO**.

## 2026-12-19 - Check shared local account enrollment

- Verified the signed-in QA app and owner portal target the same loopback API. The local database has one email account but no verified phone credential or enrolled device; both views correctly show no device, so there is no server-saved location to reflect. Location sync was not run because ownership verification, enrollment and location consent are prerequisites. No live GPS or production service was used.

## 2026-12-19 - Recover from expired local QA sessions

- When the loopback QA database is recreated, an old Android access token can no longer refresh. The QA client now clears the invalid session, stops cloud reporting, purges queued location reports and cached owner data, and returns to sign-in instead of remaining in a stale signed-in shell.
- Verification: `:app:testQaUnitTest :app:assembleQa` passed; the updated QA APK was installed on the connected CPH2691 and visibly returned to sign-in after its stale QA session was rejected. Loopback API readiness returned 200; local login returned 200; anonymous `/location` redirected with 307. Current QA database is deliberately tmpfs and has `users=0`, `devices=0`; same-account location sync awaits a new local QA account, phone verification, enrollment and explicit consent. No real GPS or live services were used.

## 2026-12-19 - Explain and recover from paused location access

- Preserve the server denial code in the owner viewer and show the phone-side steps to record consent, enable Android location access and start cloud reporting. The map and coordinates remain hidden until an authorized server read succeeds; successful refresh clears the old error.
- Verification: targeted Playwright denial-and-recovery test passed (1/1); `npx tsc --noEmit` and targeted ESLint passed. No live or real location was used.

## 2026-12-19 - Reconcile server location-consent denial

- Preserve structured API error codes in Android. On server `location_consent_required` or `location_permission_required`, clear stale local consent, synchronized location and queued reports; disable cloud auto-resume; stop and clear an active cloud session; and show the existing explicit consent recovery action. Local-only mode remains independent, and consent is never granted automatically.
- Return structured consent and installation-permission denial codes from location-report uploads so Android can handle upload and history failures consistently.
- Verification: `:app:testQaUnitTest :app:assembleQa` succeeded; isolated PostgreSQL/PostGIS/Redis backend suite passed **76 tests** with three dependency deprecation warnings. Installed and opened the updated QA APK on CPH2691 with location access denied; the app showed “The server no longer has active location consent” and “Record location consent.” No consent was recorded and no real location was collected. Production was not changed.

## 2026-12-18 - Android recovery refresh

- Refresh enrolled devices after password login and discard stale history when owner, selection or ownership epoch changes.
- Configure the QA Android test build type and add an explicitly invoked, loopback-only signed synthetic location upload test.
- Physical QA verification: the connected OnePlus ran the instrumented fixture successfully (`OK (1 test)`). The local web portal, signed in with the same disposable QA account, returned the selected device's synthetic location and rendered `37.422000, -122.084058`. The loopback API and web services were healthy.
- The synthetic fixture does not invoke Android's location provider. A later app launch was followed by Android Settings showing location permission granted and an AppOps entry for recent FINE_LOCATION access; the source is unverified. We then selected “Don't allow” in Settings and verified fine, coarse and background permissions all report `granted=false`; the QA app remains stopped. No live account, staging or production data was used.
- The Gradle connected-test task failed after its install cycle lost the prepared local session; the packaged test APK was then run directly with `adb shell am instrument` after re-login, enrollment and consent. The QA account has two same-label test devices because re-enrollment created a fresh installation; the portal check selected the new one. Full recovery acceptance and live-account checks remain open.
- Follow-up screenshot: an enrolled device is listed, but the owner history request returns the server-side consent-required state and the portal hides the point. The API checks account consent before querying history, so this response does not prove whether saved history exists. No live consent or real location was changed or collected.

## 2026-12-17 - Consent-first location and sync guidance

- Default local automatic location updates to off so sign-in and Home do not request location permission or start capture. Resume local sessions only after an explicit Settings opt-in.
- Make the Android recovery screen direct unverified owners to phone verification and clarify that sign-in does not enroll a device or sync local-only positions. Explain the same enrollment and sync requirement in the web empty state.
- Verification: Android `:app:testDebugUnitTest :app:assembleQa` succeeded; web ESLint and `tsc --noEmit` passed. The rebuilt QA APK signed in on the connected CPH2691 without requesting location permission; the recovery screen showed the verification CTA. API and web still correctly showed zero enrolled devices for the unverified disposable account, so no location was available to sync.
- No live account or production system was used. During the initial pre-fix QA launch, the app entered its local-only update state after the Android location prompt was accepted; because no device was enrolled, no report was accepted by the server. That QA install was removed with its data and permission, then the updated QA APK was installed and left location permission denied. Whether the old build read a local fix could not be established. Actual verified enrollment and synthetic handset-to-web sync remain unverified.

## 2026-12-17 - Local owner session routing

- Keep local QA credentials under `/api/qa` and select the recovery data source at page entry. Clear the local routing hint on logout or a normal sign-in. Prevent silent account switching on failed refresh.
- Exclude retained Next release builds from ESLint and Docker contexts. Keep generated competition evidence outside Git, Docker contexts and the product documentation inventory.
- Pin the browser runner to local services and disable reuse of unrelated servers. Windows shutdown still required manual cleanup after 27 successful case reports.

## 2026-12-13 - Incomplete web deployment and availability incident

- Connected to the current staging host using an existing authorized SSH identity. Retained active release `20261213-1`; prepared candidate `20261213-2` without switching the service symlink.
- Locked Linux dependency installation completed, but Next.js compilation did not complete. The candidate is not a deployable artifact. No migration, API release, or swap configuration was performed.
- Follow-up SSH timed out during banner exchange; HTTPS homepage returned no response within 12 seconds. The last observed web service was active, but current service health and remote build termination are unverified. Memory pressure is suspected, not proven. Requested operator recovery through Oracle Console and moved artifact preparation to local Linux Docker.

## 2026-12-13 - Staging and physical-flow audit follow-up

- Added a feature matrix separating workspace, local test, staging and physical-device evidence.
- Prepared a staging-only release checklist for `/demo` and `/location`, with migration read-only gates, encrypted backup/restore evidence, smoke checks and safe rollback. No deployment or migration was performed.
- Read-only staging checks: `/demo` 404, `/location` 200, `/download` 200, anonymous `/dashboard` 307 to same-origin `/login`, unauthenticated `/api/devices` 401; required security headers were present. Live DB revision was not queried; the last deployment record reports 0007 while source head is 0013.
- Isolated PostgreSQL/PostGIS/Redis suite: **76 passed**, 3 upstream deprecation warnings. Android `testDebugUnitTest lintQa assembleQa`: **BUILD SUCCESSFUL**. Web TypeScript and targeted ESLint passed; web E2E **27 passed**. Full `npm run lint` was interrupted after prolonged no-output execution. The optimized web build **passed**, including `/demo`, `/location` and 39/39 static pages.
- ADB sees CPH2691 / Android 17 / API 37 with public app 0.6.1. Loopback QA API port 8102 is stopped, so OTP, enrollment, consented sync, history, physical ring acknowledgement and offline replay were not run on-device. No account/location data was accessed.
- RIE 2.0 remains deferred until existing physical recovery flows pass; no risk scoring or theft inference was added. Production remains NO-GO.

## 2026-12-13 - Protected owner route and isolated demo QA

- Added `/location` to protected routes, closing the anonymous direct-route gap while preserving same-origin login redirects.
- Added `/demo` and a homepage entry for an isolated synthetic walkthrough. It uses fictional fixtures only, makes no API requests, creates no session, loads no third-party map, and labels ring as a local preview with no device contact.
- Added Playwright coverage for demo isolation and protected owner routing; amended owner UI tests to use a synthetic test session after protecting the route.
- Verification: backend PostgreSQL/PostGIS/Redis integration 76/76; web lint, type-check and optimized build pass; Playwright 27/27 pass; Android `assembleQa lintQa` pass; QA APK v2 signature verified. The QA package was temporarily installed to check startup/sign-in on the connected handset and then removed. No real login, location collection or upload occurred.
- No staging or production deployment/database change occurred. Live OTP delivery, phone enrollment/sync, physical command execution/acknowledgement and push delivery remain unverified; production remains NO-GO.
- Read-only public staging smoke checks confirmed `/demo` is not deployed yet and the anonymous `/location` response still serves a data-free shell; `/api/devices` remains 401. Local production smoke also identified required `TRACEBACK_WEB_ORIGIN` configuration (fail-closed 503 when absent/mismatched). These findings were recorded without writing to staging.

## 2026-12-12 - Connected phone spot-check

- CPH2691 on Android 17/API 37 launched the installed TraceBack 0.6.1 app without an AndroidRuntime crash. With existing foreground location permission, the on-device location preview rendered a map marker and accuracy circle; no report was uploaded. The Devices screen showed no registered devices. Background location is not granted. No sign-in, enrollment, permission change, APK installation, or app-data change was performed; remote account sync and background behavior remain unverified.

## 2026-12-12 - Local TraceBack phone gateway connection

- Configured the ignored local TraceBack environment to use the connected phone's gateway key and a USB ADB loopback forward. Added a development-only Docker Desktop host alias; production gateway requests still require HTTPS.
- Sent one test challenge through the website API. It returned 202 without exposing the OTP, and the phone app recorded a sensitive, masked SMS as `SENT`; carrier delivery confirmation was not received. Gateway provider tests passed 7/7; web lint, TypeScript and Playwright passed (26/26). Fixed fresh-database migration collisions in revisions 0010/0011 and a geofence SQLAlchemy cartesian-product query; the full isolated PostgreSQL/PostGIS/Redis backend suite then passed 76/76 with 3 upstream deprecation warnings. Production remains NO-GO. No staging or production service was changed.

## 2026-12-12 - Free OTP Gateway transport for TraceBack verification

- Added a server-side `free_otp_gateway` SMS transport for existing TraceBack-generated OTPs and account phone-link challenges. The web and Android clients retain the existing TraceBack API flow.
- Requires a backend-only gateway API key and HTTPS URL in production. Development HTTP is limited to loopback; real provider selection suppresses development-code disclosure. Gateway errors fail closed and do not expose provider response details.
- Verification: mocked gateway/Twilio SMS transport tests passed 6/6, Python compilation passed, and `git diff --check` passed. No live gateway credentials were configured and no staging/production service was changed.

## 2026-12-11 - Unified TraceBack portal and map-first recovery UI

- Removed the visible local QA portal badge and extra QA entry presentation. Local QA continues through the same sign-in page only when the isolated API is configured at loopback HTTP port 8102; production middleware returns 404 for `/qa-location` and `/api/qa/*`.
- Owner and administrator accounts now share the same sign-in. Post-login navigation uses the authenticated server role; the `/admin` route checks the current bearer session and server role, while sensitive counts continue to require fresh MFA. Added a same-origin account security-status BFF route.
- Reworked web Recover into a responsive map-and-device-panel layout, retaining provider disclosure and server-only location details. Refined Android Home to distinguish the current phone's local position from registered account devices.
- Verification: web lint, TypeScript and Playwright 26/26 passed. Android unit tests passed 29/29 and `assembleDebug` passed. Debug APK: `apps/android/app/build/outputs/apk/debug/app-debug.apk`, version 0.6.1, SHA-256 `3EB2CD4184DF167917DB8DFFA493579F31869507943C527A8BBEDA420E8508ED`. It was not installed; the connected phone's app was left unchanged because the approved update target is a signed public release. Physical UI and live-site checks remain NOT RUN. No deployment or publication occurred; production remains NO-GO.
- Local web preview on 2026-12-12 responded on `http://127.0.0.1:3001/`; `/`, `/login`, and `/location` returned 200 and `/qa-location` redirected to `/location`. The ignored local QA target is `http://127.0.0.1:8102/`, but that API is not listening, so QA sign-in and location retrieval were NOT RUN. No live site was changed.

## 2026-12-11 - Security remediation continuation (F-01..F-14)

- Fixed local protected-route `Invalid URL` behavior by validating the configured production web origin and emitting same-origin `/login` redirects. Added per-request CSP nonce and browser security headers. Disabled the incomplete public `/admin` UI while retaining backend role/MFA authorization for admin APIs.
- Added dedicated PostgreSQL bootstrap, migration, and non-superuser runtime roles for fresh Compose databases; added append-only/no-truncate triggers for application audit tables; `/health/ready` now fails closed unless the database is at migration `0013_append_only_audit`.
- Added optional Twilio SMS transport that fails closed when real configuration is absent, plus transport tests. Updated vulnerable pinned Python dependencies; npm and Python dependency audits report zero known vulnerabilities.
- Added encrypted `age` PostgreSQL backup and guarded disposable-database restore scripts, a GitHub Actions CI workflow, and generated web/backend CycloneDX SBOMs. Added Android notification settings guards, KTX cleanup, extraction rules, and monochrome icon metadata.
- Verification: Playwright 24/24 passed; web lint and TypeScript passed; npm audit 0 findings; pip-audit 0 findings; selected backend suite 39 passed in a fresh temporary environment; static Alembic head 0013 and Python compilation passed. Android unit tests (29) and `lintDebug` passed; lint still reports 18 warnings/advisories. Full backend integration was blocked by the absent Docker Desktop Linux engine. Web production build and live database migration were not run.
- Public, unauthenticated read-only checks still show the old deployed artifact (`/dashboard` redirects to `https://localhost:3000/login`; `/admin` returns 200). No production configuration/data, deployment, credentials, paid services, or app publication were changed. Production remains NO-GO.

## 2026-12-11 - Full source, app, and website audit continuation

- Updated [FINAL_AUDIT.md](docs/recovery-intelligence/FINAL_AUDIT.md) with fresh evidence: 36 backend unit/schema tests passed with synthetic settings, web lint and TypeScript passed, Android release lint passed, static migration head is `0012_single_admin`, and the isolated API suite was blocked by unavailable Docker Desktop.
- Reproduced one Playwright failure (21 passed, 1 failed) on the unauthenticated `/dashboard` route, which reports Next.js `Invalid URL`. Reconfirmed public protected routes redirect to `https://localhost:3000/login` and `/admin` exposes a synthetic preview without authentication.
- The site login page identifies the experience as a prototype using simulated data. Production remains NO-GO. No application behavior, deployment, server configuration, or published artifact was changed.

## 2026-12-11 - RIE Phase 9 audit continuation

- Reviewed the existing production audit against the current checkout and retained the NO-GO verdict.
- Documentation verification passed with 202 Markdown files and 1,044 relative links; `git diff --check` passed. No new product tests or live-service checks were run. No deployment or app publication occurred.

## 2026-12-10 - Read-only live website audit

- Verified the public TraceBack domain serves the owner-recovery portal over HTTPS. `/` and `/login` returned 200; `/health/ready` returned `{"status":"ready"}`; unauthenticated device and security-status APIs returned 401; HTTP redirected to HTTPS.
- Found `/devices`, `/retailer`, and `/dashboard` redirect to `https://localhost:3000/login`. `/admin` is publicly reachable as a synthetic preview with no authentication, and the public landing page says `Local QA portal`. HSTS, frame/content-type/referrer headers were present; CSP and Permissions-Policy were absent on the tested pages.
- Confirmed the repository still contains Android, iOS, and one Next.js web app; `apps/admin` and `apps/retailer` are documentation-only folders, with their route content (where implemented) under `apps/web`. No login, real account data, coordinates, or live configuration was accessed or changed. The exact deployed revision and migration level remain unverified.

## 2026-12-10 - Connected QA handset smoke check

- Built the isolated QA APK from the current workspace and updated only `ai.traceback.android.qa` over USB. The v0.6.0 artifact is `apps/android/app/build/outputs/apk/qa/app-qa.apk` (SHA-256 `B1EA18BDC46B3EA03988AD42BA6D8D3AB8FC2F85D6866DAC85573FFB03C10CA1`); the dirty workspace does not provide commit provenance. The regular and staging app variants and their app data were left untouched.
- Verified the QA app launches without an observed crash, navigates Welcome to sign-in, and validates a blank email locally. No credentials were entered and no account was switched.
- Forced a fresh Android unit-test run from `apps/android`: `:app:testDebugUnitTest --rerun-tasks --no-daemon` passed 29 tests, with 0 failures.
- Server-backed handset checks remain NOT RUN: local API port 8102 had no listener, USB reverse was not configured, Docker Desktop's Linux engine was unavailable, and location/notification permissions were denied. Enrollment, upload, second-session visibility, offline Last seen, account isolation and consent revocation are not verified. No confirmed app defect was found in the smoke check; no deployment, release or app publication occurred.

## 2026-12-10 - RIE Phase 9 final security and production audit

- Added [FINAL_AUDIT.md](docs/recovery-intelligence/FINAL_AUDIT.md) with security findings, platform/integration limits, reproducible check results and production release requirements; verdict is NO-GO.
- Hardened Android recovery notification calls against a permission revocation race by handling `SecurityException`. Narrowed three Playwright assertions to the intended recovery panel or message after new UI panels made the original selectors ambiguous.
- Verification: 34 selected backend tests passed; backend compilation and migration graph inspection passed; web lint, TypeScript, production build and 22 Playwright E2E tests passed; Android had 29 unit tests pass and lint pass (0 errors, 38 warnings). Full DB integration was blocked by unavailable Docker; full npm audit reports six development advisories; Android release build failed closed without a configured approved HTTPS API URL; iOS and physical device tests were NOT RUN. `python scripts/verify_docs.py` passed (202 Markdown files, 1,043 relative links, 53 requirements and 53 planned acceptance cases); `git diff --check` passed.
- No production/staging changes, release publication, paid service, real customer location data, or commit.

## 2026-12-10 - RIE Phase 8 offline recovery research

- Added a platform feasibility matrix, pre-prototype threat model, staged prototype gates and proposed measurable BLE test criteria.
- Updated offline recovery, Bluetooth, anti-stalking, platform feasibility, architecture decision, acceptance traceability, task backlog and RIE planning documentation. Android/iOS background limits, permission boundaries, ecosystem tracker-alert limitations and the existing code status are stated explicitly.
- Research only: no BLE scan/advertise code, sighting endpoint, protocol, feature flag, migration, production setting, APK or deployment was created. Physical-device, battery and anti-stalking experiments were NOT RUN; AT-022 through AT-024 remain NOT RUN.
- Verification: `python scripts/verify_docs.py` PASS (201 Markdown files, 1,032 relative links, 53 requirements and 53 acceptance cases); `git diff --check` PASS. The validator reports zero product tests run. Automated app/backend tests were not run because no runtime code changed.

## 2026-12-10 - RIE Phase 7 AI recovery assistant

- Added an owner/current-epoch recovery-assistant API and normal-session web BFF. Retained location/history/telemetry is included only with active account consent and a recorded active installation permission grant; answers distinguish saved observations, unknown connection state and reported accuracy uncertainty.
- Added deterministic local question handling and an opt-in, explicitly configured local Ollama intent classifier. Only the bounded question is sent to Ollama; no device data, coordinates, telemetry, history or credentials are sent. Ollama failure uses deterministic rules. No external AI provider is integrated.
- Added selected-device owner UI and a separate explicit JSON incident-summary download action. No automatic authority submission, identity inference, CCTV access or command execution is implemented.
- Verification for this change: docs validation passed (197 Markdown files, 988 relative links, 53 requirements/acceptance cases); backend Python compilation, web lint, TypeScript, optimized Next.js build and `git diff --check` passed. Automated tests were NOT RUN. No PostgreSQL/Redis runtime integration, physical-device, configured Ollama or production/deployment check was performed; Phase 7 remains unverified at runtime.

## 2026-12-09 - RIE Phase 5 consent-based safe zones

- Added owner/current-epoch safe-zone CRUD, PostGIS-backed distance evaluation, accuracy-circle uncertainty handling, stale/future/out-of-order suppression, first-fix baselines, separate entry/exit preferences and audit events.
- Added transactionally recorded, deduplicated in-app geofence notifications and an owner web panel for map/coordinate center selection, radius configuration, edit, disable, delete and alert history. Tile styles must use HTTPS and are loaded only after the existing provider disclosure.
- Consent withdrawal now serializes with safe-zone writes, report ingestion and alert-history reads; it pauses existing zones and clears their baseline. Alert records cascade with retained location deletion. No push delivery or native safe-zone UI is claimed.
- Verification: 14 backend tests (9 geometry cases, model inventory and 4 location regressions), Python compile, web lint, TypeScript, optimized build, seven Playwright BFF tests, docs verification and diff check passed. PostGIS/API integration and migration 0010 were NOT RUN because Docker Desktop's Linux engine was unavailable. No physical-device or production checks were run.

## 2026-12-09 - RIE Phase 3 location history

- Added TB-049 for owner-controlled, consent-gated history using only server-saved fixes. Backend history now supports timezone-aware date bounds, stable keyset pagination, current-owner/epoch/installation authorization and auditing.
- Added owner retention preferences (1, 3 or 7 days; seven-day service cap), immediate active-store purge on reduction, a B-tree access index and PostGIS GiST location index in migration 0008. Current owners can delete the device's current-epoch locations and telemetry even after location consent is withdrawn; reads remain consent-gated.
- Extended the existing web recovery view and isolated QA route with date filters, chronological fix timeline, start/end map markers, accuracy visualization, explicit non-verified connector copy, discrete fix playback, retention selection and deletion confirmation. No interpolated point or route is claimed.
- Verification: web lint, TypeScript, Next.js build, docs verification and 3 existing backend unit tests passed. All 18 Playwright cases reported passing, but the test process did not exit after the final result and required interruption. Docker-backed PostgreSQL/PostGIS tests and migration execution were blocked because Docker Desktop was unavailable. No deployment or production/physical validation occurred.

## 2026-12-08 - RIE Phase 2 authorized phone reports

- Added normal-session `/api/locations`, reused the secure BFF for device listing, renewed sessions with only a refresh cookie, and added normal-session logout. OTP sign-in returns to `/location`; production login shows the existing OTP flow.
- Enforced current consent and active installation permission on history reads, serialized consent changes against reads/uploads, and applied epoch/installation/retention filters to location and telemetry. Used existing schemas without a migration.
- Connected registered-device selection, capture/receipt times, accuracy/source, freshness aging, reported telemetry and explicit no-report/revoked/offline/error states. Obsolete in-flight responses are ignored; denials clear coordinates. Connection state remains unknown.
- Added real auth/PostGIS tests with synthetic signed reports and local BFF/browser fixtures. Fixed the registration test's DB pool cleanup across event loops. Backend: 49 passed; web: 16 passed; lint and TypeScript passed. Physical-device and production SMS validation remain outstanding. No deployment or app publication occurred.

## 2026-12-08 - Recovery Intelligence Engine Phase 0 audit and Phase 1 map

- Audited the web, backend, PostGIS, Android and iOS location surfaces and recorded the pre-change baseline. Cloned OSIRIS to a temporary reference directory, confirmed its MIT license, and documented reusable map patterns and excluded OSINT/surveillance dependencies; no OSIRIS source was copied into TraceBack.
- Added requirement TB-048 and ADR-019; created the RIE plan, rules, UI, API, OSIRIS integration and third-party notice documents.
- Added MapLibre GL JS to the existing web app. The loopback QA owner viewer renders the server-returned report, accuracy area, time and freshness, with controls, attribution, errors and a tile-provider disclosure before the first external request. The generic prototype map is now neutral/unavailable in production and simulated only in development.
- Verification: web lint, TypeScript, optimized build and all 10 Playwright E2E tests passed; `npm audit --omit=dev` found 0 production dependency vulnerabilities; docs verification passed (197 Markdown files, 954 links). Full `npm audit` found six low/moderate advisories in the development ESLint dependency tree; its suggested forced ESLint major upgrade was not applied. The existing location-recovery unit baseline passed 3 tests. The Docker-backed full backend suite and physical-device tests were not run because Docker was unavailable and this change is web-only.
- The normal OTP-session location BFF is still missing. The map implementation is QA-only and is not production recovery readiness. No deployment or publishing occurred.

## 2026-12-08 - Consolidated local recovery portal

- Reworked the existing web entry page to bring owner login, registration, guest-assisted sign-in, and lost/found-phone guidance into one portal. The owner recovery page is `/location`; `/qa-location` redirects there.
- Guest mode requires the device owner to authenticate in the borrowed browser and uses a separate short-lived QA session. Anonymous finders cannot list devices or view locations. Registration remains unverified until the normal phone-verification flow completes.
- Added safe found-phone instructions and made the absence of public QR/contact relay explicit. No phone location is fabricated or exposed to a finder.
- Verification: 8 Playwright E2E tests passed; web lint and optimized build passed; documentation validation passed (191 Markdown files, 940 relative links). The website is available on loopback at `http://127.0.0.1:3001/`; local QA API port 8102 was not listening at handoff, so authenticated API-backed recovery was not verified in this run.

## 2026-12-06 - Loopback web viewer for Stage 1 recovery check

- Added a local-only owner web session at `/qa-location`, backed by the existing email/password authentication and owner-authorized device/location APIs. QA tokens use separate HttpOnly cookies; the API target is restricted to loopback port 8102.
- The viewer shows server-saved reports only, including phone observation time, server receipt time, accuracy and API freshness. No result is labeled live; absent reports show `Not synced`.
- Fixed the viewer’s same-origin POST check after a browser sign-in attempt was rejected. A same-origin request passes the origin gate and cross-site requests remain rejected.
- Web lint and optimized build passed. Physical QA owner login and location report viewing have not yet been verified.

## 2026-12-06 - Owner recovery summary and isolated QA enrollment fixture

- Recover now distinguishes server-confirmed location from a local unsynced fix, showing device name, observation time, accuracy and freshness. “Find my phone” captures/uploads only from the handset running the app and requires enrollment plus consent.
- Added a test-only verified-phone fixture guarded to `TRACEBACK_ENVIRONMENT=development` and database `traceback_test`; it adds no runtime API bypass. The fixture's account enrolls, while an ordinary unverified account is rejected.
- Android unit tests/debug APK build and the full isolated backend suite passed (48 backend tests, two deprecation warnings). Physical two-phone synchronization was not tested; commands and limitations are documented in `docs/testing/QA_RECOVERY_SETUP.md`.
- Lost Mode transport, Ring and Bluetooth finding remain unchanged.

## 2026-12-06 - Phone-link step-up enforcement and isolated backend tests

- Await both phone-link owner step-up checks so stale login or missing/stale MFA cannot proceed to challenge handling or phone credential changes.
- Hide input values in formatted settings-validation exceptions; added missing/invalid-key regression coverage using synthetic secrets.
- Added `scripts/test_backend.py` and a dedicated test Compose definition with generated credentials, fresh tmpfs PostgreSQL/PostGIS and Redis, no published ports, migration execution, strict coroutine-warning checks and scoped cleanup.
- Moved registration integration tests to the in-process ASGI application backed by the isolated services; standardized test imports and copied pytest configuration into the backend image.
- Full backend suite: 44 passed, two deprecation warnings. Web lint, production build and five Playwright smoke tests passed. Documentation validation passed (190 Markdown files, 936 relative links). These fixes have not been deployed to existing API services; no app was published.

## 2026-12-06 - Settings availability at a glance

- Added concise capability and dependency notes to every Settings destination (including backend requirements, preferences-only features, BLE research status, IMEI limits, and unavailable consumer resale checks). Refactored SettingsLink into compact two-line rows.
- Added a catalog consistency test requiring every Settings entry to map one-to-one to an Android navigation route and include an availability summary.
- `:app:testDebugUnitTest :app:assembleDebug :app:lintDebug` passed (26 tests, 0 failures; lint 0 errors, 38 warnings). Installed the debug APK over USB on CPH2691. Verified the first Settings rows show their added notes and the local location service state. Earlier physical checks opened Security, Notifications and Buy a used phone. No privileged action or ownership/IMEI mutation was submitted.

## 2026-12-06 - Settings destination safety audit

- Removed force-casts from Settings-triggered enrollment, PIN, MFA and recovery-code confirmation actions. They now obtain the active Compose activity safely and show an in-app error if device authentication cannot be launched.
- Corrected the Android guide's contradictory phone-linking instructions and documented the scope of the Settings navigation smoke check.
- Re-ran `:app:testDebugUnitTest :app:assembleDebug :app:lintDebug`: build passed, 26 JVM tests passed, lint reported 0 errors and 38 warnings. Installed the debug APK over USB on CPH2691. On-device checks opened Settings, Security settings and the used-phone destination; Notifications clearly reports that remote push is unavailable. No account, ownership or IMEI mutation was submitted. This does not verify every screen action or imply unavailable integrations are working.

## 2026-12-06 - Settings location pause behavior

- Fixed Settings → Automatic location updates so turning it off stops an active local **or** cloud session and clears both automatic-resume preferences. The service Stop action now preserves already authorized queued reports for normal retry/sync; consent withdrawal and sign-out retain their separate queue-purge behavior.
- Clarified that Home updates are local by default and cloud reporting requires a separate opt-in in Recover. Added a unit test for the stop decision.
- Fixed Android lint errors found during this audit: use platform-safe Base64 encoding for API 24+, obtain the active Compose Activity from `LocalActivity`, add missing Hindi/Marathi labels, and escape the machine-local SDK path.
- Android `:app:testDebugUnitTest :app:assembleDebug :app:lintDebug` passed (26 JVM tests, 0 failures; 0 lint errors, 38 warnings remain). Installed the debug APK on CPH2691 without clearing app data. Physically toggled the master switch off while cloud reporting was active: the debug service stopped and both auto-resume preferences cleared. Toggling it on returned Home and started the local-only foreground session. Cloud reporting was not restarted because the recovery screen reported product consent as not granted; no new consent was recorded.
- Rebuilt and reinstalled the APK with `-PtracebackDevelopmentApiBaseUrl=http://localhost:8101/`; ADB reverse TCP 8101 remains active so this physical-phone debug build targets the laptop's local development API. It is not pointed at Oracle or production.
- Device Passport now loads the selected owner's record on entry and retains a manual refresh action. CPH2691 confirmed the API record appeared without pressing Refresh. Settings route inventory is unit-tested; physical checks covered My Devices, Register this phone, IMEI registration, Ownership transfer, Buy a used phone and Device Passport, without submitting mutations. Used-phone verification correctly remains unavailable because no API endpoint is connected.

## 2026-12-06 - Cloud session opt-in and Settings restoration

- Persisted the cloud-session opt-in as a boolean and added a sticky service restart path that revalidates the owner session, installation, ownership epoch, consent, location permission, and notification permission. Cloud mode takes priority over automatic local-only updates. Stop and sign-out clear automatic location session flags.
- Device reload now hydrates the selected installation and location consent from secure local state so the UI does not incorrectly reset to "not granted" after app recreation.
- Android `testDebugUnitTest` passed (23 JVM tests), the debug APK built and installed over USB. A server-accepted report was shown in Location History on the local development backend. An induced `adb shell am crash` stopped reporting; the app resumed only after being reopened and reporting manually restarted. System low-memory reclaim, force-stop, and reboot behavior remain unverified.

## 2026-12-05 - Android location map and account-switch privacy fix

- The Locate map now centers on the latest real fix from the running on-device location session, with timestamp and accuracy. It continues to identify local-only observations clearly; it does not imply server upload.
- Signing out now clears the prior account phone number from app form state.
- Android unit tests passed (21) and the debug APK built and installed over USB on CPH2691 without clearing app data. After recording the user's previously authorized per-device consent and granting Android "Allow all the time" permission, Location History showed server-received reports; the local development database count grew from 4 to 6 during a roughly 40-second app-background check. The queue stayed empty and the foreground service remained active. This does not guarantee uninterrupted collection.

## 2026-12-05 - Account-bound phone verification

- Added authenticated phone-link challenge and verification endpoints for email/password accounts, with recent-auth/MFA step-up, Redis account binding, rate limits, single-use verification, account conflict rejection, and audit logging. Registration remains OTP-free; device enrollment continues to require verified phone ownership.
- Added Android Settings and device-registration entry points to verify the phone on the current account, with English/Hindi/Marathi labels and development-code disclosure only when returned by an explicitly development backend.
- Shared staging returns 503 for authenticated code requests because no real SMS delivery provider is configured. Backend suite passed 38 tests; Android unit tests (21) and staging lint/build passed. Deployed to staging with a rollback copy and installed the APK on CPH2691; confirmed Settings shows the unverified state and opens the new phone-verification screen. A code request was rejected with 503 before a challenge was created; no code was issued.

## 2026-12-05 - Staging hardware payload and registration verification

- Allowed the Android client's supported `charging` hardware field and nullable battery telemetry in the backend schema; added validation regression tests and updated the canonical hardware/API documentation.
- Full database-backed backend suite passed: 37 tests, with three existing deprecation warnings. Deployed the fix to the documented staging VM, verified the service active, readiness 200, unauthenticated security-status 401, and matching schema SHA-256.
- Retried registration on CPH2691. The unsupported-hardware error is resolved; enrollment now reaches the server's intended 403 `Verified mobile number required` guard. Staging has no safe development-code disclosure or configured SMS delivery, so the account's unverified contact phone cannot enroll. No verification was bypassed, no location was uploaded, and production was not touched.

## 2026-12-05 - Deploy account security status to staging

- Updated the documented staging VM with current backend application code. Verified the systemd API service and local/external health checks; the protected security-status route now returns 401 to unauthenticated requests instead of 404. The database remained at migration head 0007, and a rollback copy of the prior app source was retained. No production deployment or Android rebuild was performed; an authenticated live-host UI check remains outstanding.

## 2026-12-05 - Full backend integration test run

- Ran all 35 backend tests, including database-backed ownership transfer, device identity, retailer verification, emergency rescue, and development registration, against fresh isolated PostgreSQL/PostGIS and Redis services. Corrected MFA, async-connection, rate-limit-aware test setup and dispute-list assertions. Three deprecation warnings remain. Oracle deployment was not performed.

## 2026-12-05 - Connected-phone Settings audit

- Verified the installed v0.6.0 app and active Android location foreground service on CPH2691. Settings accurately reports local-only updates; Android background location is denied, so background cloud reporting is unavailable until permission, device enrollment and server consent are in place. Oracle probes: `/health/live` 200, protected `/api/v1/devices` 401, and `/api/v1/auth/security-status` 404. No location coordinates were retained. No APK or backend deployment was made.

## 2026-12-05 - Account security status follows account, not device

- Added a rate-limited, audited account security-status API for MFA and recovery-code readiness. Android falls back to device health on older servers and displays an unavailable state instead of falsely implying MFA is disabled.
- 21 Android JVM tests, staging build/lint, 29 backend service-independent tests and docs validation passed. Installed/launched on CPH2691; Security showed the explicit unavailable state, Travel Guard and Separation Guard showed their inactive limitations, and Notifications showed remote push unavailable. Oracle staging returned 404 for the new endpoint; the backend update is not deployed.

## 2026-12-05 - Android MFA and ownership-transfer controls

- Added MFA enrollment/confirmation, one-time recovery-code issuance, buyer invitation/acceptance and seller possession-signature screens, transfer cancellation, receipt display, and verified restoration enrollment.
- Fixed the Privacy permission-settings action so it opens Android's app-details settings. Staging v0.6.0 build and lint passed; 21 Android JVM tests and 25 backend service-independent tests passed. The APK was installed and launched on CPH2691; all 21 Settings links were found, Battery Guardian's enable/pause state changed during a reversible check, and the Privacy action opened Android system Settings and returned correctly. Low-battery notification delivery, live API/database transfer and physical MFA remain unverified.

## 2026-12-05 - Android MFA and recovery-code setup

- Added Security-screen authenticator enrollment/confirmation and one-time recovery-code issuance using the backend. Sensitive UI requires app PIN and Android device authentication; temporary secrets clear on leaving Security.
- The recovery-code API now requires recent account authentication or fresh MFA and applies a rate limit. 19 Android JVM tests and 22 backend service-independent tests passed; staging APK assembled and installed. Hosted API/database flow and physical TOTP setup remain unverified.

## 2026-12-05 - Protection Health reads Android state

- Protection Health now reads location grants, Android Location switch, background grant, notification state, battery optimization and actual location service mode directly from the handset; server account readiness remains a separate value.
- Android test/build passed (19 JVM tests, zero failures); staging APK installed on CPH2691. Permission-specific screen output was not physically reviewed after install.

## 2026-12-05 - Functional Android Settings controls

- Enabling automatic local location now opens Home to start/resume the permission-aware service; Settings reports live session state and never infers activity from preference alone.
- Battery Guardian now schedules optional best-effort local low-battery notifications through WorkManager, suppresses repeats for one low-battery episode, and separates this phone's local threshold from the selected cloud device threshold.
- Added battery policy tests. 19 JVM tests passed; staging APK assembled and installed on CPH2691. Physical low-battery notification behavior and cloud reporting remain unverified.

## 2026-12-05 - Settings location control reports real service state

- Enabling Automatic location updates now returns to Home to resume local location capture and handle any required permission flow. Settings displays actual service status separately from the saved setting and distinguishes local capture from cloud reporting.
- Added unit tests for active, starting, paused, error and not-running states. 17 Android JVM tests passed; staging build passed and the v0.6.0 APK installed on CPH2691. The switch itself was not toggled on-device; cloud reporting was not tested.

## 2026-12-05 - Android feature audit and usage guide

- Added an Android user guide with navigation instructions, common tasks and a feature-by-feature availability matrix; clarified that local automatic Home updates are separate from backend location reporting.
- Fixed saved Location History loading; prevented repeated registration for a known installation from creating duplicates; exposed phone verification state and blocked a known-invalid unverified enrollment; sign-out now attempts server revocation and purges queued locations.
- Corrected Device details copy and removed the action that could route back into device registration. Updated Android and location-service docs.
- Verification: 14 Android JVM tests passed, `assembleStaging` passed, and the staging APK installed on CPH2691. 22 backend service-independent tests passed. API/database integration was blocked by unavailable local services; no real account or location data was submitted.

## 2026-12-05 - Android Devices screen

- Replaced the basic list with authenticated-device loading, refresh, error and empty states, registration actions, compact device cards, selected-device feedback and device-detail navigation.
- Removed phone-verification prerequisite copy and hid raw device UUIDs/ownership epochs from the list. The UI does not invent online, location, battery or connectivity status.
- Added device-list refresh when entering the tab and updated the requirements and design/navigation docs. Staging build passed and installed on CPH2691 / Android 17. ADB UI navigation did not reliably open the Devices route; physical list rendering and backend response remain unverified. No tests run for this screen change.

## 2026-12-05 - Permission-aware automatic location

- Reworked Home toward the Find Hub interaction pattern: persistent map, recenter action, current handset summary, and real registered-device list. Removed location start/stop and auto-capture controls from Home; pause remains in Settings and the Android foreground-service notification.
- Kept permission-aware automatic local capture. When location permission is already allowed, opening Home starts without another location-permission prompt. Local observations stay in process memory and are never uploaded; server recovery remains separate.
- Removed repeated recent-fix rows from the Home sheet so devices appear sooner. Updated the authoritative requirements and Android location/background docs. Staging build and 14 JVM tests passed; the APK was reinstalled over USB on CPH2691 / Android 17. UI hierarchy confirmed the current-phone row, location timestamp/accuracy and automatic updating state without Home capture controls. Android reported the service foreground with existing permissions. ADB pixel screenshots returned black, so visual pixel inspection could not be completed. Permission-denial and cloud-upload paths remain untested.

## 2026-12-05 - Home background-update visibility

- Home now has a compact active-session status and always-visible Stop control, latest sample time/accuracy, and the last three accepted updates.
- Kept up to 100 local session samples in process memory only, cleared on process death or when switching reporting mode; local samples are not persisted or uploaded. Corrected the location help copy to explain background-capable foreground-service behavior and Android scheduling limits.
- On CPH2691 / Android 17, the staging app remained in foreground-service state while backgrounded for about 35 seconds; on reopening Home, three timestamped fixes were visible. Cloud/backend upload was not part of this local-mode check.
- `testDebugUnitTest assembleStaging` passed (14 tests, zero failures), the updated staging APK installed, and documentation validation passed.

## 2026-12-05 - Physical location-session check

- Installed and launched the staging APK on USB-connected CPH2691 / Android 17 (API 37). The Home map rendered the phone's location and accuracy area; starting the session showed it active at an approximately 30-second requested interval.
- Sent the app to the background and confirmed after 15 seconds that Android still listed the location service as foreground with an ongoing notification and Stop action. This is a short physical-device check only; cloud upload, extended reliability, battery impact, and reboot behavior remain unverified.

## 2026-12-05 - Explicit Android location sessions

- Added a visible, user-started local location session from Home with actual running state, accuracy and last observation time, plus Home and notification Stop controls. Local fixes stay in memory and are never queued or uploaded.
- Kept cloud reporting separate behind installation identity, ownership, location consent, notification and Android background-permission checks. Authorization rejection stops cloud collection and clears pending points. Added adaptive requested intervals for battery/power-save conditions; delivery remains OS-controlled.
- Debug JVM suite passed (12 tests); staging assemble passed. Device install could not run because ADB reported no connected phone, so physical background behavior is pending.

## 2026-12-05 - Oracle staging API and Android connection

- Installed FastAPI as a restricted non-root systemd service, PostgreSQL PostGIS extension with a separate `traceback` database, Redis on loopback, and Nginx HTTPS proxy routes. Existing `jarvis` DB was not modified; PostgreSQL, Redis and API ports are loopback-only.
- Public health checks returned 200 and readiness returned `ready`. Synthetic staging registration/login and owner-scoped device list checks passed; duplicate and wrong-password attempts were rejected, and the synthetic account was deleted.
- Built the staging APK against the HTTPS IP and installed/launched it on CPH2691. Interactive phone login/location reporting was not verified. The short-lived certificate renewal dry run is incomplete. Staging only; no production deployment.

## 2026-12-04 - Authorized location reporting from Home

- Home now uploads a signed one-shot report when a selected registered device and active location consent are present; otherwise it stays a local preview. Captured evidence appears on the Home map and report errors are visible.
- Added the Android background-location permission declaration and Settings path for users to choose **Allow all the time**. Recovery remains a visible foreground service with a notification and starts only with active product consent.
- Android debug build and six JVM tests passed; APK installed/launched on CPH2691 / Android 16. No backend report was accepted during this install check because verified device enrollment and consent were not established.

## 2026-12-04 - TraceBack Android v0.6.0 foundation

- Set Android version to 0.6.0 and added explicit staging/production HTTPS API origin gates. Production is non-debuggable and enables R8/resource shrinking; release fails without an approved production origin.
- Added initial shrinker rules and documented environment-specific build instructions.
- Replaced raw Android network I/O error text with an actionable API-connection message.
- Restarted the local Compose services without removing data volumes. API readiness passed after Docker Desktop became available.
- Android debug build and all six JVM tests passed. Cloud hosting, SMS provider, FCM, remote command execution/acknowledgement, BLE, geofencing and two-device tests remain incomplete; see the [v0.6.0 report](docs/management/V060_IMPLEMENTATION_REPORT.md).

## 2026-12-04 - TraceBack AI 2.0 foundation

- Audited existing Android, backend and web source maturity and added a dependency-ordered upgrade plan.
- Added Android Home, Devices, Protect, Recover and Settings navigation. Protect and Recover link to existing functionality and describe evidence limits rather than presenting fabricated status.
- Expanded screen catalog coverage and canonical requirements for the new navigation and truthful health states.

## 2026-12-03 - Cleaner Android finder experience

- Replaced the scrolling home content with an expanding map and compact phone card, clear location/refresh action, readable observation time and accuracy, and an About location dialog.
- Simplified navigation to Home, Devices and Settings; grouped recovery/account tools into reusable Settings rows and removed the duplicate Settings title.
- Added semantic light/dark container colors, corrected status-bar icon contrast and kept map attribution visible.
- Built and installed the debug APK on the USB-connected phone. Six JVM tests passed; physical checking confirmed real local location rendering and Settings navigation. Remote/cloud tracking and accessibility acceptance remain separate checks.

## 2026-12-03 - Android location map and dashboard

- Fixed Android location reporting to include the backend-required installation ID, ownership epoch, device telemetry and P-256 installation signature; added owner-authorized location-history retrieval and deferred queue retry handling.
- Added a MapLibre map using OpenFreeMap's Liberty style, server-freshness/last-known labels, local-unsynced state and geodesic accuracy areas.
- Replaced the home-page list of every feature with a location-focused dashboard; moved feature links into a new Settings hub and made the map a primary navigation destination.
- Added unit tests for canonical signature formatting. Android unit tests and debug APK build passed; APK installed and launched on CPH2691 / Android 16. A visual check confirmed home/map screens and basemap tiles render. Real location permission, enrollment, API report acceptance and location marker rendering were not tested because no verified enrolled phone was available.

## 2026-12-03 - Android app icon and USB run

- Added a navy adaptive launcher icon with a white shield and teal location mark, plus a vector fallback for older Android versions.
- Built the debug APK with the local API URL, passed four JVM tests, and passed one USB connected Android test covering real registration and password login against FastAPI/PostgreSQL.
- Installed and launched the APK on CPH2691 / Android 16. Confirmed the package metadata references the adaptive launcher icon. Preserved/restored the phone's existing session and removed the synthetic test account.
- Docker services were restarted locally; API readiness and migration 0007 were confirmed. Registration/login uses development mode and phone verification remains pending.

## Registration correction ? 2026-12-02

Supersedes the earlier form-only test flow: Register now creates a persistent email/password account through FastAPI; Log in authenticates that same account. OTP is temporarily deferred at the user's request. Name and supplied contact phone are stored; the phone is explicitly unverified and is not a phone credential. Device enrollment and phone recovery retain their verification checks. Password confirmation stays on the client; only an Argon2id hash is stored by the backend.

Docker Desktop, PostgreSQL/PostGIS, Redis and FastAPI now run locally. Migration 0007 was applied and readiness returned ready. The real API/database test passed: registration, duplicate rejection, wrong-password rejection, same-account login, persisted profile/hash and denial of verified-phone operations. This supersedes earlier statements that these local services were unavailable. This is a local development setup, not a production deployment.

The USB test APK uses `http://127.0.0.1:8001/` with `adb reverse tcp:8001 tcp:8001`. Keep this computer, Docker and USB debugging available; after reconnecting USB, restore the reverse mapping. Production builds still require an explicit HTTPS origin. Android debug build and four JVM tests passed; the updated APK installed. The first real phone test failed before onboarding while the phone was locked. After the user unlocked it, direct AndroidJUnitRunner execution passed (1 test, 0 failures, 8.77 seconds): fill five fields, register against the real API, reach dashboard, clear the test session, and log in again with the same credentials. The synthetic account was deleted after testing. The app is left signed out on Registration. Earlier form-only UI results are historical. The earlier Gradle XML records the locked-phone failure; the later direct instrumentation command reported OK (1 test).

## 2026-12-02 - Phase 13 security, integration, testing and release readiness (in progress)

- Added distributed account-recovery throttling and regression coverage; changed missing runtime environment to fail closed as production; aligned logout cookie deletion attributes and request-correlated device enrollment auditing.
- Updated Next.js and PostCSS to patched versions after `npm audit` findings; full npm audit reported zero vulnerabilities, and post-update lint/build/five E2E tests passed.
- Added an Android release API URL guard requiring an explicitly configured HTTPS origin.
- Added Docker build-context exclusions, non-root API container configuration, and optional TLS Nginx edge profile that overwrites forwarded client-IP headers.
- Added final test, security audit, production readiness, final project and remaining limitations reports. Refreshed Indian privacy/telecom and app-store source links; no legal signoff is claimed.
- Added Android registration fields for name, mobile, email, password and password confirmation. For the requested initial form review, its CTA now performs local validation only; it does not send an OTP or create an account. The separate phone sign-in flow still requires OTP. Authenticated profile-completion API source, Argon2id password hashing and nullable display-name migration remain unverified and are not called by this form-only path.
- Android debug APK assembly and four JVM tests passed after the form changes. On CPH2691/Android 16, two connected UIAutomator tests passed (2/2): onboarding to phone sign-in and registration fields/local required-name feedback. The refreshed APK installed and launched successfully. Initial connected runs exposed a test navigation assumption and validation feedback positioned below the visible form; the test now handles saved navigation state and the error card appears before the CTA. The server was not used by the form check.
- Service-independent backend suite passed 21 tests; the full run had four Redis connection failures. Android debug APK installed and launched on a connected CPH2691/Android 16 phone; two registration/sign-in UIAutomator tests passed (2/2). Backend OTP/API use was not exercised because the API service was unavailable and the debug host default targets the Android emulator. Docs verification and `git diff --check` passed. No deployment or publication; database migration, Docker/Nginx runtime, Xcode, performance, restore/deletion and rollback checks remain unavailable or not run.

## 2026-12-02 - Phase 12 smart security and emergency rescue (in progress)

- Added replay-resistant TOTP step-up verification with Redis limits and row-locked counters.
- Added accepted/revocable trusted-contact grants, encrypted one-hour rescue snapshots, epoch-bound reads, optional consent-checked last-known location, owner revocation, and in-app notification queue rows.
- Added optional recovery-case creation and Lost Mode request to the user-initiated rescue flow; API results state no emergency dispatch and no device acknowledgement.
- Added protection-health and owner/device guard-preference APIs plus Alembic revision 0005.
- Added an empty-by-default managed-device adapter boundary that rejects consumer, unverified, tenantless, stale-epoch and unsupported-mode contexts; no vendor integration is active.
- Added Android Compose rescue/contact/health/guard/security views, Keystore-protected PBKDF2 app PIN and Android biometric/device-credential confirmation.
- Added iOS SwiftUI rescue/contact/health/guard/security source, Keychain-backed PBKDF2 PIN and LocalAuthentication confirmation. Xcode compilation was unavailable on this Windows host.
- Documented BLE, safe-zone, battery scheduling, push, and shutdown/reset limits. Database-backed API tests and migration application remain pending because required Compose database configuration is unavailable.
- Verification: Python compilation, 17 focused backend tests, documentation validation, Android debug build, and 4 JVM unit tests passed. Database integration and iOS/device tests did not run.

## 2026-12-01 - Phase 06 native iOS source delivery (in progress)

- Added SwiftUI app/navigation, design-system components, platform permission/capability adapters and XcodeGen app/unit/UI-test specification.
- Integrated available OTP/recovery-code/session/device/passport/consent APIs with Keychain protection and explicit installation proof lifecycle.
- Added Core Location foreground observation, Core Bluetooth capability inspection and optional APNs registration hooks; missing server recovery/provider capabilities remain unavailable.
- Wrote Swift unit/UI tests and exact macOS build/signing/test steps. YAML/plist parsing succeeded; Xcode builds and iOS tests were not run on Windows.
- Updated Phase 06 to the user-authorized iOS scope and retained prior portal/server tasks as deferred/unassigned. Phase 07 and later were not started.

## 2026-11-30 ? Phase 05 Android implementation (in progress)

- Added a Kotlin/Jetpack Compose Android Gradle app with navigation entries for all 30 mobile screens, Material styling, system dark mode, and English/Hindi/Marathi screen-title resources.
- Integrated OTP/device/passport/consent/manual IMEI calls to existing backend endpoints, Android Keystore installation signing, encrypted local storage and SQLite queue, Fused Location Provider foreground capture, battery/network reporting, and WorkManager retry scheduling.
- Added IMEI validation and screen-catalog unit tests plus an instrumented onboarding UI test.
- Documented backend-missing capabilities as unavailable; did not represent sample data as live tracking.
- Deferred the original Phase 05 user website requirement TB-014 to Phase 06 to preserve the user's Android-only phase boundary.
- Build was initially blocked by AndroidX API 37 requirements and source-root configuration; compatible dependencies and source placement were corrected. Final build and Android-test APK assembly passed; 4 JVM unit tests passed, instrumented UI test compiled but could not run without a connected device.

## Earlier project history

See [Phase 00?04 plans](docs/management/MASTER_PLAN.md) and prior repository history for earlier work.


## 2026-12-01 - Phase 07 web application (in progress)

- Added OTP BFF routes with server-only API host, input checks, HttpOnly access/refresh cookies and protected owner routes.
- Added owner-scoped device list proxy with refresh handling and no-store responses.
- Added Playwright tests for public landing, protected route and malformed OTP input. All four reported pass, but runner shutdown hung; overall command exit remained nonzero.
- Next build and ESLint passed. Admin, retailer, recovery APIs and live map provider remain unavailable; existing previews are not real data.


## 2026-12-01 - Phase 08 online recovery (in progress)

- Migrated location storage to PostGIS geography and added installation/ownership epoch provenance.
- Added signed, consent and owner-verified location ingestion/history with freshness, accuracy, battery/network telemetry, rate limiting and audit records.
- Added durable owner Lost Mode state with explicit unacknowledged status.
- Added three location report/signature validation tests (3 passed) and updated recovery/API documentation. Database migration/API integration and device fault-matrix evidence remain pending. Former BLE feasibility scope is deferred.


## 2026-12-01 - Phase 09 offline BLE recovery (in progress)

- Updated Phase 09 scope to an opt-in offline recovery prototype and deferred prior BLE research framing.
- Rewrote offline recovery/BLE design docs with privacy, cryptographic review, anti-stalking, OS scheduling and measurement gates.
- Recorded current platform adapters as status-only; no scans/advertisements or physical-device measurements are claimed.


## 2026-12-01 - Phase 10 reset recovery (in progress)

- Added owner-scoped recovery case create/list APIs with encrypted narrative and audit events.
- Added owner-only ownership epoch history and bounded evidence export with masked IMEI/current-epoch location evidence.
- Documented consumer reset limits and Android/Apple/vendor enterprise integrations as blocked pending authorized credentials and devices.
- Automated API/reset and physical/provider reprovision tests remain pending.


## 2026-12-01 - Phase 11 IMEI and ownership lifecycle (in progress)

- Added multi-IMEI encrypted registration, checksum validation, purpose-keyed matching, owner-only listing and masked exports.
- Added TOTP enrollment/replay protection, buyer-verified transfer invitations, device-key possession proof, atomic ownership epoch transition, key revocation, cancel path and redacted receipts.
- Added encrypted ownership evidence and human review attestation, pending retailer review, single-use owner-authorized checks, minimal status responses and dispute escalation/review.
- Added Phase 11 migration and unit/integration test source. Runtime API and migration verification remains pending because local PostgreSQL/PostGIS and Redis services could not be reached.
- Documented absent document binary storage/issuer verification and external retailer, CEIR and telecom integrations; no legal-title or clean-device assertion is made.
- Replaced the simulated retailer page with authenticated API-backed application/status-check UI and same-origin BFF routes; added retailer E2E auth/input checks.
- Verification: 12 focused backend tests, web lint/build, and 5 Playwright E2E tests passed. API integration stopped before route assertions on unavailable Redis; Docker daemon was unavailable, so the migration was not applied.

## 2026-12-03 - Current phone GPS preview

- Added Show my location on Home and Map with separate in-memory state, no OTP dependency or cloud submission.
- Added GPS-disabled and denied-permission guidance, acquisition timeout and cancellation.
- Fixed GeoJSON polygon nesting so actual observations can render with accuracy circles.

Current-preview verification: six Android JVM tests and debug build passed. Updated APK installed on CPH2691 / Android 16; real local GPS preview, refresh, blue marker and accuracy circle were observed on the phone. Cloud recovery was not exercised.

2026-12-03 repeat USB test: app restart cleared the previous preview; two Show my location requests produced fresh timestamps. Blue marker and accuracy circle visually confirmed. No app runtime errors observed; cloud/background recovery not tested. See [Android test evidence](docs/testing/ANDROID_TESTS.md).

## 2026-12-04 - Clear login connection failures

- Android now displays a friendly server-connection message when login or another API request fails due to network I/O instead of exposing the raw OkHttp stream error.
- Verified local API unreachable and Docker engine unavailable; rebuilt and installed the updated debug APK on CPH2691 / Android 16. A successful login could not be verified because the API service is stopped.
## 2026-12-09 — Recovery Intelligence Phase 4 (in progress)

- Added signed stable UUIDs to cloud location reports and durable per-installation duplicate prevention for encrypted offline retries.
- Added a FastAPI one-use location WebSocket ticket, exact Origin allowlist, owner/session/epoch/consent/installation rechecks, and post-commit Redis event hints with no coordinates.
- Added optional web WSS refresh with exponential reconnection, visible-page 90-second anti-entropy polling, and polling fallback; added Nginx WSS upgrade route.
- Added tests for event-ID signature binding, BFF ticket forwarding, owner/consent/socket contract, and retry deduplication. Backend live WebSocket/PostGIS/Redis tests and migration 0009 remain unrun because Docker Desktop's Linux engine is unavailable. Playwright cases all reported pass, but Windows teardown remains non-clean.
- No production deployment, remote start, OS restriction bypass or fixed update interval was introduced.

## 2026-12-09 - Public staging web preview

- Published the current Next.js web source to the existing Oracle staging IP behind HTTPS. Standalone build succeeded; `traceback-web` runs as a non-root systemd service, and Nginx preserves FastAPI health and `/api/v1/` routing.
- External HTTP checks: web 200 with TLS verification, health 200, protected API route 401 unauthenticated.
- Staging only: migrations 0008/0009 have not been deployed; SMS OTP delivery is not configured. Do not use real user/device/location/recovery data; production remains no-go.

## 2026-12-09 - TraceBack domain activated

- Pointed `tracebackai.praxoraa.dpdns.org` at the staging site with a valid HTTPS certificate. HTTP and IP access redirect to the domain; external page and API health checks passed.
- Production readiness remains no-go; the existing staging API/migration and SMS OTP limitations still apply.

## 2026-12-13 - Public staging portal and signed APK

- Published the tested standalone Next.js portal to the existing staging VM release `/srv/traceback-web/releases/20261213-1`; retained the previous release at `/srv/traceback-web/releases/20261209-1` and backed up the web environment file to `/etc/traceback-web.env.pre-web-20261213.bak`.
- Configured the canonical HTTPS web origin so protected redirects stay on `tracebackai.praxoraa.dpdns.org`. The one owner/admin portal supports email/password registration and login; admin navigation is server-derived. Production QA page/API are denied with 404.
- Published signed Android 0.6.1 from the website download page. External download matched SHA-256 `e264f1881daa4e151b72e71fe026b723e1670679473e118254468c775ead63bc`; signature schemes v2/v3 verified.
- Checks: standalone production build, lint, TypeScript, web E2E 26/26; public home/login/download 200, anonymous dashboard/admin same-origin redirects, QA routes 404, protected API 401, health 200. Account submission and live location sync were not tested.
- Staging only. No database migration, production database change, or real user/device/location data operation occurred. API migration remains 0007 and production SMS OTP delivery is not configured; see [deployment record](docs/devops/DEPLOYMENT.md) and [final audit](docs/recovery-intelligence/FINAL_AUDIT.md).

## 2026-12-13 - Connected phone and staging-site QA

- Audited the USB-connected CPH2691/Android 17 across Home, Devices, Protect, Recover, and Settings. The local location preview and accuracy indicator rendered; the UI states the local fix is not uploaded. No device is enrolled in the observed session, so real owner recovery and phone-to-web sync could not be validated. No account, permission, consent, location, DB, or app-data changes were made.
- Compared the installed phone APK with a fresh public APK download: both are TraceBack 0.6.1, 45,978,851 bytes, SHA-256 `e264f1881daa4e151b72e71fe026b723e1670679473e118254468c775ead63bc`.
- Fixed contradictory `X-Frame-Options` and `Referrer-Policy` headers in the staging Nginx vhost; aligned HSTS as well, backed up the original config, `nginx -t` passed, Nginx reloaded and external requests now show consistent strict values.
- Verification: Android unit tests rerun passed; web lint and TypeScript passed; Playwright 26/26 passed; public site/download, same-origin protected-route redirects, readiness, unauthenticated API response, and headers were checked. No app/web source release or DB/API deployment was needed. Staging only; production remains NO-GO. Full evidence and blockers: [phone and site QA audit](docs/testing/PHONE_AND_SITE_QA_AUDIT.md).

## 2026-12-13 - Isolated QA recovery flow and staging access review

- Started loopback QA API/PostGIS/Redis; readiness 200, protected API unauthenticated 401, disposable DB migration head `0013_append_only_audit`; backend suite 76 passed.
- QA flavor on connected CPH2691 completed disposable account development phone linking and device enrollment. History required consent. Used synthetic GPS only; no handset location was read or uploaded. QA flavor stopped/uninstalled; public app remained unchanged.
- Web E2E 27/27; Android forced unit tests, QA lint and assembly succeeded; optimized Next build generated 39/39 pages. Broad web lint exit is unverified.
- Current staging still has `/demo` 404 and anonymous `/location` 200. SSH to current host was denied, preventing DB revision/privilege/backup verification. No staging or production deployment occurred. Physical ring acknowledgement and offline replay remain unverified.
- Local viewer runs at `http://localhost:3100` (demo 200, protected routes redirect to login, unauthenticated device API 401). Local standalone archive verified: 2,319 entries, no `.env*` files, SHA-256 `b27fa20b9a5e413710364c129884b3ef3f8c63fbefaeafdd8508d7f59e9ec6b9`. It is not deployed and does not replace staging backup/rollback evidence.

## 2026-12-13 - Defense in depth for owner location route

- Added a server-render guard on `/location` that redirects to `/login` before rendering without the access cookie; retained the existing middleware and API authorization checks. TB-054 now records this acceptance requirement.
- Verification: focused Playwright unauthenticated route test **1/1 passed**; ESLint for `app/location/page.tsx` passed; docs validator passed (205 Markdown files, 1,075 links).
- Live staging still returns 200 at `/location`; source fix is not deployed. No live changes were made. Staging rollout is blocked on current-host access and backup/rollback verification.
- Fresh production standalone build and local smoke checks passed: `/location` and `/dashboard` redirect to canonical login; unauthenticated devices API returns 401. Candidate archive SHA-256 `21a6393879562f8958b39068931a5ebed153e1b93bed5cd97a6cfa2ae5620cbc` (2,272 files, no environment files). Both available SSH keys were rejected by the current VM; live deployment and backup remain blocked.

## 2026-12-19 - Local web login and UI repair

- Isolated Next.js development assets in `.next-dev`, fixing local login CSS/JavaScript chunk 404s on port 3001; disabled the dev indicator and applied the intended login typography.
- Added a clear local QA account-store notice and clearer password-auth error handling; added a regression check for invalid-password feedback and retained email.
- Verified local page and 9 asset requests return 200; web E2E 29/29, ESLint, TypeScript, and a clean standard production build passed (39/39 static pages).
- Public live login page availability was checked only. No live authentication attempt, deployment, or production data change. Local QA accounts are separate from live accounts.

## 2026-12-19 - Owner location history

- Replaced the simulated `/history` page with the session-protected owner history view and added a responsive full-width history module on `/location`.
- Added quick/custom date ranges, cursor-aware counts, a chronological timeline, map-synchronized selection and playback, 1x/2x/5x speed, GPS accuracy and capture/receipt times, disclosed selected-fix address lookup, confirmation-protected deletion, and loading/empty/offline/error states. Existing APIs, ownership/consent controls, and retention behavior are retained.
- Verification: TypeScript and ESLint passed; Playwright E2E 30/30 passed; focused playback/map-sync test 1/1 passed. Browser data used mocked fixtures only.
- Physical background/offline replay remains unverified: connected QA app is in `START_LOCAL`, background location is denied, and the USB reverse tunnel is absent. No handset location was read or uploaded. No staging/production deployment or database change occurred.
