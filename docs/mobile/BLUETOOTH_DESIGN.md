# Bluetooth design

Phase 08 explores phone-as-advertiser and phone-as-scanner roles separately. Begin with a capability matrix for Android→Android, Android→iOS, iOS→Android, and iOS→iOS, each across foreground/background states. A simulator is insufficient.

A proposed advertisement contains a protocol version and short-lived opaque discovery material. Do not put account ID, permanent Device ID, phone number, or IMEI in payloads or service names. Payload size, discoverability, rotation, and platform behavior remain lab questions.

An opted-in finder may assemble encrypted observation evidence for the target owner. Review metadata leakage, replay, linkability, unwanted tracking detection, and key loss before any pilot.

No standardized Bluetooth Mesh network is assumed. See [BLE terminology](../recovery/BLE_MESH.md), [rotating identifiers](../recovery/ROTATING_IDENTIFIERS.md), and TB-022–TB-024 in [requirements](../../REQUIREMENTS.md).
