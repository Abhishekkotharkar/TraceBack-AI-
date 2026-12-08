# Environment configuration

| Configuration family | Examples / treatment |
| --- | --- |
| Public | App origins, capability flags, map style reference |
| Secret | Database credentials, OTP/API credentials, signing/HMAC keys |
| Operational | Queue budgets, observability endpoint, environment identity |
| Policy | Values derived from the canonical requirements register |
| Mobile | API origin and public verification metadata; no server secrets |

Separate development, staging, and production credentials, databases, providers, and signing identities. Startup validates required configuration and rejects unsafe production defaults.

Android API origins are build-time configuration. Development builds accept `-PtracebackDevelopmentApiBaseUrl=...` (legacy alias `-PtracebackApiBaseUrl`); the emulator-only fallback is `http://10.0.2.2:8001/`. USB device testing uses `http://localhost:<forwarded-port>/` with `adb reverse`; only the Android debug resource overlay permits cleartext to the `localhost` host, and every other host remains TLS-only. Staging requires `TRACEBACK_STAGING_API_BASE_URL` with HTTPS and builds via `assembleStaging`. Production requires `TRACEBACK_PRODUCTION_API_BASE_URL` with a non-placeholder HTTPS origin and uses the release build type. The API host must be supplied and approved by the deployment owner; no hosted service is provisioned by this repository. Never place secrets in the Android APK.

Feature flags can disable optional research but cannot bypass authorization or consent. Log configuration names and validation failures without secret values. Exact providers and secret manager remain open decisions.

See [key management](../security/KEY_MANAGEMENT.md), [integration architecture](../architecture/INTEGRATION_ARCHITECTURE.md), and [requirements](../../REQUIREMENTS.md).
