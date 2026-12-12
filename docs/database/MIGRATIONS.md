# Migration workflow

The backend uses Alembic migrations under `database/alembic/versions/`. The initial identity/device revision builds the foundation schema; the encrypted hardware identifier revision adds the nullable ciphertext field without inventing missing sensitive data for legacy masked records. Migrations are ordered, reviewed, reproducible, and exercised on an empty database and a representative prior schema.

Prefer expand/backfill/contract for live changes. Backfills are resumable, bounded, and observable. Avoid schema changes that require old application versions to misinterpret ownership epochs or consent.

Review constraints and concurrent-index operations for transaction compatibility. A destructive down migration is not a reliable rollback plan; document forward repair or backup restoration where necessary. Snapshot and restore rehearsals precede high-risk changes.

Tests cover uniqueness races, mixed-version reads, and failure halfway through a backfill. See [rollback](../devops/ROLLBACK.md), [backup restore](BACKUP_RESTORE.md), and [relationships](RELATIONSHIPS.md).

Phase 12 adds revision `0005_smart_security_rescue` for accepted trusted-contact grants, encrypted short-lived rescue snapshots and owner/device protection preferences. It creates the tables idempotently to support the metadata-created baseline. Migration application must be evidenced against PostgreSQL before the phase exit gate.

Phase 13 adds revision `0006_user_registration_profile` with a nullable `users.display_name` field for existing rows. It must be applied before profile registration is enabled in a deployed environment; application against PostgreSQL remains unverified until the database integration environment is available.

## Email/password test registration

`POST /api/v1/auth/register/email` accepts name, phone, email and password. Phone is stored as unverified contact data via migration 0007, never as a verified credential. `POST /api/v1/auth/login` authenticates email/password. Android Register and Log in now call these endpoints without OTP. Docker migration 0007 and a real account/database regression test passed on 2026-12-02. USB development uses loopback port 8001 through ADB reverse.

## RIE Phase 3 location history

Migration `0008_rie_history` adds a default seven-day account retention field, a B-tree index on `(device_id, ownership_epoch, observed_at)` for keyset history reads, and a PostGIS GiST index on `locations.point` for authorized spatial predicates. It is additive. The revision is compile-checked; the PostgreSQL/PostGIS migration execution is NOT RUN in this workspace because Docker Desktop is unavailable. Run `python scripts/test_backend.py` with Docker available before applying it to a shared database.

## RIE Phase 4 retry deduplication

Migration `0009_realtime_location_events` adds `locations.client_event_id`, backfills existing records with unique UUIDs, and adds the `(installation_id, client_event_id)` uniqueness constraint for retry deduplication. It must be applied before deploying the updated API or Android client. The migration is NOT RUN in this workspace because Docker Desktop is unavailable.
Migration 0009 adds `locations.client_event_id`, backfills existing records with unique UUIDs, and adds the `(installation_id, client_event_id)` uniqueness constraint for retry deduplication. It must be applied before deploying the updated API or Android client.

## RIE Phase 5 geofencing

Migration `0010_owner_geofencing` adds `safe_zones`, `geofence_alerts`, and nullable `notifications.source_event_id`. It adds a GiST index on safe-zone geography, owner/device/epoch/enabled filtering, alert history indexing and database checks for radii/state/transitions. Alerts cascade with source location retention/deletion and zones. Apply after 0009. The revision is source-checked but NOT RUN against PostGIS in this workspace; run the isolated backend harness before any shared environment migration.
