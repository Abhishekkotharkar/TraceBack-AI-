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
