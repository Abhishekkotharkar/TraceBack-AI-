# Phase 13 final test report

## Authentication and isolated database follow-up - 2026-12-06

Executed `python scripts/test_backend.py` from the repository root. Docker built the backend image, applied Alembic migrations to head in a fresh PostgreSQL/PostGIS database, and ran the entire backend suite with Redis: **44 passed, 0 failed, two deprecation warnings, 6.66 seconds of pytest execution**. The runner returned exit 0 and removed its unique test containers, network and generated image. Database/Redis use tmpfs, no host ports or existing data mounts; generated credentials are supplied only to child processes. Repository `.env` files are not loaded. An older disposable `traceback-phase13-audit` project created for this audit was also removed; the phone development services were preserved.

The suite includes registration/login, account security, device identity, ownership/IMEI/retailer lifecycle and rescue tests. New assertions verify HTTP 403 for stale sessions at both phone-link routes, successful verification after reauthentication using the unconsumed challenge, missing/stale MFA rejection before handler side effects, wrong-account rejection, replay rejection and verified-phone conflict rejection. Two additional cases verify that formatted settings errors omit secret input values for missing and invalid keys. Runtime and unraisable-exception warnings are fatal, catching missing coroutine awaits. Remaining warnings concern Pydantic class-based model configuration and Starlette/AnyIO's deprecated TestClient portal alias.

The initial direct host `python -m pytest backend/tests` attempt failed collection (seven errors) because the local environment lacked a required encryption key; Docker service DNS also requires an appropriate container network. That failure exposed settings values in formatted validation diagnostics and led to the redaction fix. The application configuration was not weakened and the user's `.env` was not changed. Earlier isolated setup attempts encountered a network overlap and reused encrypted test data with a different key; the fresh disposable runner avoids both setup problems. These failures are not counted as passing tests.

On unchanged web source, `npm run lint` passed and `npm run test:e2e` passed five tests (44.1 seconds): public/login navigation, anonymous protected-route redirects, retailer API auth/input denial, and malformed OTP input. This is a browser smoke suite, not authenticated end-to-end recovery or two-device testing. No new physical-phone, iOS, BLE, battery-duration, reboot or production-provider tests were performed in this follow-up. The patches are local and have not been deployed to the phone API or Oracle staging. Historical results below describe their own earlier snapshots.

Web `npm run build` completed with exit 0, including type checking and generation of 35 pages. The first build's tool output was truncated and its exit could not be established; after confirming no build process remained, a second invocation with captured output produced this verified result. `python scripts/verify_docs.py` passed (190 Markdown files, 936 relative links), and `.env` plus `confidential/` remain ignored. Independent source review found no blocker in the test runner or phone-link changes. Runner interruption/cleanup-timeout behavior was inspected but not executed; full confirmed-MFA HTTP success is beyond the focused phone-link regressions.

See [backend test instructions](../../backend/README.md#verification), [API tests](API_TESTS.md) and the [security audit](../security/SECURITY_AUDIT_REPORT.md).

## Cloud-session state and restart follow-up - 2026-12-06

The cloud reporting opt-in is now a persisted boolean. On Home resume, cloud mode is preferred over local-only mode and prerequisites are checked before service start. The selected device's saved installation and consent now rehydrate after app recreation. Android unit tests passed (23, 0 failures), and the debug APK was installed over USB. Location History showed accepted reports and server receipt timestamps from the laptop's isolated development backend. The DB count reached 27; a roughly 40-second background test previously grew it from 4 to 6. An induced `adb shell am crash` changed the app process, after which cloud reports stopped and the app showed a start failure; reopening and manually starting reporting restored accepted reports. This test did not simulate Android low-memory reclamation, so sticky restart behavior in that case remains unverified. Force-stop and reboot are not claimed. No coordinates are recorded here, and this is not a staging or production result.

## Physical Android location and Settings verification - 2026-12-05

Fixed the Locate map to reuse the newest actual location from the automatic on-device session. Installed the updated debug APK over USB on CPH2691 without clearing its app data. The phone showed a location marker and real observation timestamp/accuracy; no coordinates were saved in this report. Settings showed a verified development account and one registered device. Following the user's earlier explicit authorization, recorded per-device location consent and granted Android "Allow all the time" access on the debug package. Location History showed server-received reports; the local development database count increased from 4 to 6 during a roughly 40-second app-background check, and Android reported the foreground location service active. The app's pending queue remained empty. Local API readiness returned 200 and unauthenticated device access returned 401. `:app:testDebugUnitTest :app:assembleDebug` passed (21 unit tests, 0 failures); the APK installed successfully. A second privacy fix clears the prior phone number when signing out. The short background check does not guarantee uninterrupted collection and does not validate every recovery feature or production readiness. These reports are in the local isolated development database, not staging or production.

## Connected Android registration after hardware schema fix - 2026-12-05

On the USB-connected CPH2691 running `ai.traceback.android.staging` v0.6.0, retried device registration after deployment of the hardware schema update. The previous `Unsupported hardware field` response no longer occurs. The request now returns 403 `Verified mobile number required`, because this email/password account's phone is unverified. This is an expected authorization rejection, not a successful enrollment. The account's number was not manually marked verified and no development OTP bypass was enabled on shared staging. The Oracle API is active: readiness 200, unauthenticated `/api/v1/auth/security-status` 401; deployed `schemas.py` matches workspace SHA-256. No location data was uploaded. Device enrollment, cloud location reporting, and remote recovery remain unverified for this account until genuine phone verification and enrollment succeed.

The Settings inventory previously found all 21 links and physically confirmed only navigation, Battery Guardian's reversible local preference, and the Android permission-settings handoff. Travel Guard and Separation Guard remain preference-only; remote push is unavailable. This does not establish that all settings or recovery functions work.

## Account-bound phone linking regression tests - 2026-12-05

Added phone-link challenge tests to the fresh isolated database/API stack. The 38-test backend suite passed, including email/password account linking with development OTP, rejection of verification from another authenticated account, single-use replay rejection, verified credential persistence, and the staging-only 503 guard test. Android `:app:testDebugUnitTest` passed (21 tests), and `:app:assembleStaging` passed with the documented HTTPS staging origin configured. Installed the resulting v0.6.0 APK over USB on CPH2691, preserving app data, and opened the phone-verification screen. Its authenticated staging request returned 503 before creating a challenge; no code was issued, and no SMS provider or production verification flow was exercised.

## Staging endpoint deployment - 2026-12-05

Deployed current backend application source to the documented Oracle staging VM. The service restarted successfully; local readiness and external live/readiness checks returned 200. Unauthenticated `GET /api/v1/auth/security-status` returned 401 after deployment (it returned 404 before deployment). The database was already at migration head `0007_unverified_contact_phone`, so no migration was run. The previous app code is backed up on the VM. The authenticated status response was not verified against a live staging account; it is covered by the local 35-test full backend suite. No production deployment or Android rebuild occurred.

## Full backend integration suite - 2026-12-05

Applied migrations to a fresh, isolated PostgreSQL/PostGIS database and ran the complete backend test suite with Redis and a local development API available. Result: **38 passed**. This includes service-independent tests plus database-backed device identity, IMEI handling, ownership transfer, retailer verification, emergency rescue, development email registration and phone linking, and Android hardware payload validation. Three deprecation warnings remain (two Pydantic class-based config warnings and one Starlette TestClient warning). Tests ran from a repository mount in the API container because the production image's baked-in test layout does not support the repository's mixed import paths. The Oracle staging host was updated afterward with the hardware schema fix; production was not changed.

## Account security status fallback - 2026-12-05

Added an authenticated account-level endpoint for MFA and recovery-code readiness, so status does not depend on a selected device. Android uses this endpoint when available, falls back to device protection health on older servers, and presents an explicit unavailable message if neither is available. MFA enrollment success updates the current screen from the server-confirmed response. The route records an audit event and is rate limited by account.

| Check | Result |
| --- | --- |
| Android | `testDebugUnitTest assembleStaging` passed: 21 JVM tests, 0 failures; staging lint passed. APK installed/launched on CPH2691. Security displayed “Account security status unavailable”; Travel Guard and Separation Guard pages showed inactive/preference-only behavior, and Notifications identified remote push as unavailable. No feature preferences were changed. |
| Backend unit/regression suite at the earlier account-status check | 29 passed; 2 Pydantic deprecation warnings. The later full integration suite above passed 35 tests with PostgreSQL/PostGIS, Redis and a local API. |
| Oracle route availability at the earlier pre-deployment check | Unauthenticated `GET https://STAGING_HOST_OR_IP/api/v1/auth/security-status` returned HTTP 404. The route was later deployed to staging; see the deployment result above. |
| Documentation | `python scripts/verify_docs.py` passed: 190 Markdown files and 919 relative links checked. |

## Android Settings, MFA, and ownership-transfer follow-up - 2026-12-05

Android Settings now includes direct handset permission/service health, best-effort Battery Guardian controls, authenticator MFA enrollment, and recovery-code issuance. The Devices area includes a guarded manual ownership-transfer flow: the seller creates an expiring invitation, the verified buyer accepts, and the seller confirms with fresh MFA plus an Android Keystore signature. The buyer can then enroll a new installation for a device returned by the buyer's account. APIs reject unverified phone ownership and server-side authorization remains authoritative. QR scanning/rendering and direct buyer-to-seller handoff are not implemented; the flow uses manually shared links and proof fields.

| Check | Result |
| --- | --- |
| Android JVM tests and staging build | `testDebugUnitTest assembleStaging` passed; 21 tests, 0 failures; staging lint passed. APK: `apps/android/app/build/outputs/apk/staging/app-staging.apk` (v0.6.0). |
| Backend service-independent tests | 25 passed, 2 existing Pydantic deprecation warnings. Database/API integration tests were excluded because they require running PostgreSQL, Redis and API services. |
| Documentation validator | `python scripts/verify_docs.py` passed: 190 Markdown files, 916 relative links, no errors. |
| Physical install/start | Installed `app-staging.apk` on CPH2691; package manager confirmed version 0.6.0. Launched the main activity and checked the recent AndroidRuntime error filter; no fatal exception appeared. |
| Settings UI smoke check | Found all 21 Settings feature links across the screen's scroll positions. Opened Battery Guardian, toggled its local alert switch on, confirmed the screen reflected enabled state and an app job was present in Android's scheduler, toggled it off, confirmed paused state, and returned to the prior screen. The scheduler listing contained multiple app jobs, so this check does not isolate or prove execution of the specific worker. Opened Privacy settings and confirmed its permission action foregrounded Android system Settings; Back returned to TraceBack. No low-battery notification was forced; no threshold, cloud preference, or Android permission was changed. Most other setting pages were not individually opened. |
| Live MFA/transfer | Not exercised against a running API/database or two accounts. |

The APK build passing does not establish that every Settings option or recovery feature is fully functional. See the explicit availability matrix in [Android user guide](../mobile/ANDROID_USER_GUIDE.md). BLE discovery, FCM remote commands, real push delivery, automated QR transfer, and live cloud location remain unavailable or conditional.

## Android MFA and recovery-code controls - 2026-12-05

Connected Settings security controls to TOTP enrollment/confirmation and single-use recovery-code issuance. Backend issuance now requires fresh MFA or account authentication within five minutes and is rate-limited. Staging build passed, 19 Android JVM tests passed, 22 backend service-independent tests passed, and the staging APK installed on CPH2691. The new API flow was not run against an active database/Redis stack; authenticator setup and recovery were not physically exercised.

## Protection Health source correction - 2026-12-05

Replaced the stale backend permission field in Android Protection Health with direct local reads for location permission, Android Location enabled state, background permission, notifications, battery optimization, and location-session mode. Server MFA and recovery-code values remain server-backed. Android JVM tests and staging build passed (19 tests, 0 failures); staging APK installed on CPH2691. The updated Protection Health page was not visually reviewed on-device; OS permission denial/revocation paths are untested.

## Android Settings and Battery Guardian update - 2026-12-05

Settings now routes enablement of automatic local location updates through Home's permission-aware start flow and displays session state independently from the saved preference. Battery Guardian has an optional local low-battery notification worker with repeat suppression and separate local/current-phone versus server/selected-device thresholds.

- `testDebugUnitTest assembleStaging`: passed, 19 JVM tests, 0 failures.
- `adb install -r apps/android/app/build/outputs/apk/staging/app-staging.apk`: printed `Success`; package manager confirmed the v0.6.0 staging package installed.
- No low-battery scenario, Settings switch transition, sign-in, cloud location upload, or Android notification denial was exercised on the phone. WorkManager scheduling is best effort and may be delayed by Android.

## Settings location-state follow-up - 2026-12-05

Fixed the Settings auto-update switch to route to Home on enable so the existing permission-aware resume flow is executed. Added a visible location-service state independent of the preference and unit coverage for local/cloud active, starting, paused, error and enabled-but-idle states.

| Check | Result |
| --- | --- |
| `testDebugUnitTest assembleStaging` | Passed; 17 JVM tests, 0 failures; staging build succeeded. |
| USB installation | `adb install -r apps/android/app/build/outputs/apk/staging/app-staging.apk` printed `Success`; package manager confirmed version 0.6.0 and `pm path` returned the installed package. |
| Physical behavior | TraceBack remained the resumed Android activity. Automatic location switch was not toggled, so service start from that switch is not physically verified. No sign-in, backend request or location request was made. |

The broader app is not fully functional yet. At the time of this earlier audit, ownership-transfer UI had not been added. It is now present as an unverified manual flow described above. See the current availability matrix in [Android user guide](../mobile/ANDROID_USER_GUIDE.md); cloud services, SMS/Google providers, remote push, BLE, and several background alert modules remain unavailable or conditional.

## Android feature audit - 2026-12-05

The Android user guide at [ANDROID_USER_GUIDE.md](../mobile/ANDROID_USER_GUIDE.md) documents how to use the current screens and identifies features that are connected, conditional, local-only or unavailable. During the audit, fixes were made for server-backed location-history loading, duplicate enrollment on repeat tap, visibility of unverified phone state, prevention of a known-invalid enrollment attempt, session revocation on sign-out, and stale device-detail claims. Local Home location is explicitly separate from a cloud location report.

| Area | Command/check | Result |
| --- | --- | --- |
| Android unit tests and staging build | `$env:TRACEBACK_STAGING_API_BASE_URL='https://STAGING_HOST_OR_IP/'; .\apps\android\gradlew.bat -p apps/android --no-daemon testDebugUnitTest assembleStaging` | Passed; 14 JVM tests, 0 failures; staging APK assembled. |
| Staging APK install | `adb install -r apps/android/app/build/outputs/apk/staging/app-staging.apk` | Passed on connected CPH2691. App launch and interactive screen/backend behavior were not checked in this audit pass. |
| Backend service-independent suite | `python -m pytest backend/tests --ignore=backend/tests/test_device_identity.py --ignore=backend/tests/test_ownership_lifecycle_integration.py --ignore=backend/tests/test_phase12_rescue_integration.py --ignore=backend/tests/test_registration_no_otp.py -q` with synthetic test-only config | 22 passed; 1 existing Pydantic `Config` deprecation warning. The excluded tests require running API/PostgreSQL/Redis services. |
| Registration API integration | `python -m pytest backend/tests/test_registration_no_otp.py -q` against `127.0.0.1:8000` | Blocked before assertions: connection refused. Docker Desktop daemon was unavailable. No account or location record was created. |
| Documentation verifier | `python scripts/verify_docs.py` | Passed after adding the user guide to the documentation inventory: 190 Markdown files validated, 913 relative links checked, confidential paths excluded. |

These results do not constitute end-to-end verification of every feature. Cloud location, OTP delivery, phone-verification linking, live command acknowledgement, push, BLE, the newly added ownership-transfer UI, and background reliability were not validated in that audit. The APK targets staging; do not submit real user or location data to it.

## Registration correction ? 2026-12-02

Supersedes the earlier form-only test flow: Register now creates a persistent email/password account through FastAPI; Log in authenticates that same account. OTP is temporarily deferred at the user's request. Name and supplied contact phone are stored; the phone is explicitly unverified and is not a phone credential. Device enrollment and phone recovery retain their verification checks. Password confirmation stays on the client; only an Argon2id hash is stored by the backend.

Docker Desktop, PostgreSQL/PostGIS, Redis and FastAPI now run locally. Migration 0007 was applied and readiness returned ready. The real API/database test passed: registration, duplicate rejection, wrong-password rejection, same-account login, persisted profile/hash and denial of verified-phone operations. This supersedes earlier statements that these local services were unavailable. This is a local development setup, not a production deployment.

The USB test APK uses `http://127.0.0.1:8001/` with `adb reverse tcp:8001 tcp:8001`. Keep this computer, Docker and USB debugging available; after reconnecting USB, restore the reverse mapping. Production builds still require an explicit HTTPS origin. Android debug build and four JVM tests passed; the updated APK installed. The first real phone test failed before onboarding while the phone was locked. After the user unlocked it, direct AndroidJUnitRunner execution passed (1 test, 0 failures, 8.77 seconds): fill five fields, register against the real API, reach dashboard, clear the test session, and log in again with the same credentials. The synthetic account was deleted after testing. The app is left signed out on Registration. Earlier form-only UI results are historical. The earlier Gradle XML records the locked-phone failure; the later direct instrumentation command reported OK (1 test).

**Run date:** 2026-12-02 (Asia/Kolkata).
**Result:** Partial verification; no release qualification. This report records executed commands and does not treat blocked checks as passing.

## Executed checks

| Area | Command/check | Result |
| --- | --- | --- |
| Backend complete suite | `python -m pytest backend/tests -q` with synthetic test keys and local DB/Redis URLs | 22 passed; 4 integration tests failed before assertions while connecting to unavailable Redis at `127.0.0.1:56379`. No database-backed assertions completed. |
| Backend service-independent tests | `python -m pytest backend/tests --ignore=backend/tests/test_device_identity.py --ignore=backend/tests/test_ownership_lifecycle_integration.py --ignore=backend/tests/test_phase12_rescue_integration.py -q` | 21 passed; one existing Pydantic v2 deprecation warning. Includes the four Phase 13 security regression tests. |
| Web lint/build/E2E | `npm run lint`, `npm run build`, `npm run test:e2e` | Passed on Next.js 15.5.29; 5 Playwright tests passed. |
| Web dependency audit | `npm audit --audit-level=moderate` | 0 vulnerabilities across the dependency tree after Next.js/PostCSS update. |
| Android build and unit tests | `gradlew.bat --no-daemon :app:assembleDebug :app:testDebugUnitTest :app:assembleDebugAndroidTest` | Passed; debug APK and instrumented-test APK assembled, 4 JVM tests passed. |
| Android USB install and launch | `adb install -r app/build/outputs/apk/debug/app-debug.apk`, then cold launch | Passed on connected CPH2691 / Android 16; onboarding rendered and Continue reached mobile sign-in. |
| Android connected registration/login | `gradlew.bat --no-daemon -PtracebackApiBaseUrl=http://127.0.0.1:8001/ :app:connectedDebugAndroidTest` | Passed on CPH2691 / Android 16: 1 test, 0 failures. It registers against the local API, logs in with the same credentials, restores the prior phone session, and deletes the synthetic account. |
| Android release guard | `gradlew.bat --no-daemon :app:assembleRelease` without a configured release API URL | Failed closed as intended with a message requiring an explicit HTTPS API origin. No release artifact was built or signed. |
| iOS | Xcode build and Swift unit/UI tests | Not run: Xcode, Swift compiler and macOS SDK are unavailable on this Windows host. |
| Database | Alembic migration and database-backed API suites | Not run: PostgreSQL/PostGIS/Redis services unavailable. Alembic history inspection alone is not migration evidence. |
| Containers/Compose | `docker compose -f infrastructure/docker-compose.yml config --quiet` with temporary synthetic DB configuration | Passed configuration parsing. Docker daemon was unavailable, so image build/start/readiness and Nginx `-t` were not run. |
| iOS configuration syntax | Parse `apps/ios/project.yml` and `.plist` files with PyYAML/plistlib | YAML and 2 plist files parsed. This is not an Xcode build. |
| Documentation | `python scripts/verify_docs.py` | Passed: 187 Markdown files validated, 889 relative links checked, 47 requirements, 78 phase tasks; confidential paths excluded. |
| Physical-device feature matrix/performance | Android/iOS radios, backend auth/device enrollment, location/background behavior, battery, latency, load and restore drills | Android install/startup, phone-login UI and registration form are tested. OTP API, profile persistence and other backend flows remain unverified because the API service is unavailable; no iOS device/performance results are claimed. |

## Security scenario coverage

Existing tests cover schema validation, device identity/ownership, some recovery/IMEI flows, Phase 12 contact/rescue authorization, and five web route/UI cases. New Phase 13 regression tests cover recovery throttling wiring, secure default environment, OTP code omission in production, and cookie deletion attributes. There is no comprehensive executed suite for every requested category (BOLA/IDOR across all routes, admin misuse, token theft, CSRF, SSRF, XSS, spoofed location, fake BLE sightings, data deletion, or audit-log integrity). Absence of a test failure is not evidence for untested categories.

See [security tests](SECURITY_TESTS.md), [Android tests](ANDROID_TESTS.md), [iOS tests](IOS_TESTS.md), and [web tests](WEB_TESTS.md). Four database-backed integration cases remain blocked because Redis did not accept a connection. The phone UI test covers one navigation path; it does not establish that untested service or platform features work.
