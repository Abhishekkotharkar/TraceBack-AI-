# Acceptance evidence matrix

The [canonical register](../../REQUIREMENTS.md) owns pass/fail behavior and policy values. This matrix defines how to collect evidence; it does not duplicate or weaken those criteria.

Evidence states below reflect checks currently run; all remaining release evidence is **NOT RUN**. Phase 00 documentation checks are recorded separately in [PHASE_00_REPORT.md](../management/PHASE_00_REPORT.md).

| Evidence ID | Requirement | Scenario / evidence to collect | State |
| --- | --- | --- | --- |
| AT-001 | TB-001 | Concurrent valid OTP replay, expiry, wrong attempts and enumeration comparison | Not run |
| AT-002 | TB-002 | Provider assertion tampering, nonce mismatch and email-only merge attempt | Not run |
| AT-003 | TB-003 | Refresh reuse, logout cookie deletion, prepared-code recovery, account/IP recovery-code throttling and lost-SIM negative path | Not run |
| AT-004 | TB-004 | Change verified number while preserving UUID; reject identifier-as-credential | Not run |
| AT-005 | TB-005 | Reinstall and restore cannot clone installation authority or silently bind device | Not run |
| AT-006 | TB-006 | Wrong-key, revoked-key and cross-device enrollment/ingestion attempts | Not run |
| AT-007 | TB-007 | Deny and later revoke each purpose; inspect queues and residual capability | Not run |
| AT-008 | TB-008 | Multiple IMEI Luhn cases, duplicate registration, encrypted-at-rest/keyed-match behavior and owner-only masked reads; IMEI alone cannot rebind | Not run |
| AT-009 | TB-009 | Verify passport expiry/signature and restricted fields with unknown evidence | Not run |
| AT-010 | TB-010 | Late/duplicate/coarse/future report handling and stale UI on both platforms | Not run |
| AT-011 | TB-011 | Offline Lost Mode reconciliation and desired-versus-acknowledged state | Not run |
| AT-012 | TB-012 | Duplicate/expired/unsupported ring command and local cancellation | Not run |
| AT-013 | TB-013 | Queue capacity, expiry, reconnect, logout and transfer purge | Not run |
| AT-014 | TB-014 | Direct URL/API access by second owner and usable no-map state | Not run |
| AT-015 | TB-015 | Operator without approval, self-approval, expired approval and audited read | Not run |
| AT-016 | TB-016 | Pending retailer denial; manual verification; owner/epoch-bound 10-minute token; one-use check; wrong IMEI; no owner PII/location or clean-title claim | Not run |
| AT-017 | TB-017 | Seller MFA freshness/replay, buyer phone mismatch, expiry/replay, bad possession signature, atomic epoch advance, old-key revocation, stale report denial and concurrent accept | Not run |
| AT-018 | TB-018 | Lost/open-dispute transfer block, retailer escalation, MFA-protected review/resolution, no private data disclosure or hardware lock | Not run |
| AT-019 | TB-019 | Helper expiry/revocation while socket and queued command are active | Not run |
| AT-020 | TB-020 | Chosen-contact snapshot expiry and failed delivery without dispatch claim | Not run |
| AT-021 | TB-021 | Official handoff/checklist review and absence of unapproved API calls | Not run |
| AT-022 | TB-022 | Research package plus physical advertiser/scanner matrix by platform pair, role and lifecycle state. Measure p50/p95 detection latency, misses, range/environment, upload delay and paired target/helper battery delta; record unsupported cells rather than implying parity. Proposed sample counts and numeric gates are in [offline test criteria](../recovery-intelligence/OFFLINE_TEST_CRITERIA.md) and require approval in the canonical register before execution. | Not run; research criteria documented, no physical prototype or measurements |
| AT-023 | TB-023 | Independent protocol/key-lifecycle review; replay, expiry, wrong-owner, old-epoch and revoked-key rejection; packet/log identity and coordinate review; linkability analysis and future-key exclusion after transfer. Proposed negative-case counts are in [offline test criteria](../recovery-intelligence/OFFLINE_TEST_CRITERIA.md) and require canonical approval before execution. | Not run; threat model documented, no protocol or packet implementation exists |
| AT-024 | TB-024 | Finder opt-out and queue purge; invalid/duplicate report rejection; separate helper-location consent; owner-only sighting access without finder identity/history exposure; scripted stalking and false-alert review. Proposed sample counts are in [offline test criteria](../recovery-intelligence/OFFLINE_TEST_CRITERIA.md) and require canonical approval before execution. | Not run; criteria documented, no endpoint, protocol or physical prototype exists |
| AT-025 | TB-025 | RSSI instability, absent signal and no fabricated distance/direction | Not run |
| AT-026 | TB-026 | Low-battery attempt interrupted by power loss and repeated threshold crossing | Not run |
| AT-027 | TB-027 | Controlled separations versus radio loss; false-alert and missed-event measurements | Not run |
| AT-028 | TB-028 | Missing inputs, zone changes, explanation and automation-disable behavior | Not run |
| AT-029 | TB-029 | Consumer reset stops old telemetry; re-enrollment requires fresh proof | Not run |
| AT-030 | TB-030 | Each eligible managed mode, tenant substitution and release-from-management | Not run |
| AT-031 | TB-031 | Consumer build has no tower-tracking path; integration gate audit | Not run |
| AT-032 | TB-032 | Full principal/resource/tenant/epoch denial matrix across HTTP/jobs/sockets | Not run |
| AT-033 | TB-033 | Sensitive-canary log scan and privileged event audit completeness | Not run |
| AT-034 | TB-034 | Hidden enrollment attempt, former-owner abuse and participation withdrawal | Not run |
| AT-035 | TB-035 | Delete, offline reconnect and restore old backup with tombstone replay | Not run |
| AT-036 | TB-036 | Key rotation, protected storage and accurate online-versus-BLE encryption claims | Not run |
| AT-037 | TB-037 | Database/Redis/provider failure plus timed backup restore and rollback drill | Not run |
| AT-038 | TB-038 | Keyboard/screen-reader/text scaling/contrast plus English/Hindi critical flows | Not run |
| AT-039 | TB-039 | Canonical sustained-load profile with durable writes and redacted metrics | Not run |
| AT-040 | TB-040 | Clean build, dependency/secret checks, SBOM and migration recovery evidence | Not run |
| AT-041 | TB-041 | Capability/marketing/store/legal claims reviewed against actual platform evidence | Not run |
| AT-042 | TB-042 | Tile request and analytics inspection plus authorized map/text equivalence | Not run |
| AT-043 | TB-043 | Recycled-number claimant and unauthorized number replacement cannot inherit devices | Not run |
| AT-044 | TB-044 | Tampered body, nonce replay, stale epoch/version and expired command signatures | Not run |
| AT-045 | TB-045 | Self-declared to human document-reviewed evidence transition, evidence isolation at transfer, HMAC match cannot establish title or identify a person | Not run |
| AT-046 | TB-046 | Adult enrollment boundary and attempted covert guardian/partner monitoring | Not run |
| AT-047 | TB-047 | Unknown/stale client permission and battery state, backup-code setup, sync freshness, Travel Guard, app lock and sensitive-action confirmation | Not run |
| AT-048 | TB-048 | Owner API point only, no fabricated production coordinates, accurate stale/last-seen and accuracy display, provider disclosure before tile request, attribution, no coordinates/device IDs in tile URLs | Not run |
| AT-049 | TB-049 | Current owner/epoch/consent history access, range bounds, cursor pagination without gaps/duplicates, accuracy and timestamps, recorded-fix-only playback, retention reduction, owner deletion, non-owner denial and audit events | Partial: 18 mocked web E2E cases reported pass and 3 backend unit tests passed; PostgreSQL/PostGIS authorization, retention/deletion integration and migration not run because Docker was unavailable |
| AT-050 | TB-050 | WebSocket ticket origin/session/expiry checks, owner-only subscription, no coordinates in event frames, Redis reconnect and lost-event polling, offline stable-ID retry deduplication, live consent/session/ownership revalidation, rate-limit behavior, Android permission/background/battery restrictions | Partial: focused backend unit suite passed 14 tests including expired-ticket rejection; 19 mocked web E2E cases reported passing, but runner shutdown was not clean. PostgreSQL/Redis migration and active socket tests NOT RUN because Docker was unavailable; physical-device checks NOT RUN |
| AT-051 | TB-051 | Zone CRUD ownership/epoch, consent and active installation checks; entry/exit threshold with GPS uncertainty; stale/future/out-of-order/duplicate suppression; preference-controlled in-app notification deduplication; revocation pause, alert history authorization and retention cascade | Partial: 9 geometry cases plus model test passed; web lint, TypeScript, build, and 7 focused Playwright BFF tests passed. PostGIS/API integration and migration 0010 are NOT RUN because Docker Desktop's Linux engine is unavailable; physical-device/push delivery checks NOT RUN |
| AT-052 | TB-052 | Current owner and fresh step-up; non-owner and old-epoch denial; unique idempotency; signed active-install pull/ack; replay/expiry rejection; delivered vs executed semantics; location consent/report coupling; push payload privacy; Android-only actions; iOS rejection; recovery-completion acknowledgement | Partial: 11 focused backend security/schema/auth-step-up tests passed. PostgreSQL/Redis endpoint integration, migration 0011, Android build/device execution, FCM/APNs delivery and web E2E remain NOT RUN; native FCM token registration is not wired, so provider wake delivery is not available from current apps. |
| AT-053 | TB-053 | Verify owner/epoch and consent/installation filtering; non-owner denial; no-location/no-consent response; stale-vs-recent, accuracy and history summaries from saved records; estimates labeled; local Ollama receives only question and is opt-in/config-gated; deterministic fallback; report requires explicit action and is not submitted; prohibited identity/CCTV/command behavior absent; rate limit, audit and no-store | Not run |
| AT-054 | TB-054 | One owner/admin sign-in; server-role-only admin navigation; non-admin and anonymous admin denial; fresh MFA for sensitive admin data; no production QA routes; isolated synthetic-only public demo; protected owner location route; responsive map-first owner view; honest last-seen/no-report states on web and Android | Partial: web lint, TypeScript, optimized build and Playwright 27/27 passed; local standalone demo returned 200 and QA routes 404; source `/location` redirects anonymous users to same-origin login in E2E. Disposable backend suite 76/76 passed through migration head; Android QA build/lint passed and QA app startup/sign-in rendered on CPH2691. Staging `/demo` remains 404 and its anonymous `/location` still returns a data-free shell; no live deployment. Phone account/MFA, OTP delivery, enrollment, live location sync, physical commands, and device offline replay remain NOT RUN. |

Each result records build/commit, platform and OS, environment, synthetic fixture, exact action, observed result, reviewer, and retained evidence. Redact identifiers and locations. Research criteria can result in no-go; that is not permission to ship an unverified capability.

Release evidence covers every enabled feature and every applicable cross-cutting requirement. Unsupported/prohibited capabilities are verified through absence and honest copy, not by attempting to bypass platform restrictions.

See [test strategy](TEST_STRATEGY.md), [phase tasks](../management/TASK_BACKLOG.md), and [definition of done](../management/DEFINITION_OF_DONE.md).
