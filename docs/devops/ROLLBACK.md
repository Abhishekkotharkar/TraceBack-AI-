# Rollback and forward repair

Each release records the prior artifact, schema compatibility window, feature flags, data changes, and safe rollback conditions. Disable the affected feature first when continuing it risks privacy or ownership integrity.

Application rollback is safe only while the prior version understands current schema and authorization state. Prefer expand/contract migrations; irreversible transformations need a tested forward repair or restore plan. Never roll ownership epochs backward to “fix” a deployment.

After rollback, verify auth/session revocation, transfer uniqueness, command expiry, deletion state, and queue compatibility. Mobile versions may remain installed, so APIs need a deliberate compatibility policy.

See [migrations](../database/MIGRATIONS.md), [backup recovery](BACKUP_RECOVERY.md), and [Phase 13](../management/PHASE_13.md). No rollback has been executed.
