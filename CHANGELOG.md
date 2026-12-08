# Changelog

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
