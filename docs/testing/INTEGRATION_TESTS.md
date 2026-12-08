# Integration test plan

Run against isolated PostgreSQL/PostGIS and Redis with synthetic fixtures. Verify enrollment key/epoch constraints, location idempotency, last-known ordering, single-winner transfer, outbox atomicity, retry behavior, and deletion tombstone replay.

Inject failure after business writes but before commit, after commit but before worker delivery, and during provider timeout. The result must preserve durable intent without duplicating unsafe side effects.

Exercise Redis loss and confirm OTP/verification paths fail safely while durable records remain intact. Test migrations from empty and previous schemas, plus restore with expired commands.

See [database invariants](../database/RELATIONSHIPS.md), [background jobs](../backend/BACKGROUND_JOBS.md), and [acceptance matrix](ACCEPTANCE_CRITERIA.md). These tests are planned; no infrastructure is provisioned in Phase 00.
