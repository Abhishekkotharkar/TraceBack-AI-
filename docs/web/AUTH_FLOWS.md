# Web authentication flows

The current login page accepts E.164 phone input, requests an OTP through a Next.js server route, and posts the challenge/code through a second server route. Input is validated in the browser boundary and FastAPI validates again and rate-limits by account/IP. Development OTP appears only when returned by a development API.

Successful verification returns only the user ID to browser JavaScript; access and rotating refresh tokens are set in HttpOnly cookies. Cookies use same-site policies, Secure in production, short access lifetime and a narrower refresh path. `TRACEBACK_API_URL` stays server-only. Protected page middleware is not authorization: every FastAPI endpoint must authorize the user and resource.

Refresh rotation occurs in the server device-list route. CSRF/origin checks for future mutation proxies, secure logout/revocation, email flow, Google OIDC and account recovery UI remain outstanding. Do not claim production-ready authentication until those controls are complete. See [security requirements](../security/SECURITY_ARCHITECTURE.md), [API auth](../backend/API_AUTHENTICATION.md), and [Phase 07](../management/PHASE_07.md).
