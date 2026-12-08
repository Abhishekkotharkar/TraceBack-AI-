# API specification conventions

## Account phone linking

`POST /api/v1/auth/phone-link/challenges` accepts an E.164 phone number only from the currently authenticated account. It requires recent authentication, or fresh MFA when that account has MFA enabled, and applies IP/account/phone rate limits. `POST /api/v1/auth/phone-link/verify` accepts the challenge UUID and six-digit code. Redis binds the challenge to the initiating account, the challenge is single-use and expires after the configured OTP TTL, and the service rejects a phone already verified on another account. On success it adds the verified phone credential to the existing account, clears the matching unverified contact field, records an audit event, and does not issue a new session or change account identity.

The only active delivery adapter is the explicit development-code path. It is enabled only when `TRACEBACK_ENVIRONMENT=development`. Other environments return HTTP 503 until an SMS provider is configured; email/password registration remains available without OTP, while device enrollment remains blocked until phone ownership is verified. Development OTP codes must never be exposed by a shared staging or production environment.

The planned base path is /api/v1. Generate OpenAPI from implemented FastAPI schemas in Phase 01 onward and review it against this design; no executable API contract exists yet.

Use opaque UUIDs, UTC RFC 3339 timestamps, integer state versions, and explicit enums for capability and command state. Cursor pagination is stable and authorization-scoped; never expose total counts for unauthorized resources.

Mutation requests carry an idempotency key where retries can create side effects. Scope its record to actor, route, and request hash; the same key with a different body returns a conflict. State-changing ownership requests additionally carry expected_version.

A location report contains event_id, installation_id, ownership_epoch_id, observed_at, latitude, longitude, accuracy_m, and optional battery state. Server-added received_at is separate. Signed device proof binds the body and request context.

Device enrollment hardware metadata is encrypted after validation. Its allowlist includes manufacturer, model, brand, OS version, architecture, RAM/storage bytes, optional battery percentage, optional charging state, network type, and platform identifiers. Unknown optional battery/charging values may be JSON null; all clients must use the same schema and invalid types are rejected.

Errors use the [error envelope](ERROR_HANDLING.md). See [endpoint inventory](API_ENDPOINTS.md), [authentication](API_AUTHENTICATION.md), and [requirements](../../REQUIREMENTS.md).
