# Database boundary

**State:** PostgreSQL/PostGIS migration source is implemented through Alembic revision 0005; runtime migrations have not been applied in the current environment.

Planned technology: PostgreSQL and PostGIS.

Owns schemas, migrations and synthetic fixtures. Configure the backend environment and run `python -m alembic -c database/alembic.ini upgrade head` from the repository root. Never apply migrations against production without a reviewed backup and rollout plan.

Read the [design](../docs/database/DATABASE_DESIGN.md), [migration workflow](../docs/database/MIGRATIONS.md), [requirements](../REQUIREMENTS.md), and [agent instructions](../AGENTS.md). The presence of migration files does not mean they were applied; see [Phase 12 evidence](../docs/management/PHASE_12.md).
