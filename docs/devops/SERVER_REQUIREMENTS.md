# Server requirements and sizing

Sizing remains unmeasured. Do not sell a capacity or availability claim from an arbitrary VM specification.

Phase 01 defines a development profile and Phase 12 benchmarks the P09 load profile from [requirements](../../REQUIREMENTS.md). Measure API CPU/memory, database writes and retained volume, index size, worker queue age, Redis counters, map bandwidth, and provider throughput.

Production design needs separate failure domains for durable backups, protected secrets, and monitored ingress. Select hosting region after privacy, latency, operations, and budget review. Managed PostgreSQL/PostGIS compatibility must be checked before vendor commitment.

Scale stateless API/worker replicas only after connection-pool and transaction behavior are measured. See [monitoring](MONITORING.md), [backup recovery](BACKUP_RECOVERY.md), and [blockers](../management/BLOCKERS.md).
