# Background jobs

The PostgreSQL outbox is inserted in the same transaction as the business change. Workers claim bounded batches, record attempts, use exponential backoff with jitter, and move exhausted work to a reviewable dead-letter state. A retry does not bypass authorization.

Job families: OTP delivery, command wake hints, report retention, deletion/tombstone replay, transfer expiry, audit export, grant expiry, and later BLE retention. Every handler has an idempotency strategy and a maximum useful lifetime.

Before sending a device wake or notification, recheck current epoch and action relevance. Provider receipt is not execution acknowledgement. Deletion jobs minimize retained payloads and support partial-progress restart.

Monitor queue age, retries, and dead letters. Redis loss cannot erase job intent. See [outbox schema](../database/TABLE_SCHEMAS.md), [monitoring](../devops/MONITORING.md), and [rollback](../devops/ROLLBACK.md).
Phase 12 adds an in-process idempotent sweep that deletes expired encrypted emergency snapshots every five minutes while the API process is running. Expired/revoked/current-epoch checks deny reads immediately even if cleanup is delayed. Multi-instance execution is safe because it is a bounded `DELETE`; monitor sweep failures. A production deployment should move this cleanup to the durable job runner and alert on stale expired rows.
