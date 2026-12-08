# API endpoint inventory

The full product inventory below remains a proposal where explicitly listed as pending. The source in `backend/app/main.py` is authoritative for the currently implemented routes; every resource route requires TB-032 authorization.

## Implemented development routes used by native clients

| Method / path | Client use / boundary |
| --- | --- |
| POST /api/v1/auth/otp/challenges; POST /api/v1/auth/otp/verify | Phone OTP account entry; code is returned only by development-mode backend, not production SMS |
| POST /api/v1/auth/phone-link/challenges; POST /api/v1/auth/phone-link/verify | Authenticated account phone linking; requires recent authentication or fresh MFA, binds the challenge to the requesting account, and is disabled outside development until an OTP delivery provider is configured |
| POST /api/v1/auth/phone-link/challenges; POST /api/v1/auth/phone-link/verify | Authenticated account phone linking; requires recent authentication or fresh MFA, binds the challenge to the requesting account, and is disabled outside development until an OTP delivery provider is configured |
| PUT /api/v1/auth/profile | Authenticated, phone-verified profile completion; validates name/email/password and hashes password with Argon2id |
| POST /api/v1/auth/recovery | Existing phone plus previously issued recovery code |
| POST /api/v1/auth/recovery-codes | Authenticated, rate-limited issue with fresh MFA or account authentication within five minutes; code shown once |
| GET /api/v1/auth/security-status | Authenticated account security summary (MFA enabled and unused recovery-code count); independent of device enrollment |
| POST /api/v1/auth/refresh; POST /api/v1/auth/logout; POST /api/v1/auth/logout-all | Rotating sessions and revocation |
| POST /api/v1/devices; POST /api/v1/devices/{id}/installations; POST /api/v1/installations/prove | Authenticated enrollment/owner restore and signed challenge proof |
| GET /api/v1/devices; GET /api/v1/devices/{id}/passport | Owner-scoped account device/passport data |
| POST /api/v1/installations/{id}/consents | Purpose-specific consent for an active authorized installation |

The backend also contains email registration/password login, dispute intake, manual IMEI, and a conditional `/api/v1/auth/google` route. Native iOS Google client/link setup is absent; Apple identity verification is absent. iOS does not treat those provider options as working login.

## Proposed remaining product inventory

The following table describes desired contracts, not proof of implementation. Location ingestion/read/history, Lost Mode, commands, transfers, grants/contacts, emergency snapshots, recovery cases, and push-token registration/delivery remain unavailable to iOS. Client views must not fabricate receipts, delivery, tracking or state changes.

| Method / path | Principal | Result / requirement |
| --- | --- | --- |
| POST /auth/otp/challenges | Anonymous, rate limited | Generic challenge reference; TB-001 |
| POST /auth/otp/verify | Challenge holder | Session or restricted recovery; TB-001, TB-043 |
| POST /auth/refresh; POST /auth/logout | Session | Rotation/revocation; TB-003 |
| POST /auth/recovery; POST /auth/providers/google/link | Enrolled factor / recent owner | Recovery/linking; TB-002, TB-003 |
| PATCH /me/phone; GET /me/sessions | Recent owner / owner | Verified change/session review; TB-043 |
| DELETE /me; POST /me/consents | Owner | Deletion/consent changes; TB-007, TB-035 |
| POST /devices; POST /devices/{id}/installations | Owner + installation proof | Registry/enrollment; TB-005, TB-006 |
| GET /devices; GET /devices/{id}/passport | Owner or explicit scope | Device/passport view; TB-009, TB-014 |
| POST /devices/{id}/locations | Active installation | Durable receipt; TB-010, TB-044 |
| GET /devices/{id}/locations/latest | Owner / scoped helper | Authorized latest evidence; TB-010 |
| PUT /devices/{id}/lost-mode | Owner / scoped helper | Versioned lost state; TB-011 |
| POST /devices/{id}/commands | Owner / scoped helper | 202 command ID; TB-012 |
| GET /devices/{id}/commands; POST /commands/{id}/ack | Active installation | Poll and signed acknowledgement; TB-044 |
| POST /devices/{id}/transfers; POST /transfers/{id}/accept | Seller / buyer | Atomic transfer; TB-017 |
| POST /devices/{id}/grants; DELETE /grants/{id} | Owner | Scoped sharing/revocation; TB-019 |
| POST /assistance-snapshots | Owner | Expiring selected-contact snapshot; TB-020 |
| POST /verification-tokens; POST /retailer/verifications | Seller / verified merchant | Single-use minimal status; TB-016 |
| GET /admin/cases; POST /admin/approvals | Scoped operator | Reasoned/audited support; TB-015 |
| POST /finding/sightings; POST /finding/queries | Opted-in installation / owner | Gated ciphertext protocol; TB-024 |
| GET /enterprise/enrollments/{id} | Tenant-scoped operator | Verified enrollment state; TB-030 |
| GET /health/live; GET /health/ready | Restricted infrastructure | Process/readiness status |

BLE and enterprise routes remain feature-disabled until their gates pass. See [specification](API_SPECIFICATION.md) and [authorization](API_AUTHORIZATION.md).


## Online recovery endpoints (Phase 08)

| Method | Route | Authorization | Behavior |
| --- | --- | --- | --- |
| POST | `/api/v1/devices/{device_id}/locations` | Current owner session, active installation/key, epoch and location consent; signed report | Ingests PostGIS observation and battery/network telemetry; bounded time/ranges and rate limit |
| GET | `/api/v1/devices/{device_id}/locations` | Current owner only | Returns retained history, source, accuracy, observed/received times and server freshness |
| PUT | `/api/v1/devices/{device_id}/lost-mode` | Current owner only | Persists requested Lost Mode state; reports unacknowledged until device reconciliation exists |

GPS ingest does not add remote ringing, push delivery, BLE sighting or emergency-dispatch capability.


## Reset recovery endpoints (Phase 10)

| Method | Route | Authorization | Behavior |
| --- | --- | --- | --- |
| POST | `/api/v1/devices/{device_id}/recovery-cases` | Current owner | Creates lost/stolen/reset/conflict case; narrative encrypted; Lost Mode state updated for lost/stolen; does not notify police/CEIR |
| GET | `/api/v1/recovery-cases` | Authenticated account, owner-filtered | Lists only the caller's cases |
| PATCH | `/api/v1/recovery-cases/{case_id}` | Current owner of the device | Updates case state; recovered status clears Lost Mode only when no other active lost case exists |
| GET | `/api/v1/devices/{device_id}/ownership-history` | Current owner | Returns current epoch and transfer count only; no prior owner identity or dates |
| GET | `/api/v1/devices/{device_id}/evidence-export` | Current owner | Bounded current epoch locations, Passport evidence and masked IMEI; excludes later-owner data |

Enterprise reset enrollment APIs are not available; integrations are blocked pending authorized tenants, credentials, and eligible managed test devices.


## IMEI and ownership lifecycle endpoints (Phase 11)

| Method | Route | Authorization | Behavior |
| --- | --- | --- | --- |
| POST | `/api/v1/auth/mfa/totp/enroll` | Authenticated account | Creates an encrypted TOTP enrollment secret; secret shown once |
| POST | `/api/v1/auth/mfa/totp/confirm` | Authenticated account, rate limited | Confirms TOTP; rejects used time-step counters and establishes five-minute MFA freshness |
| POST | `/api/v1/auth/mfa/totp/verify` | Authenticated account with enrolled TOTP | Establishes five-minute step-up freshness; rejects replayed counters |
| GET | `/api/v1/auth/security-status` | Authenticated account; rate limited | Returns MFA and recovery-code readiness without requiring a selected device |
| POST / GET | `/api/v1/devices/{device_id}/identifiers/imei` | Current owner; verified phone and recent MFA to add | Multiple valid owner-submitted IMEIs, encrypted at rest and keyed-hashed for match; only masked values returned |
| POST / GET | `/api/v1/devices/{device_id}/ownership-evidence` | Current owner; recent MFA to submit | Encrypted statement intake and status; no document binary upload |
| GET | `/api/v1/admin/ownership-evidence` | Admin role + recent MFA | Pending human-review queue |
| GET | `/api/v1/admin/ownership-evidence/{evidence_id}` | Admin role + recent MFA | Audited read of decrypted owner statement |
| POST | `/api/v1/admin/ownership-evidence/{evidence_id}/review` | Admin role + recent MFA | Records original-document inspection assertion and encrypted review metadata; does not prove legal title |
| POST | `/api/v1/devices/{device_id}/transfers` | Current owner, verified phone, recent MFA | Issues one-time buyer-phone-bound QR invitation, expires in 24 hours |
| POST | `/api/v1/ownership-transfers/accept` | Buyer account with matching verified phone | Accepts token once and returns device possession challenge |
| POST | `/api/v1/ownership-transfers/complete` | Seller with recent MFA + active device key proof | Atomically advances ownership epoch and revokes previous installation keys |
| POST | `/api/v1/devices/{device_id}/transfers/{transfer_id}/cancel` | Current seller + recent MFA | Cancels uncompleted invitation |
| GET | `/api/v1/ownership-transfers/{transfer_id}/receipt` | Seller or buyer on completed transfer | Redacted receipt with no counterparty identity |
| POST | `/api/v1/retailer/accounts` | Authenticated account | Applies for retailer status; account remains pending |
| GET | `/api/v1/retailer/account` | Authenticated account | Returns own application status only |
| GET | `/api/v1/admin/retailers/pending` | Admin role + recent MFA | Lists pending business names for manual review |
| PUT | `/api/v1/admin/retailers/{retailer_user_id}/verification` | Admin role + recent MFA | Records internal manual retailer-review decision; no business-registry integration |
| POST | `/api/v1/devices/{device_id}/retailer-verification-tokens` | Current owner + recent MFA | Issues one-use, 10-minute token tied to owner epoch |
| POST | `/api/v1/retailer/device-checks` | Manually verified retailer account | One authorized IMEI match and minimal status; no identity/location and no clean-title claim |
| GET / POST | `/api/v1/admin/ownership-disputes` and `/{dispute_id}/resolve` | Admin role + recent MFA | Audited dispute review; reason and resolution encrypted at rest |

API write/read rate limits use the configured Redis service and fail closed when unavailable. In tests, point `TRACEBACK_REDIS_URL` at the Compose Redis service. Existing iOS/web/retailer clients do not yet expose every endpoint as a production-ready flow; API support alone is not client integration.

## Smart security and emergency rescue (Phase 12)

| Method | Route | Authorization | Behavior |
| --- | --- | --- | --- |
| POST / GET | `/api/v1/trusted-contacts` | Authenticated owner; recent authentication or fresh MFA for invite | Invite an existing TraceBack account by opaque UUID, list own grants; expiry is at most 30 days |
| GET | `/api/v1/trusted-contacts/invitations` | Authenticated recipient | Lists pending invitation IDs and opaque inviter IDs without phone/email disclosure |
| POST | `/api/v1/trusted-contacts/{contact_id}/accept` | Invited recipient | Accepts rescue-only grant before expiry |
| DELETE | `/api/v1/trusted-contacts/{contact_id}` | Grant owner; step-up authentication | Revokes grant and outstanding shares |
| POST | `/api/v1/emergency-rescues` | Current device owner; current epoch; selected accepted grants; step-up authentication | Creates optional recovery case/Lost Mode request and one-hour encrypted snapshots; location only with explicit selection and active location permission/consent |
| GET | `/api/v1/emergency-rescues/inbox` | Accepted contact | Lists shares while grant, owner epoch and expiry remain valid |
| GET / DELETE | `/api/v1/emergency-rescues/{rescue_id}` | Recipient to read; original owner to revoke | Audited contact read or immediate revocation; transferred, revoked and expired shares are unavailable |
| GET | `/api/v1/devices/{device_id}/protection-health` | Current owner and active epoch | Returns server-known consent, MFA, backup-code count and last sync; OS permission/restriction state is explicitly unknown absent client report |
| GET / PUT | `/api/v1/devices/{device_id}/protection-preferences` | Current owner and active epoch | Stores travel/separation preference and battery threshold; safe-zone geometry is not uploaded and separation does not activate BLE |

In-app notification rows are queued; push delivery and emergency dispatch are not configured. See [Emergency Rescue](../recovery/EMERGENCY_RESCUE.md), [authorization](../security/AUTHORIZATION.md), and TB-020/TB-026/TB-027/TB-047 in [requirements](../../REQUIREMENTS.md).

## Email/password test registration

`POST /api/v1/auth/register/email` accepts name, phone, email and password. Phone is stored as unverified contact data via migration 0007, never as a verified credential. `POST /api/v1/auth/login` authenticates email/password. Android Register and Log in now call these endpoints without OTP. Docker migration 0007 and a real account/database regression test passed on 2026-12-02. USB development uses loopback port 8001 through ADB reverse.
