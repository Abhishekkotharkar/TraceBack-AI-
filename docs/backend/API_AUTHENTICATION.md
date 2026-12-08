# API authentication

Authenticated phone linking uses `POST /api/v1/auth/phone-link/challenges` and `POST /api/v1/auth/phone-link/verify`. Both handlers await owner step-up before processing a challenge or changing credentials: a session created within five minutes is required when no confirmed MFA factor exists; accounts with a confirmed factor require MFA verification within five minutes. Missing/stale proof returns 403. Challenges are account-bound and single-use, and an already-verified phone on another account is rejected. Delivery remains development-only; shared staging/production challenge creation returns 503 until an actual provider is integrated. This is the existing TB-043 policy, with missing-await enforcement corrected on 2026-12-06. See [test evidence](../testing/FINAL_TEST_REPORT.md).

Phone OTP challenges are purpose-bound, single-use, throttled, and stored as keyed verifiers. Session issuance handles existing-account recovery restrictions rather than equating possession of a recycled number with ownership.

Validate access token signature, allowed algorithm, issuer, audience, expiry, and server revocation state. Browser cookies are HttpOnly/Secure with appropriate SameSite plus CSRF protection. Native refresh material stays in protected storage. Rotation detects reuse.

Device-origin requests additionally prove possession of an active installation key. The signed input binds method, normalized path, body digest, nonce, timestamp, installation, and epoch. Canonicalization, replay storage, allowed skew, and vetted crypto library are Phase 02 review deliverables; no ad hoc signature scheme is authorized.

Phase 11 adds an encrypted TOTP enrollment secret with five-minute enrollment expiry, single-use time-step counter, five-minute recent-MFA window, and Redis rate limits for sensitive actions. Transfer invitation acceptance still requires a separate verified buyer phone. Transfer completion also requires the current device's P-256 proof bound to transfer ID, buyer, challenge, and source ownership epoch; this does not replace the seller's MFA.

See [authentication model](../security/AUTHENTICATION.md), [device identity](../security/DEVICE_IDENTITY.md), and policy P01–P03 in [requirements](../../REQUIREMENTS.md).
TOTP step-up verification uses `POST /api/v1/auth/mfa/totp/verify`, limits attempts in Redis, and advances a persisted counter under row lock. Sensitive actions accept only a verification less than five minutes old. The endpoint cannot be used to repeat a prior time-step code.
