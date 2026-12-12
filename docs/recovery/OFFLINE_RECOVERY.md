# Offline recovery

?Offline? means the lost target lacks internet; it does not mean powered off, erased, or guaranteed to execute. A possible recovery flow requires a functioning BLE advertiser on the lost device, a nearby opted-in finder with scanning permitted, relay location permission/consent, and eventual internet access by the finder. Every stage can be delayed, denied or unavailable.

## Current implementation status

Current Android and iOS Bluetooth components only report permission/radio readiness. They do not scan, advertise, identify participants or submit sightings. The backend has no authenticated offline sighting endpoint or deduplication/replay defense. No end-to-end or two-device prototype is implemented, and there are no reliability/battery measurements. The UI must report this capability unavailable.

Before implementation, define and independently review rotating unlinkable identifiers, enrollment/key rotation, owner-only decryption, reporter authentication, replay windows, deduplication, stale epoch rejection, relay opt-in/location consent, retention, rate limits and abuse reporting. Use established cryptographic libraries and a documented protocol; do not make an ad hoc cipher or transmit stable IDs, IMEI, phone, email or user ID in BLE payloads.

Requested 5s, 10s, 20s, 60s and adaptive intervals are target preferences only. Android and iOS schedule Bluetooth work according to OS, lifecycle, radio and battery policies; exact cadence cannot be promised. Permission denial, powered-off Bluetooth, force-stop, background suspension, network outage and withdrawal all have explicit no-finding states. BLE cannot operate when the target is switched off and does not survive app removal/factory reset.

See [BLE protocol design](BLE_MESH.md), [BLE test plan](../testing/BLE_TESTS.md), [platform feasibility](../architecture/PLATFORM_FEASIBILITY.md), and TB-022-TB-024 in [requirements](../../REQUIREMENTS.md).

## RIE Phase 8 research status

The source audit confirms the Android app has no BLE scanner/advertiser calls; the iOS `BluetoothService` only reads Core Bluetooth readiness. A database `offline_sightings` model exists, but no authenticated sighting upload endpoint, cryptographic matching protocol, or replay/deduplication service was found. Treat the feature as **not implemented and research only**. The research package is [feasibility](../recovery-intelligence/OFFLINE_FEASIBILITY.md), [threat model](../recovery-intelligence/OFFLINE_THREAT_MODEL.md), [prototype plan](../recovery-intelligence/OFFLINE_PROTOTYPE_PLAN.md), and [test criteria](../recovery-intelligence/OFFLINE_TEST_CRITERIA.md). Those proposed criteria are not measured results and do not authorize production enablement.
