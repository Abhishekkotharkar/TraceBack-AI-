# Architecture decision log

Accepted means selected for this documentation baseline, not implemented or independently approved.

| ADR | Decision / status | Reason and consequence |
| --- | --- | --- |
| 001 | Modular FastAPI monolith + worker — accepted | Simpler transactions; extract only with evidence |
| 002 | Separate User, Device, Installation IDs — accepted | Avoid hardware fingerprint identity; reinstallation needs rebinding |
| 003 | Ownership epochs — accepted | Transfer revokes old authority and isolates later telemetry |
| 004 | PostgreSQL durable outbox; Redis ephemeral — accepted | Cache loss cannot erase commands or ownership |
| 005 | Separate Next.js owner/admin/retailer apps — accepted | Clear privilege and deployment boundaries |
| 006 | Server-readable online location with encryption at rest — accepted | PostGIS queries possible; no online E2EE claim |
| 007 | Owner-decryptable BLE sightings — proposed research | Minimize server visibility; protocol and key recovery unresolved |
| 008 | Consumer reset recovery is record-assisted re-enrollment — accepted | No impossible persistence promise |
| 009 | Adult-first, explicit consent, no hidden mode — accepted | Reduce stalking and guardianship ambiguity |
| 010 | Manual official CEIR handoff — accepted | No assumed private API or telecom authority |
| 011 | Exact versions, hosting, SMS, storage, SQLite encryption — open | Select and document in Phase 01 |
| 012 | Operator location access needs independent approval — accepted | Insider risk remains; audit and expiry are essential |
| 013 | Optional Google Sign-In on iOS — conditional | Review equivalent-login/store obligations before enabling |
| 014 | BLE disablement can coexist with online-only release — accepted | Failed research must not produce exaggerated launch claims |
| 015 | Ownership changes are epoch transactions with evidence grades — accepted, Phase 11 | Revoke old installation keys at commit, isolate prior-epoch location, and keep IMEI/document evidence distinct from legal title |

| 016 | Emergency assistance is recipient-consented, expiring and epoch-scoped - accepted, Phase 12 | Owner selects accepted accounts, snapshots expire within one hour, and revocation/transfer prevents future reads |
| 017 | Safe-zone geometry stays on-device and BLE separation remains disabled pending evidence - accepted, Phase 12 | Avoid syncing sensitive home/work places and unsupported background behavior |
| 018 | App PIN/biometric is a local confirmation only - accepted, Phase 12 | Use OS authentication and a standard KDF; server authorization remains independent, with no OS shutdown/reset guarantee |

For each revision, record context, alternatives, privacy effects, owner role, date, and superseding decision. [Requirements](../../REQUIREMENTS.md) remain authoritative for behavior. [Blockers](../management/BLOCKERS.md) identify unassigned decision owners.

## Phase 06 implementation decisions (2026-12-01)

- SwiftUI application with presentation, domain and network/platform adapter boundaries; XcodeGen describes native app and test targets for reproducible project generation. A generated target specification is not a compiled iOS artifact.
- Keychain session storage and explicit per-installation P-256 lifecycle reuse Phase 04 identity design; no hardware-spec matching or assumed uninstall/reset survival.
- Foreground-only Core Location and explicit Core Bluetooth capability inspection minimize privileges while their service integrations remain unavailable. No continuous background finding is declared.
- APNs registration hooks are isolated from device command execution; authenticated server delivery and owner-epoch checks are prerequisites to enable commands.
- Optional provider sign-in is unavailable until client configuration, provider verification and linking are complete. Apple credentials must be verified by the backend before account access.

See [Phase 06](../management/PHASE_06.md) for the deferred earlier server/portal scope and [iOS architecture](../mobile/IOS_ARCHITECTURE.md) for consequences.

## Temporary email/password registration for USB testing (2026-12-02)

Accepted for the requested initial account test. Use the existing email/password APIs, persist name and unverified contact phone, and keep phone verification mandatory for phone-based identity/recovery and device enrollment. Do not convert supplied phone into a verified credential. The debug APK reaches the local API over ADB reverse; release network restrictions remain HTTPS-only. Real server registration/login passed on the physical Android phone.

## Local phone location preview (2026-12-03)

An explicitly requested foreground GPS preview is independent of cloud enrollment. Keep it in a separate in-memory state, display observation time/accuracy, and never queue or upload it. This enables initial phone testing without misrepresenting unverified contact information or associating this handset with another selected device. Remote recovery continues to require verified enrollment and server authorization. Map tile requests can reveal the viewed area; disclose that in the UI.
