# TraceBack AI FastAPI backend

This directory contains an implemented FastAPI service. It is not merely a planned scaffold. The current code and migration state are evolving; see the project [status](../STATUS.md), [requirements](../REQUIREMENTS.md), and [v0.6.0 implementation report](../docs/management/V060_IMPLEMENTATION_REPORT.md).

## Current local runtime

The development Docker Compose stack is defined in [`infrastructure/docker-compose.yml`](../infrastructure/docker-compose.yml). It runs FastAPI, PostgreSQL with PostGIS, and Redis. PostgreSQL and Redis are private-network services and do not publish host ports. The API binds to host loopback at `127.0.0.1:8001`. On 2026-12-04, `/health/ready` returned `ready` and Alembic reported `0007_unverified_contact_phone (head)`. Local availability is not a hosted production service.

Start it from the repository root:

```powershell
docker compose -f infrastructure/docker-compose.yml up -d --build
```

For a USB-connected Android debug build, forward the loopback API:

```powershell
adb reverse tcp:8001 tcp:8001
```

Compose reads local `.env.database` and `.env.traceback` files. Use the examples as templates; never commit real secrets. The API defaults to `TRACEBACK_ENVIRONMENT=production` when its environment is missing, which suppresses development OTP disclosure and uses secure cookie settings. The local example explicitly sets development mode. Development OTP is returned by the API only in that mode; there is no paid SMS provider integration.

## Implemented route groups

- Authentication: development OTP challenge/verify, email/password registration/login, refresh/logout, Google OIDC when configured, recovery codes, and TOTP MFA.
- Device identity: enrollment, installation proof/restore, device listing, consent, and owner-only Device Passport.
- Location: signed installation/ownership-epoch checked ingestion, PostGIS history, freshness metadata, device telemetry, retention cleanup, rate limiting, and audit records.
- Recovery and ownership: requested Lost Mode state, recovery cases, ownership evidence/disputes, transactional transfer and receipts, IMEI registration/masked reads, and evidence export.
- Protection and rescue: protection health/preferences, trusted-contact invitations/grants, and short-lived owner-selected emergency rescue shares.
- Retailer/admin: retailer onboarding and verification, one-time device status checks, evidence review, ownership dispute resolution, and scoped audit paths.

These route groups are not all production-complete. In particular, Lost Mode is a server-side requested state; there is no FCM remote-command transport or handset acknowledgement. No remote ring execution, SMS delivery, APNs/FCM delivery or telecom/CEIR API is connected. Oracle staging exists as documented in project status; it is not production and does not automatically receive workspace fixes. Phone verification remains required by sensitive device enrollment; email registration's supplied phone is unverified. Current local user account/device acceptance may therefore require OTP completion.

## Data and security

SQLAlchemy models are migrated by Alembic. Migration files currently run through `0007_unverified_contact_phone`. IDs use UUIDs; PostGIS stores point geometry. Redis supports distributed rate limiting and runtime readiness. Authentication uses Argon2 password hashing, short-lived access tokens and refresh/session rotation, TOTP/recovery factors, ownership/epoch checks, signed location reports, request IDs, structured logs and audit records. Exact guarantees are limited to implemented paths and tests; refer to the security report before deployment.

The current location endpoint stores authenticated, owner-authorized reports and bounded device telemetry. Android's local Home session stays on the phone. Cloud reporting requires a registered installation and separate server-side consent; an authorized saved cloud session is rechecked on app resume. Background reporting depends on Android permissions, a visible foreground service, consent, active installation keys, network and OS scheduling; it is not guaranteed.

## Verification

With Docker Desktop running, execute from the repository root:

```powershell
python scripts/test_backend.py
```

The [runner](../scripts/test_backend.py) uses a [dedicated Compose file](../infrastructure/docker-compose.test.yml), an empty env file and fresh generated credentials. It creates a unique project with PostgreSQL/PostGIS and Redis on an internal network, no published ports, tmpfs data, and no existing database mounts. It builds the backend, runs migrations to head and executes the whole suite with coroutine warnings treated as errors. Its final cleanup removes only that project's resources and generated image, including on ordinary failure or interruption; a cleanup failure returns nonzero. No separately running API or repository `.env` is needed. Synthetic registration requests use the in-process application with real test database/Redis services.

On 2026-12-06 this command returned exit 0: **44 passed, two deprecation warnings**. See [full results and limits](../docs/testing/FINAL_TEST_REPORT.md). Direct `python -m pytest backend/tests` is supported only with a separately configured disposable test database, Redis and required settings; it must never target customer data. The runner is preferred because host configuration and Docker-only DNS names otherwise cause collection/service errors. Do not print or commit environment secrets when troubleshooting configuration.

Production deployment is not authorized by this document. A real HTTPS origin, managed secrets, TLS, backups, monitoring, legal/store review and explicit deployment approval are still required.
