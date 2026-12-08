# Data retention and deletion design

Policy P06/P07 in [REQUIREMENTS.md](../../REQUIREMENTS.md) is the single source for retention durations. Retention differs by data class: precise online reports, BLE ciphertext, command records, audit, ownership evidence, and backups.

Apply expiry at reads as well as scheduled deletion so late cleanup does not extend ordinary access. Index expiration fields and make jobs resumable. Revocation is immediate authorization state even when physical deletion is asynchronous.

Keep deletion tombstones minimal and only long enough to prevent restoration from resurrecting deleted data. Backup data remains isolated; restore requires replay before service activation. Lawful holds require documented authority, scope, review date, and restricted access, not a blanket exemption.

See [data deletion](../compliance/DATA_DELETION.md), [background jobs](../backend/BACKGROUND_JOBS.md), and [privacy draft](../compliance/PRIVACY_POLICY_DRAFT.md).
# Phase 12 emergency snapshot retention

Emergency snapshots are accessible for at most one hour. Contact reads enforce expiration synchronously. The API process also sweeps expired encrypted snapshot rows every five minutes; process downtime delays physical deletion but does not extend access. Production should run the same idempotent deletion through the durable job runner and monitor lag. Grant revocation and ownership epoch changes deny reads immediately. Rescue case records follow the separate ownership/evidence retention policy.
