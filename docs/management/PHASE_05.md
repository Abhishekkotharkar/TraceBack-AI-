# Phase 05 - Native Android application

**Status:** In progress; the Android app scaffold and core owner flows are implemented, but build verification and backend capability gaps remain.
**Accountable role:** Android engineering.
**Entry dependencies:** Phase 02 device identity APIs, Phase 03 authentication foundations, Android SDK. Phase 02/03 remain partial; development OTP is not production delivery.
**Requirement coverage:** TB-007, TB-008, TB-010?TB-013, TB-038, TB-044; acceptance definitions remain in [REQUIREMENTS.md](../../REQUIREMENTS.md). The earlier user recovery website (TB-014) remains deferred and unassigned after the explicit Phase 06 iOS scope change.

## Deliverables and tasks

| Task | Work | Reviewable output |
| --- | --- | --- |
| P05-01 | Create Kotlin/Compose application with presentation, domain and data boundaries | Buildable app, accessible route catalog for all 30 mobile screens, English/Hindi/Marathi title resources, light/dark themes |
| P05-02 | Integrate authentication, identity, passport and supported registration APIs | OTP/login, signed installation enrollment, owner-verified restore, passport, consent and masked manual IMEI flows |
| P05-03 | Implement permission and device protection UI | Purpose explanations, optional location authorization, hardware summary and honest capability states |
| P05-04 | Implement authorized location capture and offline queue | Fused Location Provider timestamp/accuracy, visible foreground capture, encrypted SQLite queue and constrained WorkManager sync |
| P05-05 | Add tests and validate Android artifact | Unit/UI test sources, successful build/test record, debug APK when SDK/tooling permits |

## Implemented scope

The app uses Kotlin, Jetpack Compose, Android Keystore P-256 signing keys, encrypted session/data storage, API calls for the endpoints that exist, an installation proof and owner restore flow, hardware metadata collection, an IMEI validator/manual entry, consent-gated foreground location capture, and encrypted offline queue storage. The UI catalog routes to all 30 screens and labels backend-unavailable operations as unavailable. Localization resources are ready for English, Hindi, and Marathi screen titles; full translated critical-flow copy and localization review remain outstanding.

## Explicit capability limits

The backend provides signed location-ingest and owner-authorized history endpoints. Android now constructs the backend's canonical signed payload, uploads one-shot reports, retries queued reports through WorkManager, fetches owner-visible history, and renders the results on a MapLibre map. The debug build and JVM tests passed; the APK installed on a connected Android 16 phone and a visual check confirmed the home/map screens and online basemap tiles render. The phone's location permission, verified device enrollment, actual location upload, server marker/accuracy area and foreground-session behavior were not exercised because no verified enrolled device was available. Do not describe this as verified phone tracking. Lost Mode acknowledgement, remote commands, recovery-case management and push delivery remain incomplete or unverified. Location is collected only after explicit consent and through a visible foreground action/session; no background location permission or uninterrupted-execution claim is made. BLE finding, privileged IMEI access, consumer factory-reset/power-off tracking, telecom tower lookup, and covert later-buyer tracking are not implemented. FCM credentials and server push registration are not configured.

## Exit gate

Close only after a clean Android debug build and unit tests, UI tests on an emulator/device, review of endpoint coverage and truthful unavailable states, and documentation of remaining platform constraints. A generated APK alone does not establish runtime or recovery correctness.

## Verification evidence

On 2026-11-30 the installed SDK contained Android API 36 only. The first Gradle attempt found AndroidX dependencies requiring API 37 and did not compile; dependency versions were adjusted to target the installed API 36. The source root for the existing Phase 04 Keystore adapter was corrected. The final command `gradlew.bat --no-daemon :app:assembleDebug :app:testDebugUnitTest :app:assembleDebugAndroidTest` passed. The debug APK was generated at `apps/android/app/build/outputs/apk/debug/app-debug.apk` (20,995,409 bytes). JVM unit tests passed: 4 tests, 0 failures. The instrumented UI test APK compiled successfully, but the UI test was not executed because `adb devices -l` found no emulator or connected device. `python scripts/verify_docs.py` passed (179 Markdown files, 801 relative links). No runtime/device validation has been recorded.

On 2026-12-03, the updated APK (24,104,034 bytes) was installed and launched on CPH2691 / Android 16. The adaptive icon renders from compiled launcher resources. One USB AndroidJUnitRunner test passed against the running development API: registration, dashboard access, sign-out, and login using the same credentials. The phone's existing encrypted session was restored after test completion, and the synthetic test account was deleted. OTP remains deferred in the development signup and the phone is stored unverified. This does not verify device enrollment, location, permissions, background behavior, or other recovery paths.

See [Android architecture](../mobile/ANDROID_ARCHITECTURE.md), [permissions](../mobile/DEVICE_PERMISSIONS.md), [location services](../mobile/LOCATION_SERVICES.md), [background execution](../mobile/BACKGROUND_EXECUTION.md), and [Android tests](../testing/ANDROID_TESTS.md).
