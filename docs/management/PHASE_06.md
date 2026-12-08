# Phase 06 - Native iOS application

**Status:** In progress; SwiftUI source, platform adapters and test sources are delivered; required service capabilities and native verification remain open. No Xcode build or iOS test result is claimed on the Windows workspace.
**Accountable role:** iOS engineering.
**Entry dependencies:** Existing authentication/device API contracts, design system and a macOS/Xcode signing environment for native verification. Earlier backend and security phases remain partial.
**Requirement coverage:** TB-001-TB-012, TB-017, TB-019, TB-020, TB-032, TB-033, TB-034, TB-036, TB-038, TB-041, TB-044; acceptance remains defined in [REQUIREMENTS.md](../../REQUIREMENTS.md).

## Tasks and deliverables

| Task | Work | Reviewable output |
| --- | --- | --- |
| P06-01 | Create SwiftUI application target, design components and owner navigation | iOS 17 application specification, semantic blue/teal theme, accessible screens and app shell |
| P06-02 | Integrate OTP, account recovery and secure sessions | Real API contracts, Keychain session protection, refresh/logout handling and honest provider availability |
| P06-03 | Integrate device enrollment, restore and passport | Per-installation P-256 challenge proof and owner-scoped device/passport requests |
| P06-04 | Implement permissions and platform adapters | Core Location one-shot foreground observation, Core Bluetooth capability status and APNs registration hooks |
| P06-05 | Implement recovery and account screens with capability states | Location/history, Lost Mode, emergency, contacts, transfer, notifications, cases and security views |
| P06-06 | Add Swift unit/UI tests and document Apple build procedure | Test source, XcodeGen specification, exact simulator/device commands and unverified-platform disclosure |

## Supported source scope and limits

SwiftUI screens connect to existing OTP, recovery-code, session, device, consent and passport endpoints. Google sign-in requires native client configuration and a linked backend identity; Apple login lacks a verification endpoint. Both provider paths must remain unavailable until those prerequisites exist. Core Location is foreground-only and user initiated. Location observations are local evidence with accuracy and observation time; they are not server-tracked device locations.

Location ingestion/history, Lost Mode, remote commands, trusted-contact sharing, emergency snapshots, ownership-transfer transactions, recovery-case management and push-token registration/delivery are missing from the current backend. Their native screens communicate unavailability. APNs registration success does not prove server registration or notification delivery. Core Bluetooth capability handling does not enable finding, scanning or advertising. No location/Bluetooth background mode or always-running behavior is enabled without a supported feature.

No IMEI private API, hidden tracking, factory-reset persistence or unauthorized system restriction is implemented. Device and location permissions can be denied without blocking passport/account access.

## Deferred earlier scope

These previous P06 tasks were deferred during the iOS phase. D06-02 through D06-05 are now assigned to Phase 11 under [canonical requirements](../../REQUIREMENTS.md); this historical phase record does not authorize unrelated portal work. D06-01 and D06-06 remain deferred and unassigned.

| Deferred task | Preserved work | Requirements |
| --- | --- | --- |
| D06-01 (formerly P06-01) | Operator roles, MFA and scoped case workflows | TB-015, TB-033 |
| D06-02 (formerly P06-02) | Merchant onboarding and seller-token verification — assigned Phase 11 | TB-016 |
| D06-03 (formerly P06-03) | Atomic two-party server ownership transfer — assigned Phase 11 | TB-017 |
| D06-04 (formerly P06-04) | Disputes, registry locks and evidence review — assigned Phase 11 | TB-018, TB-045 |
| D06-05 (formerly P06-05) | Transfer race, queued-event and old-owner revocation validation — assigned Phase 11 | TB-017, TB-044 |
| D06-06 (formerly P06-06) | Authenticated user recovery website | TB-014 |

## Exit gate

Source delivery can be reviewed on Windows, but the phase remains open until native build/test evidence and the missing required server capabilities are resolved. On macOS generate the Xcode project and run the unit/UI suites, then exercise permission denial, Keychain lifecycle, real device enrollment, approximate location, app suspension and APNs on a signed device. A text or syntax check does not establish an iOS build or test pass.

## Verification evidence

On 2026-12-01 the Windows workspace had no Swift compiler, macOS SDK or Xcode runtime. The XcodeGen YAML and property-list syntax parsed successfully; this is configuration validation only. No iOS build, unit suite or UI suite has been executed here. Exact commands and acceptance scenarios are in [iOS tests](../testing/IOS_TESTS.md) and [iOS app setup](../../apps/ios/README.md). `python scripts/verify_docs.py` passed on 2026-12-01 (179 Markdown files, 824 relative links); this documentation check runs no product tests. Evidence is also recorded in [status](../../STATUS.md).

See [iOS architecture](../mobile/IOS_ARCHITECTURE.md), [task backlog](TASK_BACKLOG.md), [master plan](MASTER_PLAN.md), and [progress tracker](PROGRESS_TRACKER.md).
