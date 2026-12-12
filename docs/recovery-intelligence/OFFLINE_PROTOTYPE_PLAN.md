# Offline recovery prototype plan (RIE Phase 8)

**Current state:** Plan only. No BLE app code, backend endpoint, feature flag, production configuration, cryptographic protocol, or physical-device experiment was created by this research task.

## Entry criteria

No code stage begins until all are recorded:

- Source and platform matrix is reviewed for the exact Android/iOS OS versions in scope.
- Product and privacy owners approve explicit target, helper and helper-location consent language and withdrawal behavior.
- Independent security/privacy reviewers approve protocol properties, linkability analysis, key lifecycle, retention and anti-stalking protections.
- A data-flow and threat-model review resolves identifier-to-owner routing without disclosing owner identity to helpers or exposing precise helper coordinates to unnecessary systems.
- Test devices/accounts are owned or authorized, use synthetic accounts and locations, and are isolated from production data. Feature is disabled from production builds.
- Each test has an owner, pre-approved success/no-go criteria and a written rollback/removal procedure.

## Staged plan

| Stage | Work | Exit evidence | Not in scope |
| --- | --- | --- | --- |
| 0. Research gate (this delivery) | Platform/source audit, feasibility matrix, threat model, protocol questions and proposed test protocol. | Documents reviewed; current limitation and no-implementation status visible in docs/status. | Runtime code, feature flag, real identities/locations. |
| 1. Foreground radio capability lab | In a separate non-production branch/module, test BLE availability, permission prompts, foreground advertisements and scans using synthetic random tokens that carry no recoverable identity. No location or server upload. | Exact devices/OS, packet captures, detection distributions, permission-denial behavior and manual stop confirmation. | Key protocol, owner resolution, background operation, upload. |
| 2. Protocol and abuse review | Select a standard, reviewed cryptographic construction and vetted platform libraries only after independent review. Specify rotation, expiry, ownership epoch, key loss/recovery, report encryption, routing, dedupe, replay and deletion. | Signed design review, privacy review, test vectors and documented no-go findings. | Any production integration or custom cryptography. |
| 3. Android-only closed prototype | After Stage 2 approval, isolate target advertiser, helper scanner, consent UI, owner-key-bound encrypted report and bounded offline queue. Use two physically controlled Android devices and synthetic accounts. Keep build opt-in and internal. | AT-022/23/24 cases on exact devices, negative authorization results, battery measurements, abuse review and documented limitations. | Public beta, production, silent startup, background guarantee. |
| 4. iOS feasibility and interoperability | Independently evaluate each Core Bluetooth role, OS version, background mode and cross-platform pair. Add iOS code only for demonstrably supported, consented paths. | Separate iOS and cross-platform measurements; each unsupported cell remains explicitly unavailable. | Assuming Android results apply to iOS or Find My network access. |
| 5. Limited pilot decision | Re-review privacy notice/store policy/legal basis, anti-stalking findings, security assessment, support response, retention/deletion and reliability/battery evidence. | Separate written go/no-go and a new explicit authorization for any pilot. | Automatically enabling production or expanding to customer accounts. |

## Suggested code boundaries (not created)

- Android: a separately packaged `offline_recovery` feature with target and helper roles, explicit consent state, permission/capability adapter, and encrypted bounded queue. Keep it outside the existing online location service so opt-out and failure states remain auditable.
- iOS: a separate Core Bluetooth feature adapter. Keep unsupported background/pairing modes unavailable rather than silently falling back to opaque behavior.
- Backend: a future `offline_recovery` service only after protocol review, with helper authentication, current target enrollment/owner epoch, both applicable consents, replay window, quotas, dedupe, expiry, audit and owner-only reads.
- Configuration: internal non-production allowlist/feature gate with server and build checks. A client flag alone must never authorize sightings or enable the feature in production.

These are proposed boundaries, not existing folders or endpoints.

## Required stop conditions

Stop and record **no-go** if the OS does not deliver the tested role reliably, opt-out cannot stop/purge participation, protocol review finds practical linkability or owner-key failure, owner/helper identity separation fails, invalid/replayed reports are accepted, a former owner can resolve new-epoch sightings, a helper can enumerate owners, permissions are unclear, battery exceeds the approved threshold, or anti-stalking alerts/safety response are not adequate. No failed experiment should be hidden by retries or simulated results.

See [feasibility](OFFLINE_FEASIBILITY.md), [threat model](OFFLINE_THREAT_MODEL.md), and [measurable test criteria](OFFLINE_TEST_CRITERIA.md). Canonical scope remains TB-022 through TB-024; all related acceptance evidence is currently not run.
