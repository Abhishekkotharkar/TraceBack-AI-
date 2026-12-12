# Platform feasibility

Evidence checked 2026-11-30; release teams must recheck target OS and store rules. “Conditional” is not a measured implementation result.

| Feature | Android ordinary app | iOS ordinary app | Product classification |
| --- | --- | --- | --- |
| Permitted online location | Permission/lifecycle dependent | Permission/lifecycle dependent | Conditional |
| Background location | Throttled and policy constrained | OS lifecycle constrained | Conditional, no timing guarantee |
| Remote ringing | Best effort in supported execution states | Notification-based experience unless demonstrated capability | Conditional |
| Automatic IMEI | Restricted; ordinary grants are insufficient | No public ordinary-app route assumed | Optional owner declaration |
| Phone-to-phone BLE | Needs physical-device and lifecycle testing | Background advertising/scanning constraints | Research |
| Reset/power-off persistence | No normal-app guarantee | No normal-app guarantee | Unsupported consumer claim |
| Managed recovery | Eligible enrollment and vendor capability | Eligible enrollment and vendor capability | Conditional integration |

Android restricts non-resettable identifiers; background location and BLE scheduling remain platform-controlled. Sources: [identifier restrictions](https://developer.android.com/about/versions/10/privacy/changes), [location limits](https://developer.android.com/develop/sensors-and-location/location/battery), [BLE background guidance](https://developer.android.com/develop/connectivity/bluetooth/ble/background).

Apple documents background BLE differences and relaunch conditions. Source: [Core Bluetooth background guide](https://developer.apple.com/library/archive/documentation/NetworkingInternetWeb/Conceptual/CoreBluetooth_concepts/CoreBluetoothBackgroundProcessingForIOSApps/PerformingTasksWhileYourAppIsInTheBackground.html), [relaunch rules](https://developer.apple.com/documentation/technotes/tn3115-bluetooth-state-restoration-app-relaunch-rules).

These constraints motivate the conservative classification above; they do not validate our unbuilt app. Native Find My/Find Hub behavior is not evidence that TraceBack can use their networks. See [limitations](../recovery/RECOVERY_LIMITATIONS.md) and [compatibility tests](../mobile/DEVICE_COMPATIBILITY.md).

## BLE evidence update (2026-12-10)

| Platform behavior | Evidence-based limit | RIE consequence |
| --- | --- | --- |
| Android permissions | Android 12+ requires runtime Nearby Devices permission for scan/advertise. If BLE scan results derive physical location, location permission is required separately. | Request each permission only after its purpose is explained; denial leaves the relevant role unavailable. |
| Android background scan | Filtered `BluetoothLeScanner` `PendingIntent` scans can deliver a matching event while the app process is absent. Device lifecycle, filters, battery controls and background/foreground-service restrictions still apply; periodic scans are discouraged. Companion Device Manager has use-case/filter limits and does not support unbonded rotating MAC addresses. | Test exact Android versions/manufacturer builds. No exact cadence or indefinite scanning guarantee; do not use Companion Device Manager as a generic community mesh. |
| iOS background central | Core Bluetooth background modes are event-driven. Background scanning coalesces repeated discoveries and may increase scan intervals. Current iOS 26 docs describe a narrow Live Activity condition for certain background scanning privileges. | Treat each OS/lifecycle configuration as a separate test; the exception is not a general continuous-scan guarantee. |
| iOS background peripheral | Advertising is best effort; background local name is omitted and service UUIDs move to an overflow area discoverable only by explicitly scanning iOS devices. | Cross-platform discovery of an iOS background advertiser by Android is unproven and a go/no-go gate. |
| Unwanted-tracker alerts | Android and Apple document compatible tracker ecosystems/specifications; this does not prove arbitrary TraceBack payloads are detected. Apple Find My accessory integration requires MFi program access. | Custom BLE needs its own anti-stalking review; do not claim participation in Find My/Find Hub or OS tracker alerts. |

Primary sources: [Android BLE background communication](https://developer.android.com/develop/connectivity/bluetooth/ble/background), [Android Bluetooth permissions](https://developer.android.com/develop/connectivity/bluetooth/bt-permissions), [Android background foreground-service restrictions](https://developer.android.com/develop/background-work/services/fgs/restrictions-bg-start), [Apple Core Bluetooth](https://developer.apple.com/documentation/corebluetooth), [Apple peripheral advertising behavior](https://developer.apple.com/documentation/corebluetooth/cbperipheralmanager/startadvertising%28_%3A%29), [Apple Find My accessory program](https://developer.apple.com/find-my/), [Android unknown tracker alerts](https://support.google.com/android/answer/13658562), and [Apple unwanted-tracker alerts](https://support.apple.com/en-us/119874). See the [RIE offline feasibility report](../recovery-intelligence/OFFLINE_FEASIBILITY.md) for the role matrix and prototype gate.
