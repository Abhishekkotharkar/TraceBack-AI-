# Data deletion workflow

A verified deletion request immediately revokes sessions, grants, and active ingestion authority. A durable deletion job enumerates account, device/epoch relationships, telemetry, evidence objects, provider references, local queues where reachable, and audit exceptions.

Apply the durations and exceptions in policy P06/P07 of [requirements](../../REQUIREMENTS.md). Keep minimal tombstones to prevent restored backups or offline old installations from resurrecting access. A device that never reconnects cannot receive a remote local-wipe instruction; document that limitation and use protected local storage.

Provide a status and completion record without retaining unnecessary personal data. Restricted legal holds need explicit authority and periodic review.

Test active-store removal, shared-record minimization, offline reconnect, backup restore, and key destruction where applicable. See [retention](../database/DATA_RETENTION.md) and [backup restore](../database/BACKUP_RESTORE.md).
