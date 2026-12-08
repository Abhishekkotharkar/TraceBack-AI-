# Operational backup recovery

The recovery runbook covers database state, evidence objects if introduced, encryption keys, configuration, release artifacts, and deletion tombstones. Redis can be recreated; losing it must not lose ownership or command intent.

Declare an incident, stop unsafe writes, select a recovery point, restore into isolation, validate keys and invariants, replay deletion/revocation state, expire obsolete commands, and run authorization smoke tests before admitting traffic.

Record actual RPO/RTO against policy P08 and identify unrecovered data. Do not restore old provider secrets or re-enable revoked installation authority merely because a backup contained them.

Rehearse with synthetic data before launch and after material architecture changes. See [database restore](../database/BACKUP_RESTORE.md), [rollback](ROLLBACK.md), and [incident response](../security/INCIDENT_RESPONSE.md).
