# Indexing strategy

Start with indexes justified by access paths: active ownership by device; installations by epoch/status; location reports by epoch and observed_at descending; active grants by epoch/grantee; pending commands by installation/expiry; outbox by state/next_attempt_at; audit by resource/time.

Use partial unique indexes for one active epoch and one pending transfer per device. Idempotency and event IDs need unique constraints. Provider-subject lookups use keyed digest indexes; avoid indexing plaintext sensitive values.

GiST supports approved PostGIS queries, but it does not enforce authorization. Measure plans with realistic cardinality and retained-data volume; add partitioning only when measurements justify complexity.

Migration review considers write amplification, lock time, and rollback behavior. See [schema](TABLE_SCHEMAS.md), [performance acceptance](../../REQUIREMENTS.md), and [migrations](MIGRATIONS.md).
