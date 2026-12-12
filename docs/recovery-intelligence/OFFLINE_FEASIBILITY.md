# Offline recovery feasibility (RIE Phase 8)

**Classification:** Research only. Not implemented, not enabled, and not available to users. No physical-device results are available. Evidence checked 2026-12-10; recheck platform documentation and store rules before any prototype release.

RIE Phase 8 is distinct from master Phase 08, which covers online recovery. This document evaluates a voluntary BLE beacon/helper design. It does not authorize implementation or production use.

## Existing project evidence

- Android source contains no `BluetoothLeScanner`, scan, or advertiser implementation.
- iOS `BluetoothService` creates a `CBCentralManager` to inspect readiness/state; it does not scan or advertise.
- PostgreSQL has an `offline_sightings` model, but no authenticated sighting endpoint, reviewed payload protocol, replay/deduplication service, or owner recovery flow was found.
- BLE acceptance evidence AT-022 through AT-024 is not run. No reliability, latency, or power measurements exist.

A schema object is not a functioning recovery service. The product must continue to show this capability as unavailable/research only.

## Proposed roles and data flow

1. **Target phone:** enrolled and owner-verified before loss. Its user separately opts into BLE finding and accepts the supported system permissions. When the app/system is permitted to run, it advertises short-lived opaque discovery material. No server can start advertising after the target has gone offline.
2. **Helper phone:** a different user explicitly opts in to finding and grants the permissions needed for BLE scanning. If the helper’s approximate location is attached, that requires a separate location purpose/permission and consent. BLE scan permission alone is not location consent.
3. **Sighting:** helper app records only the observed rotating token, observation time, signal metadata and optional consented approximate helper location. The location is an estimate of where the helper observed a radio packet; it is not the target’s GPS location, exact range, direction, or proof that the target was there.
4. **Relay:** helper queues a bounded encrypted event offline and uploads it when internet access returns. Backend must authenticate the helper, validate target enrollment/ownership epoch/consent and token window, deduplicate, enforce quotas and return no owner identity to the helper. The owner alone can read/decrypt valid sightings.
5. **Recovery view:** label any result **Nearby sighting**, include observation time and uncertainty, and distinguish it from a target-reported GPS fix. Never display a sighting as Live GPS.

This flow is conceptual. Token resolution/routing, cryptographic suite, key recovery and ownership transfer are unresolved; no custom protocol is selected here. Do not implement it before the review gates in [prototype plan](OFFLINE_PROTOTYPE_PLAN.md) pass.

## Platform and role feasibility

| Scenario | Current documented capability | Feasibility assessment |
| --- | --- | --- |
| Android foreground advertise | BLE advertising is available on supported hardware with `BLUETOOTH_ADVERTISE` runtime permission on Android 12+; user must enable Bluetooth. | Suitable for a controlled foreground capability demo, not yet implemented or measured. |
| Android foreground scan | BLE scanning is available on supported hardware with `BLUETOOTH_SCAN` runtime permission on Android 12+. If scan results derive helper physical location, location permission is required. | Suitable for a controlled foreground demo. Request helper location separately and only if required. |
| Android background scan | `BluetoothLeScanner` supports filtered scans with a `PendingIntent` to deliver matching results when the process is not running; device lifecycle, process state, filters, battery controls and Android background/foreground-service restrictions still apply. Periodic polling scans are discouraged. Companion Device Manager has use-case/filter limitations and does not support unbonded rotating MAC addresses. | Conditional research candidate; measure per Android version and manufacturer. No exact cadence, uninterrupted scan, or force-stop behavior is promised. |
| Android background advertise | BLE advertiser/service behavior depends on the process and OS scheduling. A visible foreground service can support eligible user-visible work, but background service start limits apply. | Not assumed to survive process termination or force-stop. Must be measured and accurately described. |
| iOS foreground central/peripheral | Core Bluetooth supports central scanning and peripheral advertising when the manager is powered on and required user authorization is present. | Foreground interoperability can be tested on physical devices; not implemented in TraceBack. |
| iOS background central | Declared Core Bluetooth background modes permit some event-driven work. Documented behavior coalesces repeated discoveries and may increase scan interval when apps scan in background. Current iOS 26 documentation describes a narrow Live Activity condition for certain background scanning privileges. | Conditional, version-specific research; no continuous/background guarantee. Record whether the special Live Activity path is in scope before implementation. |
| iOS background peripheral | Background advertising is best-effort; the local name is omitted and service UUIDs move to an overflow area discoverable only by an iOS device explicitly scanning for them. | Cross-platform discovery of an iOS background target by an Android helper is unproven and may be unsupported. Treat each iOS advertiser pair as a separate gate. |
| iOS app suspended/terminated | Core Bluetooth background modes and restoration support selected Bluetooth event lifecycles; they do not promise indefinite execution or arbitrary beacon payload scheduling. | Measure supported event paths; stopped/force-quit and reboot behavior must not be represented as reliable without device evidence. |

Sources: [Android BLE background communication](https://developer.android.com/develop/connectivity/bluetooth/ble/background), [Android Bluetooth permissions](https://developer.android.com/develop/connectivity/bluetooth/bt-permissions), [Android foreground-service start restrictions](https://developer.android.com/develop/background-work/services/fgs/restrictions-bg-start), [Apple Core Bluetooth](https://developer.apple.com/documentation/corebluetooth), [Apple Core Bluetooth background processing](https://developer.apple.com/library/archive/documentation/NetworkingInternetWeb/Conceptual/CoreBluetooth_concepts/CoreBluetoothBackgroundProcessingForIOSApps/PerformingTasksWhileYourAppIsInTheBackground.html), and [Apple peripheral advertising behavior](https://developer.apple.com/documentation/corebluetooth/cbperipheralmanager/startadvertising%28_%3A%29).

## Cross-platform test matrix

| Target advertiser | Helper scanner | Foreground feasibility | Background feasibility |
| --- | --- | --- | --- |
| Android | Android | Testable in a controlled foreground lab; not yet verified. | Research candidate; test `PendingIntent` and lifecycle restrictions on exact devices. |
| Android | iOS | Requires service payload/API interoperability and iOS scan permission. | Research only; measure coalescing, service filter and lifecycle behavior. |
| iOS | Android | Foreground Core Bluetooth is testable; not yet verified. | High-risk/unproven due iOS background advertisement restrictions; no parity claim. |
| iOS | iOS | Foreground Core Bluetooth is testable; not yet verified. | Research only; measure platform event and advertisement restrictions, including current OS-specific conditions. |

Every cell must include exact model, OS/build, app build, permissions, screen/process state, radio state, environment, trial count and observed outcomes. A simulator or one successful foreground scan cannot establish a supported device matrix.

## Scope boundaries and unavailable integrations

- Both target and helper must be enrolled/opted in for their distinct roles. No silent tracking of an unenrolled handset or non-participant is allowed.
- The target must be powered, Bluetooth enabled, enrolled, consented, and able to run permitted code. An offline target cannot receive a server command to begin advertising.
- BLE cannot locate a powered-off phone, an erased app, a factory-reset phone, or hardware that has disabled Bluetooth. No system or carrier network is assumed.
- Apple Find My accessory participation requires the MFi program and its technical resources; generic Core Bluetooth access is not Find My network access. Android Unknown Tracker Alerts cover compatible ecosystem devices, not arbitrary TraceBack payloads. Neither system alert is evidence that a custom beacon is detected.
- Requested 5/10/20/60-second or adaptive settings are preferences for experiments, not guaranteed OS schedules.
- RSSI is noisy and affected by environment, device orientation and hardware. Do not convert it to an exact distance/direction or route.

The current product stays BLE-disabled. See [threat model](OFFLINE_THREAT_MODEL.md), [prototype plan](OFFLINE_PROTOTYPE_PLAN.md), [test criteria](OFFLINE_TEST_CRITERIA.md), and canonical requirements TB-022 through TB-024.
