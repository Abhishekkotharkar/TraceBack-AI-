# TraceBack iOS application

Phase 06 implements Swift/SwiftUI source for iOS 17 and later in the existing `apps/ios` directory. The XcodeGen specification creates the `TraceBack` application and `TraceBackTests` / `TraceBackUITests` targets. This Windows workspace cannot run Xcode or Apple-platform tests; source delivery is not a successful native build.

## Configure and generate on macOS

Install a supported Xcode with an iOS Simulator runtime, select its developer directory, and install XcodeGen. From the repository root:

```sh
xcodebuild -version
xcrun simctl list devices available
cd apps/ios
xcodegen generate --spec project.yml
xcodebuild -list -project TraceBack.xcodeproj
```

`Config/Debug.xcconfig` supplies the simulator development API URL `http://localhost:8001`; `Config/Release.xcconfig` supplies an intentionally unusable HTTPS example that must be replaced with the approved API host. `API_BASE_URL` feeds the `TraceBackAPIBaseURL` Info.plist key. `Config/Info-Debug.plist` permits local networking for the simulator, while `Config/Info.plist` keeps release App Transport Security strict. Runtime API configuration also rejects cleartext non-loopback endpoints. The debug localhost allowance must not be extended to arbitrary hosts or copied into release. A physical iPhone cannot reach the development machine through its own localhost; use a reachable HTTPS development service. Do not copy `.env` secrets into the app.

## Build and test

Copy an available iOS Simulator UDID from `simctl` and substitute it below:

```sh
xcodebuild -project TraceBack.xcodeproj -scheme TraceBack -configuration Debug -destination 'platform=iOS Simulator,id=SIMULATOR_UDID' -derivedDataPath .build build CODE_SIGNING_ALLOWED=NO
xcodebuild -project TraceBack.xcodeproj -scheme TraceBack -configuration Debug -destination 'platform=iOS Simulator,id=SIMULATOR_UDID' -derivedDataPath .build -resultBundlePath .build/TraceBackTests.xcresult test CODE_SIGNING_ALLOWED=NO
```

Use a fresh result-bundle path for another run. Record Xcode/macOS/runtime versions, commit or source snapshot, command exit status and `.xcresult` evidence. Test source has been written; these commands have not been run on this Windows workspace. See [iOS test scenarios](../../docs/testing/IOS_TESTS.md).

## Signed device and APNs

Set a unique `PRODUCT_BUNDLE_IDENTIFIER` and the approved `DEVELOPMENT_TEAM` in a local configuration or Xcode signing settings. Register the matching App ID, configure a development provisioning profile and enable Push Notifications only for a signed APNs build. Never embed APNs provider keys or signing certificates in source. APNs needs a matching `aps-environment` entitlement/profile and a real provider integration; local permission grant or device-token receipt does not establish server delivery. The backend currently has no authenticated push-token registration endpoint.

APNs is disabled by default through `PUSH_ENABLED=NO`. For a development-device build after configuring a matching development profile, pass the optional entitlement file and flag:

```sh
xcodebuild -project TraceBack.xcodeproj -scheme TraceBack -configuration Debug -destination 'platform=iOS,id=DEVICE_UDID' DEVELOPMENT_TEAM=YOUR_TEAM PRODUCT_BUNDLE_IDENTIFIER=YOUR_REGISTERED_APP_ID CODE_SIGN_ENTITLEMENTS=Config/APNs.entitlements PUSH_ENABLED=YES API_BASE_URL=https://your-development-api.example build
```

`Config/APNs.entitlements` specifies the development APNs environment only. A distribution build needs the appropriate distribution profile/environment and a separately reviewed release configuration; do not reuse development signing assumptions. Do not add `-allowProvisioningUpdates` without deciding to permit Xcode account/provisioning changes.

Open `TraceBack.xcodeproj`, select the `TraceBack` scheme and connected development device, and build using the local signing configuration. Record permission denial, Keychain reinstall/restore behavior, one-shot location accuracy/time and APNs registration errors. Device commands and backend push delivery remain unavailable.

## Feature boundaries

Existing backend routes support OTP, recovery codes, sessions, device enrollment/proof, owner restore, consent, passport, trusted-contact grants, expiring owner-selected rescue snapshots, protection health/preferences and owner-requested Lost Mode. Google login needs native client setup and linked credentials; Apple login needs a verification service. Location history, command delivery, recovery-case listing, push, background BLE discovery and safe-zone geofencing remain unavailable. Core Location is foreground-only; Core Bluetooth checks capability after an explicit action and does not scan/advertise. The local app PIN uses Keychain-backed PBKDF2 and sensitive actions invoke LocalAuthentication. No private IMEI access, reset/power-off tracking, hidden tracking or system lock is claimed.

See [Phase 06](../../docs/management/PHASE_06.md), [architecture](../../docs/mobile/IOS_ARCHITECTURE.md), and the [design system](../../docs/design/DESIGN_SYSTEM.md).
