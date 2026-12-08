# Native device permission model

The Android manifest declares INTERNET, network state, coarse/fine location, notification, and location foreground-service permissions. It does not request background location, phone state/IMEI, Bluetooth, camera, Accessibility Service, or privileged enrollment privileges. Permission prompts are tied to an explained feature; product consent is stored separately from OS grants.

| Permission/capability | Use | Behavior when unavailable |
| --- | --- | --- |
| Coarse/fine location | Owner-initiated location capture | Passport/device list remain available; show permission state and no fresh location |
| Notifications | Foreground service disclosure and future alerts | Explain alerts may not be delivered; no reliable ring claim |
| Foreground location service | Visible user-started capture session | Do not collect location outside the valid session |
| Network | Authentication and device APIs | Preserve eligible encrypted local queue; surface sync state |

The app collects manufacturer, model, brand, OS, ABI, RAM/storage, battery and connectivity when supported. It does not collect IMEI automatically. Manual IMEI entry is optional and sent only through the authenticated backend endpoint, which returns masked data. Android consumer permissions do not grant unrestricted IMEI access.

Recheck grants at use time and respect revocation. Current implementation does not request background location, BLE, camera or Accessibility Service. Android/iOS requirements remain platform-specific; see [consent](../compliance/CONSENT_MANAGEMENT.md), [feasibility](../architecture/PLATFORM_FEASIBILITY.md), and [requirements](../../REQUIREMENTS.md).

## iOS Phase 06

Core Location uses `NSLocationWhenInUseUsageDescription` and a user-initiated When In Use request. Denied/restricted and approximate states are explicit, and a Settings handoff is available after denial. No Always request is made. Notification authorization is optional and distinct from APNs registration/delivery. `NSBluetoothAlwaysUsageDescription` explains the explicit capability check; Core Bluetooth is not initialized automatically or used for scanning/advertising. No IMEI, contacts-address-book, microphone, camera or private-API permission is requested.

OS permission never substitutes for server owner authorization or product consent. Account/passport flows remain usable after location/notification/Bluetooth denial. See [iOS architecture](IOS_ARCHITECTURE.md) for the adapter scope and [iOS tests](../testing/IOS_TESTS.md) for pending platform evidence.
