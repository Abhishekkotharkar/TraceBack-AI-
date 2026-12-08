# TraceBack AI v0.6.0 implementation report

**Date:** 2026-12-05
**Scope:** Audited the existing repository, completed the Android environment/release foundation, and deployed a staging API to the authorized Oracle VM. This report distinguishes verified staging behavior from pending integrations and production readiness.

## Completed in this increment

- Android version name is 0.6.0.
- API origin configuration supports development, staging and production. Development keeps an emulator-only `10.0.2.2` fallback and supports the legacy build property used for local/USB testing. Staging and production require non-placeholder HTTPS origins.
- Production Android release is non-debuggable, enables R8 code shrinking and resource shrinking, and requires the production HTTPS host. A release build fails closed if development OTP is explicitly requested as a build property.
- Added initial R8 keep rules for MapLibre and Google location SDKs.
- Existing Android API I/O failures now present a readable connection message rather than the raw OkHttp stream exception.
- Existing local Docker Compose stack was restarted without removing volumes. On 2026-12-04, PostgreSQL, Redis and FastAPI reached healthy/ready; USB reverse forwarding to port 8001 was verified. Successful credential login was not attempted because credentials were not supplied.
- On 2026-12-05, deployed FastAPI natively under a non-root systemd account, installed Redis and PostGIS support, created a separate `traceback` database, and applied migration `0007_unverified_contact_phone`; the existing `jarvis` DB was not changed. Nginx proxies HTTPS `/api/` and `/health/` to loopback. External health/readiness checks passed.
- Synthetic staging API checks passed: register (201), duplicate register (409), wrong password (401), login (200), and authenticated owner device list (200). The synthetic test account was deleted after the check.
- Built the staging Android APK against `https://STAGING_HOST_OR_IP/`, installed it alongside the existing app on CPH2691, and issued a launch intent. Interactive phone login/location upload were not verified.

## Existing functionality audit

| Capability | State |
|---|---|
| Email/password registration and login, refresh/session endpoints | Implemented; prior local API/device integration evidence is in [Android tests](../testing/ANDROID_TESTS.md) and [Phase 13](PHASE_13.md). |
| Development OTP | Backend returns a development code only when `TRACEBACK_ENVIRONMENT=development`; challenge endpoints implement expiry and rate limits. This is not an external SMS provider. |
| Device registration/passport/installation proof | Implemented in source with device identity keys and owner/verified-phone checks. Actual account/device test coverage varies; verified-phone registration remains enforced. |
| Foreground current-phone GPS and MapLibre display | Implemented and physically observed on CPH2691 / Android 16. Local preview is one-shot. |
| Signed location reports and owner-authorized history | Implemented in source. The 2026-12-04 recovery verified API readiness but did not submit a new location report. |
| Keystore and encrypted local queue | Implemented in source; broader key-loss, offline, reboot and backup behavior needs physical test coverage. |
| Lost Mode | Owner-requested state API exists. Device execution acknowledgement/retry is incomplete; no remote execution success should be claimed. |
| FCM remote commands, ring and command acknowledgement | Not integrated. Firebase credentials and enrolled command-capable second test device are not present. |
| Location sessions, adaptive scheduling, geofences | Foreground session source and offline queue exist. Adaptive reliability, geofence delivery and lifecycle scenarios remain unverified/incomplete. |
| Ownership transfer | Backend transactional transfer flows exist in source, but all security and two-account/device acceptance paths are not verified in this release increment. |
| QR lost-device recovery and contact sharing | Contact/rescue APIs and UI source exist; a QR public/private data-minimized recovery flow is not complete. |
| BLE recovery | Disabled research; rotating relay protocol, unwanted-tracking tests and two-device evidence remain blockers. |
| Web recovery | Many routes remain explicitly labeled sample/prototype and are not fully API-backed. |
| Cloud-hosted HTTPS API | Staging verified; production unavailable | Oracle host `STAGING_HOST_OR_IP` serves a valid short-lived IP certificate and API health routes. Certbot's renewal timer exists but dry-run renewal did not complete. Production origin, SMS/OIDC credentials, backups, monitoring, and production secret management remain absent. |

## Verification

Commands: `gradlew.bat :app:assembleStaging` with `TRACEBACK_STAGING_API_BASE_URL=https://STAGING_HOST_OR_IP/`, and `gradlew.bat :app:testDebugUnitTest`.
Result on 2026-12-05: staging assemble **BUILD SUCCESSFUL**; debug JVM suite **BUILD SUCCESSFUL**, 6 tests passed. Staging APK installed on CPH2691; UI login and GPS reporting were not exercised. The initial attempt included a nonexistent `testStagingUnitTest` task and failed at task selection. `gradlew tasks --all` also failed because the Compose Preview plugin requires unit tests on a release variant where this build disables them. The valid debug unit test task passed. A release assemble check failed closed as intended because no production API origin was configured; no release artifact was produced.

Service evidence: Oracle staging public `GET https://STAGING_HOST_OR_IP/health/live` and `/health/ready` returned HTTP 200; readiness body was `{"status":"ready"}`. PostgreSQL, Redis, and API bind to loopback, and API migration head is `0007_unverified_contact_phone`. Existing `jarvis` DB was not changed. Local Compose volumes were also retained.

## Build and run

Development emulator APK:

```powershell
./apps/android/gradlew.bat -p apps/android assembleDebug
```

USB phone using the local API:

```powershell
docker compose -f infrastructure/docker-compose.yml up -d --build
adb reverse tcp:8001 tcp:8001
./apps/android/gradlew.bat -p apps/android assembleDebug -PtracebackApiBaseUrl=http://127.0.0.1:8001/
adb install -r apps/android/app/build/outputs/apk/debug/app-debug.apk
```

Staging requires `TRACEBACK_STAGING_API_BASE_URL=https://<approved-staging-host>` before `assembleStaging`. Production APK/AAB requires `TRACEBACK_PRODUCTION_API_BASE_URL=https://<approved-production-host>`, release signing configuration, then `assembleRelease` / `bundleRelease`. Never use placeholder hosts or development credentials for a published build.

## Remaining limitations and release blockers

No cloud service was provisioned; no FCM/APNs delivery is configured; no external SMS provider is integrated; no two-device remote-command test is possible with the current evidence; iOS cannot be built in this Windows environment; BLE stays disabled; background location/geofence/reboot performance is not established; legal/store declarations and production monitoring/backups are not approved. Ordinary apps do not track after factory reset, deletion or power-off. v0.6.0 is a development target, not a production-ready release.
