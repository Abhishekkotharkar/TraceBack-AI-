# Indexing strategy

Start with indexes justified by access paths: active ownership by device; installations by epoch/status; location reports by `(device_id, ownership_epoch, observed_at)` for owner-scoped time history and cursor scans; active grants by epoch/grantee; pending commands by installation/expiry; outbox by state/next_attempt_at; audit by resource/time. Migration 0008 adds a GiST index on the PostGIS geography column for authorized spatial viewport/radius predicates; it supplements, never replaces, ownership authorization. Phase 3 history queries are time/device scoped and use the B-tree index, not a spatial predicate.

Use partial unique indexes for one active epoch and one pending transfer per device. Idempotency and event IDs need unique constraints. Provider-subject lookups use keyed digest indexes; avoid indexing plaintext sensitive values.

GiST supports approved PostGIS queries, but it does not enforce authorization. Measure plans with realistic cardinality and retained-data volume; add partitioning only when measurements justify complexity.

Migration review considers write amplification, lock time, and rollback behavior. See [schema](TABLE_SCHEMAS.md), [performance acceptance](../../REQUIREMENTS.md), and [migrations](MIGRATIONS.md).

RIE Phase 5 adds a PostGIS GiST index on safe-zone center for bounded spatial predicates, a `(device_id, owner_id, ownership_epoch, enabled)` lookup index, and `(device_id, ownership_epoch, occurred_at)` for owner alert history. Every spatial query still filters current owner and epoch; the GiST index is not an authorization control.
