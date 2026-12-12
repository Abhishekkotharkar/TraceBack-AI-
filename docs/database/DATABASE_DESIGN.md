# Database design

PostgreSQL is authoritative for accounts, identity bindings, consent, device records, ownership epochs, recovery cases, transfers, retailer checks, and audit. PostGIS stores authorized online-location geometry; BLE ciphertext is separate and is not geographically searchable by the server. Redis stores only replaceable rate counters and cache data.

## Phase 11 records

| Entity | Sensitive fields and purpose |
| --- | --- |
| `hardware_identifiers` | Masked IMEI, Fernet-encrypted owner value, purpose-keyed HMAC for private equality match, source. Unique `(device_id, kind, value_hash)` prevents per-device duplicate records. |
| `ownership_transfers` | Seller and buyer IDs, target buyer-phone HMAC, random invitation HMAC, possession challenge, method, state, expiry, acceptance/completion timestamps. Raw invite token is never stored. |
| `device_ownerships` | Immutable ownership epochs with one partial unique current-owner index per device. Location rows keep their source epoch. |
| `ownership_disputes` | Open/resolved state, encrypted reason and resolution, reporter/reviewer references, timestamps. Open disputes prevent transfer. |
| `retailer_accounts` | Pending/verified/rejected status and manual reviewer timestamp; no external verification claim. |
| `retailer_verification_tokens` | Device, owner, epoch, token hash, 10-minute expiry and single-use timestamp. A stale epoch invalidates it. |
| `ownership_evidence` | Owner-submitted statement, document category and review metadata encrypted at rest; records epoch and reviewer. No original document binary is stored. |
| `mfa_factors` | Encrypted TOTP seed, confirmation timestamp and last accepted counter for replay rejection. |

## Transaction invariants

1. Transfer initiation and completion lock the active `device_ownerships` row. Only an active owner may initiate. One open, unexpired transfer is allowed per device.
2. Acceptance locks a pending transfer and binds it to the account whose verified phone matches the target hash. Only one buyer can accept it.
3. Completion locks transfer and current ownership, checks MFA, buyer factor, device possession signature, Passport state and open disputes. In one database transaction it ends the source epoch, inserts the next epoch, revokes source installations/keys, resets new-owner Passport evidence to self-declared, and completes the transfer.
4. Location access always filters `ownership_epoch` to the current owner. New-owner views never include the prior epoch's coordinates, documents, seller identity, or detailed transfer dates.
5. Retailer token consumption and status lookup occur in one transaction. Check requires exact current owner and epoch, a verified retailer account, and a keyed IMEI match. Tokens are single use and never return owner or location fields.
6. Unique constraints protect IMEI-hash deduplication, one MFA factor per user, invitation/token uniqueness, and one current owner per device. Redis is not the authority for ownership or transfer state.

## RIE Phase 3 location history

`users.location_history_retention_days` stores an account-wide 1/3/7-day preference (default 7, bounded by the service maximum). `locations` remains the source of recorded coordinates, accuracy, capture/receipt timestamps, installation and ownership epoch. No derived/interpolated route table is introduced. History reads use the current ownership epoch and permitted installation filters, require active consent and are keyset-paginated by observation time and UUID. Owner deletion removes active current-epoch location and telemetry rows; immutable audit events contain no coordinates. Shortening retention purges older active rows immediately for currently owned devices. Protected backup removal follows the separate backup expiry/replay policy, so API deletion is not a claim of immediate physical erasure of backup media.

RIE Phase 5 safe zones use a separate owner/device/epoch-scoped `safe_zones` table with PostGIS geography center, bounded radius, notification preferences and last definite state/watermark. `geofence_alerts` link one transition to its source `locations` row; location retention/deletion cascades to the alert and its optional uniquely linked in-app notification. No coordinate is duplicated into alert history. Spatial indexes do not replace current owner/epoch/consent checks.

Migration 0009 adds a client event UUID to each location row and enforces uniqueness per installation. New clients sign the event UUID so encrypted offline retries can be idempotent; it is not a hardware identity and is never exposed by the WebSocket event stream.

IMEI and document values are not stored in audit events. Use migrations in [Alembic](../../database/alembic/versions/), back up the encryption-key material separately, and test restore/rotation before production. Existing sensitive rows need keyed-hash backfill when the matching key is available; hashes must not be generated in SQL without the application key.

See [schemas](TABLE_SCHEMAS.md), [relationships](RELATIONSHIPS.md), [ER diagram](ER_DIAGRAM.md), [retention](DATA_RETENTION.md), and TB-008/TB-016/TB-017/TB-018/TB-045 in [requirements](../../REQUIREMENTS.md).
