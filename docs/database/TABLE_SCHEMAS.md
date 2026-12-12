# Conceptual table schemas

Types and constraints below guide migrations; this is not executable SQL.

| Table | Key fields | Constraints / purpose |
| --- | --- | --- |
| users | id UUID PK, status, created_at | Stable account ID, no phone as PK |
| auth_identities | id, user_id FK, provider, subject_digest, encrypted_contact | Unique active provider subject; verified link history |
| sessions | id, user_id FK, family_id, refresh_digest, expires_at, revoked_at | Rotation/reuse tracking |
| otp_challenges | id, purpose, destination_digest, code_verifier, attempts, expires_at, consumed_at | Atomic consumption and attempt count |
| devices | id UUID PK, active_epoch_id, label, version | Permanent registry identity |
| ownership_epochs | id, device_id FK, owner_id FK, started_at, ended_at | One open epoch/device via partial unique index |
| installations | id, epoch_id FK, public_key, status, capabilities | Key-bound installation; revoked after transfer |
| consents | id, user_id, installation_id nullable, purpose, version, granted_at, revoked_at | Purpose history; no implicit bundled grants |
| location_reports | event_id UUID, installation_id, epoch_id, position geography(Point,4326), observed_at, received_at, accuracy_m | Unique event/installation; epoch binding; bounds checks |
| commands | id, epoch_id, installation_id, kind, version, status, expires_at | Allowed state transitions; no expired execution |
| grants | id, epoch_id, grantee_id, actions, expires_at, revoked_at | Explicit scoped delegation |
| transfers | id, device_id, from_epoch_id, buyer_id, state, expected_version, expires_at | One pending transfer/device; atomic accept |
| passport_evidence | id, device_id, evidence_type, encrypted_reference, confidence, reviewed_at | No legal-title inference |
| verification_tokens | digest PK, epoch_id, scope, expires_at, used_at | Single-use merchant scope |
| tenants / memberships | id / tenant_id+user_id, role | Tenant-scoped roles |
| enrollments | id, tenant_id, device_id, provider_ref, mode, verified_at, released_at | Legitimate managed-device evidence |
| ble_sightings | id, lookup_token, ciphertext, received_at, expires_at | Gated protocol; no plaintext position |
| outbox | id, event_type, aggregate_id, version, payload, state, next_attempt_at | Durable idempotent jobs |
| audit_events | id, actor_ref, action, resource_ref, reason, occurred_at | Redacted protected append path |
| abuse_cases / access_approvals | id, scope, reason, approver, expires_at | Restricted evidence and independent approval |
| deletion_jobs / tombstones | id, subject_ref, state, effective_at, restore_replay_until | Minimal deletion/revocation replay state |

## Implemented Phase 11 tables

| Table | Key fields | Constraints / purpose |
| --- | --- | --- |
| `hardware_identifiers` | device_id, kind, masked value, encrypted value, keyed `value_hash`, source | Per-device IMEI dedupe by keyed hash; full values never returned by API |
| `mfa_factors` | user_id, encrypted TOTP secret, enrollment expiry, confirmation and last accepted counter | One factor/account; enrollment expiry and replay rejection |
| `ownership_transfers` | device, seller, optional buyer, target-phone hash, invitation hash, possession challenge, method, state and expiry | One winner; pending flows expire/cancel; raw QR secret is not persisted |
| `ownership_disputes` | device, reporter, encrypted reason/resolution, state, reviewer and timestamps | Open dispute blocks transfer; admin review is MFA-protected |
| `retailer_accounts` | user_id, business name, pending/verified/rejected state, review time | Manual internal approval; no external registry result |
| `retailer_verification_tokens` | device, owner epoch, hashed token, expiry, consumed_at | Owner-authorized, single-use and invalid after ownership changes |
| `ownership_evidence` | device, owner epoch, document type, encrypted statement/review metadata, reviewer and state | Human original-document inspection attestation; no binary document storage |

## Phase 12 tables

| Table | Key fields | Constraints / purpose |
| --- | --- | --- |
| `trusted_contact_grants` | owner, contact account, rescue scope, invited/accepted/revoked status, expiry | Unique owner/contact pair; explicit recipient acceptance and owner revocation |
| `emergency_rescue_shares` | owner, contact, device, contact grant, ownership epoch, encrypted snapshot, expiry and revocation | Recipient and owner isolation; readable only while grant/current epoch/expiry allow |
| `protection_preferences` | owner, device, ownership epoch, separation/travel flags, battery threshold | Unique owner/device; resets across epoch change; safe-zone geometry is stored separately under the current owner/epoch |

## RIE Phase 5 geofencing tables

| Table | Key fields | Constraints / purpose |
| --- | --- | --- |
| `safe_zones` | owner, device, ownership epoch, name, PostGIS center, radius, enabled and entry/exit preferences, last definite state/time | Up to 20 current-epoch owner zones per device; radius 100–50,000 m; GiST center index. Consent withdrawal disables zones and resets state. |
| `geofence_alerts` | safe zone, source location row, owner/device/epoch, transition, distance, reported accuracy and observation/receipt times | Unique zone/location/transition; deletes with zone or source location; no coordinate field. |
| `notifications.source_event_id` | nullable unique FK to geofence alert | Optional durable in-app notification idempotency within the same transaction; does not mean push delivery succeeded. |

Composite constraints tie installation and epoch together. Sensitive text is encrypted or referenced through an access-controlled evidence store. See [relationships](RELATIONSHIPS.md), [indexing](INDEXING.md), and [migrations](MIGRATIONS.md).
