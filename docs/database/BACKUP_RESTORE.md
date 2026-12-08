# Database backup and restore

Plan encrypted PostgreSQL base backups plus continuous WAL archiving to support policy P08 recovery targets. Store backup credentials separately from application credentials and regularly verify archive completeness.

A restore drill creates an isolated environment, restores a selected point in time, verifies ownership/epoch invariants and representative authorized queries, then replays deletion tombstones before any traffic is admitted. Restored expired commands must not execute.

Record actual RPO/RTO, missing dependencies, key availability, and operator steps. Backups alone do not prove restorability. Test evidence-store consistency and key recovery alongside database state if object storage is selected.

Backup retention and deletion exceptions follow [data retention](DATA_RETENTION.md). See [operations recovery](../devops/BACKUP_RECOVERY.md) and [key management](../security/KEY_MANAGEMENT.md). No backup system is running yet.
