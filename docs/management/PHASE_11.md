# Phase 11 — IMEI recovery and ownership lifecycle

**Status:** In progress; backend flows, database migration, documentation, and test source are implemented; runtime database/API integration evidence remains pending.
**Authorized scope:** TB-008, TB-016, TB-017, TB-018, TB-045. Work only on Phase 11; do not begin Phase 12.
**Requirement source:** [Canonical requirements](../../REQUIREMENTS.md). Phase assignments plan work and do not imply completion.

## Tasks and deliverables

| Task | Work | Reviewable output |
| --- | --- | --- |
| P11-01 | Secure multi-IMEI registration and matching | Checksum, encrypted-at-rest value, keyed HMAC, owner/MFA boundary, masked export and no title inference |
| P11-02 | Transactional ownership transfer | Buyer-bound expiring invitation, fresh seller MFA, enrolled-device proof, epoch advance, key revocation, redacted receipt |
| P11-03 | Retailer status and referral workflow | Manual retailer approval, owner-authorized single-use check token, minimal status, rate limit, escalation and review queue |
| P11-04 | Document evidence and disputes | Encrypted owner statement, human original-document inspection attestation, encrypted review reference, open-dispute transfer block |
| P11-05 | Database, security and acceptance evidence | Alembic migration, unit and API integration tests, updated API/security/database docs, honest external integration limits |

## Implemented scope

The FastAPI source now provides TOTP enrollment with replay counter checks; current-owner multi-IMEI add/list with Luhn validation, encrypted value and keyed private match; document-review intake and MFA-protected reviewer actions; buyer phone-bound transfer invitations; device-key possession proof; transactional ownership epoch change and prior-key revocation; redacted receipt; retailer onboarding and manual approval; one-time 10-minute status token; minimal retailer check/referral; and MFA-protected dispute review/resolution. The Next.js retailer surface now calls same-origin authenticated BFF routes for applications and status checks; it does not report simulated success. See [API routes](../backend/API_ENDPOINTS.md), [IMEI recovery](../recovery/IMEI_RECOVERY.md), [transfer design](../recovery/OWNERSHIP_TRANSFER.md), and [used-phone checks](../recovery/STOLEN_PHONE_RESALE.md).

No government/company registry, secure document binary store, document malware scanner, issuer verification, CEIR API, or telecom/tower integration is configured. Document review is an internal human attestation against an original inspected outside this app; it is not a legal title verdict. No retailer or previous owner can access another person's location.

## Exit gate

Close only after the migration applies cleanly to the supported PostgreSQL/PostGIS baseline, API integration tests pass with the configured database and Redis, concurrency/replay/authorization cases pass, and an operational reviewer approves the manual retailer/document evidence procedure. Any unavailable external integration remains explicitly out of product scope until credentials, data handling, authority, and independent security/privacy review are established.

## Verification evidence

`python -m compileall -q backend/app backend/tests database/alembic/versions`, 12 focused offline backend tests, web lint/build, and 5 Playwright E2E tests passed; results are recorded in [STATUS.md](../../STATUS.md). API integration was attempted but could not reach Redis; Docker is unavailable, so database-backed API tests and Alembic application were not run. See [ownership lifecycle integration tests](../../backend/tests/test_ownership_lifecycle_integration.py) and [unit schema tests](../../backend/tests/test_ownership_schemas.py).

Do not begin Phase 12 until explicitly authorized. No production deployment, external publication, or real retailer/customer data use is authorized.
