# Backend architecture

Structure the future FastAPI service into identity, registry, consent, telemetry, commands, ownership, finding, and operations domains. HTTP schemas validate input; domain services enforce invariants; repositories own persistence.

Use database transactions for enrollment, transfer, and outbox insertion. A separate worker processes committed outbox records with idempotent handlers. Redis accelerates rate limiting and short-lived coordination but is not the source of truth for ownership or commands.

Dependency injection supplies authenticated subject, tenant, clock, transaction, and provider adapters. Authorization belongs in reusable domain policies called from HTTP, WebSocket, and worker paths.

Keep request handlers short and bound provider latency with timeouts. See [API specification](API_SPECIFICATION.md), [jobs](BACKGROUND_JOBS.md), and [database design](../database/DATABASE_DESIGN.md). No backend code is created in Phase 00.
