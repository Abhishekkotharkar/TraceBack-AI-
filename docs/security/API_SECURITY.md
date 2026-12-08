# API security

Validate schemas, request size, enums, coordinates, timestamps, pagination, and allowed content types. Use parameterized database access. Reject arbitrary fetch URLs and prevent SSRF in evidence integrations.

Enforce token validation, CSRF/origin checks for browsers, current authorization, idempotency, and replay prevention. Do not put tokens or precise location in query strings. CORS is an origin control, not authentication.

Use bounded provider timeouts and retries; authenticate callbacks and deduplicate them. Rate-limit sensitive routes across identities and network sources. Error envelopes reveal no internal implementation or membership clues.

Automated tests cover broken object authorization, mass assignment, injection, replay, and resource exhaustion. See [rate limits](../backend/RATE_LIMITING.md), [error handling](../backend/ERROR_HANDLING.md), and [test strategy](SECURITY_TESTING.md).
