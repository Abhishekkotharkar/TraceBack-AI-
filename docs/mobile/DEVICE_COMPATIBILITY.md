# Android device compatibility

The app is configured with minSdk 24, compileSdk 36, and targetSdk 36. This is a build configuration, not a release support promise. The workspace SDK currently contains Android API 36. No physical-device compatibility results have been recorded.

Expected variation includes Google Play Services availability, location provider quality, runtime permission precision, notification settings, background scheduling, vendor battery controls, Keystore implementation, network transitions and low-power behavior. Record model, OS build, target SDK, app build, permission state and battery settings per test.

Publish a capability matrix only after reference and vendor-modified device checks. BLE, managed enterprise features, post-reset recognition, and privileged hardware access are not represented as supported consumer capabilities. See [acceptance criteria](../testing/ACCEPTANCE_CRITERIA.md) and [platform feasibility](../architecture/PLATFORM_FEASIBILITY.md).

## iOS Phase 06 source target

The SwiftUI specification targets iOS 17 and later. This is a proposed deployment floor, not a tested supported-device matrix. The Windows workspace cannot build iOS targets or test Core Location, Core Bluetooth, Keychain or APNs. Record simulator and signed physical-device evidence using [iOS tests](../testing/IOS_TESTS.md) before publishing compatibility claims.
