# Offline recovery threat model (RIE Phase 8)

**Classification:** Research only; no beacon protocol or relay is implemented. This is a pre-prototype threat inventory, not a completed security review.

## Security and privacy goals

- Only an enrolled target owner with current ownership and valid consent can access that target’s recovered sightings.
- Helpers choose whether to scan and whether to share their approximate location. Either consent can be withdrawn.
- Radio payloads and logs never contain permanent device/account IDs, phone, email, IMEI, contact names, or precise coordinates.
- A report is evidence that a helper app claims to have observed a beacon at a time and approximate place; it is not verified target GPS or proof of theft/person identity.
- Ownership transfer and key revocation prevent the previous owner from resolving future sightings.
- Opt-out stops further participation and purges unsent local relay data where technically possible.

## Assets

| Asset | Sensitivity / required handling |
| --- | --- |
| Owner identity and device-to-account mapping | Keep out of advertisements and helper responses; current-owner and ownership-epoch checks on all reads. |
| Rotating target discovery material and key schedule | Secret, bounded to a short validity window, protected by platform key storage; rotate/revoke on transfer or compromise. Exact design is unresolved. |
| Helper sighting time, coarse location and RSSI | Sensitive movement metadata; encrypt for owner access, minimize precision/retention, do not expose helper identity/history to owner. |
| Consent, enrollment and ownership epoch | Authoritative server state. A stale cache or queued event must not override revocation or transfer. |
| Offline event queue | Encrypt locally, bound size/age, deduplicate on retry and purge on opt-out, logout, transfer or key revocation. |
| Abuse and audit records | Minimize content; redact payloads and precise location from operational logs. Restrict access and define retention. |

## Adversaries and abuse cases

| Threat | Example | Required mitigation / test |
| --- | --- | --- |
| Passive observer and linkability | Records packet identifiers over time and correlates rotations by timing/RSSI/location. | Independent correlation analysis; short rotation windows alone are not proof of unlinkability. No permanent identifier or owner mapping in payload. |
| Malicious owner / intimate-partner abuser | Enrolls a phone used by another person or tries to monitor a later buyer. | Visible opt-in, participant transparency and disable/report flow; explicit re-enrollment after transfer; no old-owner access after epoch change. Review stalking scenarios before any field trial. |
| Malicious helper | Uploads false coordinates, colludes with another helper, or probes identifiers to discover owners. | Encrypt event content to owner; helper sees no account/device identity; rate/size quotas, replay window, anomaly signals and clear “unverified nearby sighting” labeling. Never treat GPS or RSSI as cryptographic truth. |
| Replay or copied advertisement | Replays an observed token later or in a different region. | Short validity, authenticated event binding, one-use/deduplication IDs and server-side time/epoch/consent validation; test expired, replayed, copied and reordered events. |
| Forged location / GPS spoofing | Helper falsifies its location, emulator spoofs GPS, or provider returns a stale point. | Preserve source and accuracy; risk-score rather than assert truth; reject malformed/stale/future evidence; never call a BLE sighting a verified location. |
| Sybil/flooding/poisoned reports | Automated accounts submit many fabricated sightings. | Enrollment/abuse controls, per-account/device/IP quotas, dedupe and reviewable escalation; no public map or unrestricted lookup. |
| Key compromise or stale former-owner key | A lost/reinstalled/previous-owner key resolves future tokens. | Defined key rotation and transfer epoch before coding; revoke old key material; prove negative access after transfer. Key recovery and compromise workflow remain unresolved. |
| Queue, database, log or support leak | Precise helper path or target-account mapping leaks through diagnostics or backups. | Minimize payload, encrypt at rest/in transit, access audit, short retention, deletion/tombstone and secret-free logging; inspect packet captures, queue files, DB and logs. |
| OS/permission state changes | User disables Bluetooth, permission, background execution, location or app access. | Explicit unavailable state; stop collection/upload immediately where possible; do not request unrelated permissions or bypass system controls. |

## Privacy and safety controls required before a prototype

1. Separate and revocable target-beacon opt-in, helper-scan opt-in, and helper-location-sharing opt-in. Explain battery and data use before the system permission prompt.
2. Use an independently reviewed protocol and standard cryptographic libraries. No custom cipher, home-designed key schedule, or claim of E2EE until key ownership, routing metadata, key loss, recovery and transfer are reviewed.
3. Keep service payloads minimal and random-looking. No email, phone, IMEI, cloud Device ID, Installation ID, account ID, device name, owner name, or coordinates on air.
4. Bind report authentication to enrollment, current owner epoch, consent, helper role, token validity, event ID and server receipt; fail closed when any state is stale or unavailable.
5. The helper must not learn owner identity. The owner must not learn helper identity/history. The service should not receive plaintext helper coordinates if the reviewed architecture can avoid it; any exception requires explicit review and must be documented.
6. Bounded encrypted queues and retention; immediate logical invalidation on opt-out/transfer and verified physical purge on next app execution. Document what cannot be purged from backups instantly.
7. Build visible abuse report and disable controls, safety guidance, escalation ownership and a response process before a pilot.
8. Do not assume Android/Apple unwanted-tracker alerts recognize a TraceBack payload. Test compatibility with the industry unwanted-tracker specification separately; platform alerts are an ecosystem safeguard, not a substitute for product safeguards.

## Residual risks and go/no-go

Rotating IDs can still be linked by observation, timing, radio characteristics, collusion or location metadata. A helper can submit a plausible but false location. OSs may omit, delay or suppress events. A visible opt-in does not by itself prevent coercion. These residual risks require an independent anti-stalking/privacy review and measurable physical tests before any limited pilot. Until then, BLE remains unimplemented, unavailable and production-disabled.

References: [Apple unwanted tracking alerts](https://support.apple.com/en-us/119874), [Android unknown tracker alerts](https://support.google.com/android/answer/13658562), [Apple Find My accessory program](https://developer.apple.com/find-my/), [RIE feasibility](OFFLINE_FEASIBILITY.md), [prototype gates](OFFLINE_PROTOTYPE_PLAN.md), and [test criteria](OFFLINE_TEST_CRITERIA.md).
