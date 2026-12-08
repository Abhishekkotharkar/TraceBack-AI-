# iOS architecture

Phase 06 provides SwiftUI presentation, domain models/policies, an HTTP client and explicit platform adapters in the existing [iOS application](../../apps/ios/README.md). The XcodeGen specification targets iOS 17 with Swift 5.9 language settings and separate app, unit-test and UI-test targets. Build validation requires macOS/Xcode; no Apple SDK compilation is claimed on Windows.

## Boundaries

The UI observes a main-actor application store. The store coordinates authenticated API calls and local permission/capability state. HTTP transport encodes typed request bodies, reports bounded user-facing errors, and uses the configured API base. The backend authorizes every owner resource; a device selection or visible screen grants no authority. Keychain stores session material with device-only access and non-synchronizing attributes. Installation signing reuses the existing P-256 adapter with explicit key lifecycle operations.

Enrollment creates a distinct local installation key, submits its public key, signs the server challenge and activates only after proof succeeds. Restore is owner verified and creates a new installation binding. Missing keys must not silently regenerate under an active installation ID. First-launch handling must not treat retained Keychain data as proof of a valid post-reinstall enrollment. Cloud record IDs do not identify a physical reset phone by themselves.

## Screens and capability states

The SwiftUI shell follows semantic light/dark colors, native typography, accessible labels and scalable layouts from the [design system](../design/DESIGN_SYSTEM.md). Phase 12 connects trusted-contact invitations/acceptance, owner-selected expiring emergency snapshots, protection health, guard preferences and owner-requested Lost Mode. App PIN verification uses PBKDF2 through CommonCrypto and device-owner authentication uses LocalAuthentication. The client has no active push-delivery, background BLE, local safe-zone geofence, low-battery final-send or emergency-dispatch integration; unknown permission/battery state is stated explicitly.

## Platform adapters

Core Location requests When In Use authorization only for an explicit feature action and reports one observation with timestamp and accuracy. OS permission and product consent are separate; withdrawal or loss of eligibility clears local observation state. Apple recommends asking when the feature needs access and handling authorization changes ([Core Location authorization](https://developer.apple.com/documentation/corelocation/requesting-authorization-to-use-location-services)). The current client does not enable location background mode or request Always authorization.

Core Bluetooth is a permission/capability adapter. It initializes only after an explicit user action and does not discover, advertise or publish stable device identifiers. Offline finding remains gated research ([Bluetooth authorization](https://developer.apple.com/documentation/corebluetooth/cbmanagerauthorization)).

APNs adapter hooks request notification authorization and receive registration success/failure. A device token is not a secret API credential and is not proof of successful delivery. Signed provisioning, entitlements and an authenticated server token registration/provider path are still required ([APNs registration](https://developer.apple.com/documentation/usernotifications/registering-your-app-with-apns)). Push payloads cannot execute arbitrary commands or trigger hidden location capture.

No audio/VoIP/location/Bluetooth background mode is used to keep the app alive. No private IMEI API, hidden tracking, unauthorized system restriction or factory-reset persistence is implemented. See [background execution](BACKGROUND_EXECUTION.md), [permission model](DEVICE_PERMISSIONS.md), and [iOS tests](../testing/IOS_TESTS.md).
