# Error handling

Use an envelope with error.code, safe message, request_id, and optional field-level details. Codes are stable; presentation may be localized. Never return stack traces, SQL, tokens, phone existence, or precise coordinates in an error.

| HTTP status | Meaning |
| --- | --- |
| 400 / 422 | Malformed request / validated field failure |
| 401 | Missing, invalid, or revoked authentication |
| 404 | Missing or unauthorized private resource |
| 409 | Version, transfer, or idempotency-body conflict |
| 410 | Expired token where disclosure is authorized |
| 429 | Rate limit reached |
| 503 | Dependency unavailable or safe refusal |

Use domain exceptions mapped once at the HTTP boundary. Retry only idempotent operations or operations with a valid idempotency key. Command delivery failure is a domain status, not a fabricated API success. See [specification](API_SPECIFICATION.md) and [API tests](../testing/API_TESTS.md).
