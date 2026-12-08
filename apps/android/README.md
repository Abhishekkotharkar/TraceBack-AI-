# TraceBack Android app

Kotlin/Jetpack Compose app for TraceBack AI. Open this directory as the Gradle project. The Gradle wrapper uses Gradle 9.6.0; the app is configured for API 36 and Java 17. `local.properties` is machine-specific and ignored.

Build and run unit tests: `./gradlew :app:assembleDebug :app:testDebugUnitTest` (Windows: `gradlew.bat`). The API base defaults to `http://10.0.2.2:8001/` for a local Android emulator. For a USB-connected phone, run the local API on the development PC, expose it only on `127.0.0.1`, run `adb reverse tcp:8101 tcp:8101`, and build with `-PtracebackDevelopmentApiBaseUrl=http://localhost:8101/`. The debug APK allows cleartext only to `localhost`; staging and production builds require HTTPS. Never point a production build at a development API.

The app connects only to implemented backend routes. Phase 12 adds trusted-contact grants, one-hour rescue snapshots, protection health/preferences, and owner-requested Lost Mode. Location/reporting and push remain best-effort or unavailable; BLE discovery and safe-zone geofencing remain disabled. Sensitive actions use a Keystore-protected app PIN and Android device authentication. No persistent tracking after reset/power-off or system lock is claimed. See the [Android user guide](../../docs/mobile/ANDROID_USER_GUIDE.md) for screen instructions and current feature availability, and [Phase 12](../../docs/management/PHASE_12.md) for implementation scope.

### Oracle staging APK

The current staging build targets `https://STAGING_HOST_OR_IP/` and is separate from the development and production variants. On Windows PowerShell:

```powershell
$env:TRACEBACK_STAGING_API_BASE_URL = "https://STAGING_HOST_OR_IP/"
./gradlew.bat :app:assembleStaging
adb install -r app/build/outputs/apk/staging/app-staging.apk
```

The staging APK is configured for the Oracle HTTPS API. Do not use it with real personal, device, IMEI, or location data. Historical infrastructure health checks do not establish that account login, device enrollment or location upload works for your account. See [Android user guide](../../docs/mobile/ANDROID_USER_GUIDE.md) and [Phase 13 test report](../../docs/testing/FINAL_TEST_REPORT.md) for current evidence and blockers.
