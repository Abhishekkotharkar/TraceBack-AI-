# Authorization design

Authorization evaluates actor, role, tenant, resource relationship, active ownership epoch, requested action, grant expiry, consent, and recent-authentication requirements. Keep a reusable policy layer with explicit deny decisions.

Owner, family helper, merchant, operator, installation, and worker have different authority. A grant to view evidence does not include ringing, transfer, or delegation. A tenant role never grants access outside verified enrollment scope.

Use database query scoping and transaction checks, with row-level security considered as defense in depth after connection-pool context is safely designed. Never rely on client route guards alone.

Test ID substitution, stale caches, active sockets, race conditions, and background jobs after revocation. See [API matrix](../backend/API_AUTHORIZATION.md), [relationships](../database/RELATIONSHIPS.md), and TB-032 in [requirements](../../REQUIREMENTS.md).

Phase 12 rescue reads additionally require the intended contact account, an accepted non-revoked grant, an unexpired share, and the still-current owner epoch. Owner revocation invalidates existing shares. Precise location is included only on explicit owner selection with active location purpose permission and consent. Support/admin roles do not inherit access. Protection health does not treat server state as proof of current OS permission; that state remains unknown until reported by the client.
