# BLE test plan

Create a physical-device matrix for all advertiser/scanner platform pairs and foreground/background/terminated states. Record payload visibility, rotation behavior, discovery latency distribution, missed observations, RSSI variability, and incremental battery use.

Test permission withdrawal, Bluetooth off, crowded radio environments, clock skew, replay, copied advertisements, malicious high-volume uploads, and transfer key rotation. A former owner must not derive future discovery material or receive new-epoch sightings.

Review metadata linkability and unwanted-tracking mitigations with independent specialists. Simulators and a single foreground demo do not establish a deployable network.

RIE Phase 8 produces research evidence and proposed thresholds only. It is separate from master Phase 08 (online recovery). Any implementation/pilot remains blocked until the protocol, policy and independent anti-stalking reviews pass. Proposed measurement protocols and thresholds are in [RIE offline test criteria](../recovery-intelligence/OFFLINE_TEST_CRITERIA.md); they are not measured results or approval to ship. See [rotating identifiers](../recovery/ROTATING_IDENTIFIERS.md), [anti-stalking](../security/ANTI_STALKING.md), and [requirements](../../REQUIREMENTS.md).


## Phase 09 prototype gate

No BLE scan/advertise prototype or physical-device result is currently present. Before claiming a prototype works, use two consented Android devices and record exact model, OS/build, app version, foreground/background/locked states, battery health/level, radio and permission state, distance/environment, trial count, scan/advertise requested interval and observed times. Measure latency distribution, missed detections, false reports, upload delay, duplicate/replay rejection and battery drain against a radio-off baseline. Repeat after network loss/reconnect, process death/restart, permission withdrawal, low battery and ownership/key epoch rotation.

Repeat supported Core Bluetooth cases separately on iOS; Android behavior does not establish iOS behavior. Record OS coalescing/throttling and supported background modes. Include unwanted-tracking scenarios: following a person, repeated proximity observations, tracker owner abuse, finder reporting abuse, opt-out/disable, unknown identifier alerts and abuse reporting. No exact interval, power-off/reset finding, field success rate, or coverage guarantee may be inferred from a lab run.
