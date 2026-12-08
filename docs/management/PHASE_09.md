# Phase 09 - Offline Bluetooth Recovery Mesh

**Status:** In progress; protocol and physical-device validation gates are open. No end-to-end BLE discovery or relay has been verified.
**Authorized scope:** Opt-in offline BLE recovery prototype. Do not begin Phase 10.
**Requirement coverage:** TB-022-TB-025, TB-034, TB-036; canonical requirements and acceptance criteria remain in [REQUIREMENTS.md](../../REQUIREMENTS.md).

## Tasks

| Task | Work | Reviewable output |
| --- | --- | --- |
| P09-01 | Select and review unlinkable rotating identifier and key registration protocol | Threat-reviewed protocol, key lifecycle, epoch revocation and replay defenses |
| P09-02 | Implement opt-in Android/iOS BLE discovery within OS limits | Foreground prototype; no stable identifier broadcast; graceful unavailable state |
| P09-03 | Add authenticated encrypted sighting relay and deduplication | Owner-decryptable reports, relay consent, replay resistance, quotas and abuse reporting |
| P09-04 | Prototype on two physical Android devices and measure | Detection latency/misses, environment, background restrictions and battery measurement |
| P09-05 | Assess iOS interoperability and anti-stalking | Supported Core Bluetooth behavior, unwanted tracking review and reporting/disable controls |

## Current evidence and constraints

Existing Android/iOS Bluetooth adapters only inspect radio readiness; they do not scan or advertise. There is no rotating-ID protocol, sighting upload endpoint, key registration path, deduplication/replay defense, or validated owner-only decryption flow. No physical Android pair is available in this workspace, so no latency, missed-sighting or battery results exist.

Do not invent a custom encryption protocol or broadcast a permanent device ID, user/account identifier, phone number, email or IMEI. Do not enable scanning or advertising until the protocol establishes unlinkability, owner-only decryption, per-epoch key revocation, replay rejection, relay-location consent, abuse limits and anti-stalking detection/report/disable controls. Requested 5/10/20/60-second and adaptive settings are preferences; OS schedulers do not guarantee those intervals.

Android BLE background work and iOS Core Bluetooth advertising/scanning are OS-controlled and differ by lifecycle. This phase must document measured behavior by OS/device and leave unsupported states explicit. BLE cannot find a powered-off phone or survive a factory reset.

## Exit gate

Close only after protocol/security review, tested authenticated key registration and encrypted sighting relay, deduplication/replay/fraud/abuse tests, two-device Android measurements, iOS compatibility evidence, battery measurements and anti-stalking review. No success rate or nationwide coverage claim is allowed before measured evidence.

## Verification evidence

On 2026-12-01, repository inspection confirmed current mobile Bluetooth adapters are permission/radio-status only and the backend has no offline sighting API. No BLE scans/advertisements were started and no physical-device measurements or protocol test results are claimed. Implemented work and open gates are recorded in [offline recovery](../recovery/OFFLINE_RECOVERY.md), [BLE design](../recovery/BLE_MESH.md), and [BLE tests](../testing/BLE_TESTS.md).
