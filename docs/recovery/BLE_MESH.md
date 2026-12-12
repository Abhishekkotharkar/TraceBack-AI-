# BLE opportunistic finding protocol

The product request calls this a mesh, but the intended topology is opportunistic advertiser/finder reporting, not Bluetooth Mesh standard routing or guaranteed multihop forwarding. A lost device may broadcast only short-lived discovery material. Nearby participating phones may observe it and later upload an encrypted sighting if they have internet. No product behavior is enabled today.

## Security gates before coding the relay

A reviewed protocol must specify: authenticated device-key registration; owner-held decryption material; unlinkable rotating advertisements; rotation epoch and clock-skew handling; relay authentication and explicit opt-in; location purpose consent and accuracy; bounded ciphertext size; replay window; unique sighting identifiers/deduplication; ownership-epoch and key-revocation checks; retention; quotas; fraudulent-report scoring without treating a report as proof; and anti-stalking reporting/disable flows. Review linkability under repeated observations, malicious owner/finder behavior, relay collusion, key loss and ownership transfer.

Use an established reviewed cryptographic implementation such as a vetted HPKE/AEAD library after platform availability and protocol review. Do not design a new cipher, publish a stable public device ID, or put user identifiers, phone, email or IMEI in advertisements. Server relays must not receive plaintext coordinates or owner decryption keys.

## Platform boundaries

Android advertises/scans only with runtime permissions and supported BLE hardware; background scheduling is best effort and can be throttled or stopped. iOS Core Bluetooth background behavior is governed by declared modes and OS coalescing/state restoration; a foreground demo does not establish background availability. Never misuse location, audio, accessibility or push modes to keep a process alive. Target intervals (5/10/20/60 seconds/adaptive) are not OS guarantees.

The current platform adapters only inspect authorization/radio state. There is no advertisement, scan, key-registration or sighting relay implementation. No physical-device latency, missed sightings or battery numbers are available. A device with Bluetooth off, power off, deleted app, reset, denied participation or no nearby finders cannot be located by this design.

See [offline recovery](OFFLINE_RECOVERY.md), [rotating identifiers](ROTATING_IDENTIFIERS.md), [anti-stalking](../security/ANTI_STALKING.md), and [BLE tests](../testing/BLE_TESTS.md).

The RIE Phase 8 research package is design-only: [platform feasibility](../recovery-intelligence/OFFLINE_FEASIBILITY.md), [threat model](../recovery-intelligence/OFFLINE_THREAT_MODEL.md), [prototype plan](../recovery-intelligence/OFFLINE_PROTOTYPE_PLAN.md), and [measurable test criteria](../recovery-intelligence/OFFLINE_TEST_CRITERIA.md). No production feature flag or BLE implementation was added.
