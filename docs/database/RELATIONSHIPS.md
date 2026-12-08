# Relationships and invariants

A user may own many cloud records; each device has one active ownership epoch. Historical epochs end explicitly. Each installation belongs to exactly one epoch, and its key cannot silently migrate to another.

A location or acknowledgement must reference the same epoch as its installation. Model this with composite uniqueness/foreign keys where practical and enforce current-active checks transactionally. Last-known queries include both device and active epoch.

Transfer locks the device row, verifies expected version and both parties, ends old authority, cancels outstanding commands, creates the new epoch, and writes outbox/audit records in one transaction. Failure rolls back the whole state transition.

Phase 11 implementation locks the active ownership and transfer rows, binds the buyer to the seller-targeted verified-phone hash, and requires a signature from an active installation key. It advances the epoch and revokes old installation/key status atomically. Retailer tokens and document evidence are bound to the issuing owner's epoch and become unusable after transfer. IMEI hash uniqueness is device-scoped; raw IMEI values and evidence statements remain encrypted.

Deletion is a policy-driven workflow, not an indiscriminate cascade. Shared dispute records and minimal tombstones need explicit handling. See [transfer design](../recovery/OWNERSHIP_TRANSFER.md), [schemas](TABLE_SCHEMAS.md), and TB-017/TB-035 in [requirements](../../REQUIREMENTS.md).
Phase 12 adds an owner-to-contact grant relation and encrypted rescue shares. A share records the same device ownership epoch at creation; contact reads join the current non-ended epoch, accepted/unrevoked grant, and unexpired share. Revocation updates outstanding shares in the owner transaction. Protection preferences also bind to one owner/device/epoch and are reset when the epoch changes. Safe-zone geometry is intentionally absent from the server schema.
