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
| 019 | Recovery Intelligence Engine web map uses MapLibre GL JS with server-authorized location data - accepted for RIE Phase 1; production gate open | Keep MapLibre as a rendering client, reuse the existing owner-scoped location API and PostGIS data, and never import OSIRIS's OSINT domain modules. Browser tile requests disclose the viewed map area to the configured provider; disclose this before map loading and keep account/device identifiers out of those requests. Map presentation does not establish a live tracking guarantee. |

| 020 | RIE Phase 2 uses existing normal web session and consent-gated PostGIS history - implemented 2026-12-08 | Reuse schemas; add no migration. Normal BFF forwards bearer identity from HttpOnly cookies, rotates expired access, and preserves denials/no-store. Consent withdrawal serializes with reads/uploads. UI clears unavailable reports and reports connectivity as unknown; QA fallback stays development-only. |
| 021 | RIE Phase 3 keeps observed fixes and exposes owner-controlled bounded history - implemented 2026-12-09 | Store a 1/3/7-day owner preference (seven-day maximum), paginate with a device/epoch/time B-tree, retain a PostGIS GiST index for spatial predicates, and restrict every history page to current owner/epoch/consent/installation. Playback steps only over recorded fixes. Deletion is immediate in the active database; backup expiry remains separate. |
| 023 | RIE Phase 5 uses uncertainty-aware server geofencing from consented reports - implemented in source; DB integration pending | Persist owner/current-epoch safe zones in PostGIS; evaluate only new accepted fresh signed reports. Require the full reported accuracy circle to lie inside/outside and baseline the first definite observation. Consent withdrawal disables/resets zones; event plus optional in-app notification commits atomically. No OS push or continuous-location guarantee. |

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

## ADR-022: Redis-notified, owner-authorized location refresh (2026-12-09)

**Status:** Implemented in source; database and live integration verification pending.

Location POSTs publish a minimal event to Redis only after the location transaction commits. Redis pub/sub is an at-most-best-effort hint and never the durable location store. The authenticated web client receives the hint over WSS using a one-use ticket bound to a session, current owner epoch and one device. Every delivered event and periodic socket check revalidates session, expiry, ownership, consent and active installation permission. Event frames contain no coordinates; the client fetches authoritative data through the existing owner-authorized REST BFF. Ninety-second visible-page polling repairs missed/lost pub/sub events. Reconnect uses exponential backoff.

Stable report UUIDs are covered by the installation signature and uniquely constrained per installation in PostgreSQL. The encrypted Android queue retries the same payload, allowing the API to acknowledge duplicates without duplicate telemetry. Existing foreground-service cadence remains adaptive and OS-controlled. This design does not provide remote start, offline-device commands, exact update timing or guaranteed background reporting. `0009_realtime_location_events` must be applied before updated API/mobile clients are deployed.

## ADR-024: deterministic recovery assistant with local-only optional intent classification (2026-12-10)

**Status:** Implemented in source; automated and runtime verification pending.

Recovery answers are assembled by deterministic rules from the current owner's authorized, retained server records. The optional model is Ollama on a configured private/local endpoint, gated by a separate request opt-in. It receives only the bounded question and returns an allow-listed intent; model text is never rendered as advice and cannot execute tools or commands. No cloud AI provider receives recovery data. If Ollama is disabled, unavailable or invalid, local rules continue to serve the feature. This avoids a model dependency and keeps precise coordinates out of inference requests. The owner explicitly requests incident-report creation and downloads the result; nothing is automatically submitted to authorities. No schema change is required. See TB-053 and AT-053.

## ADR-025: Offline BLE remains a separate research-only capability (2026-12-10)

**Status:** Accepted research boundary; no runtime implementation.

Treat offline BLE as a separate target-advertiser/helper-scanner experiment, not as the existing online location service or a Bluetooth Mesh network. Keep it unavailable and production-disabled until a reviewed protocol, key/ownership lifecycle, explicit role-specific consent, anti-stalking safeguards, physical-device measurements and a separate go/no-go are complete. Do not assume Android and iOS background parity or access to Find My/Find Hub crowd networks. No code, migration or feature flag is introduced by this decision. See TB-022 through TB-024, AT-022 through AT-024 and the [RIE offline research package](../recovery-intelligence/OFFLINE_FEASIBILITY.md).
