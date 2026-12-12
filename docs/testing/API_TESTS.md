# API test plan

## Executed isolated suite - 2026-12-06

Run `python scripts/test_backend.py` from the repository root with Docker Desktop running. The [runner](../../scripts/test_backend.py) provisions disposable PostgreSQL/PostGIS and Redis, migrates to head, tests the in-process API and removes the unique project. It does not use repository `.env` files, existing databases or a host API port. The full suite passed **44 tests** with two deprecation warnings; missing coroutine awaits fail the run. Registration/phone-link tests now cover stale-session denial, fresh-auth success, account binding, replay and phone conflict; focused MFA tests reject missing/stale verification before handler side effects. Settings-error tests check formatted diagnostic redaction. These results supersede earlier unavailable-database notes below for the tests actually executed; planned matrix rows without dedicated assertions remain pending. See [final test report](FINAL_TEST_REPORT.md).

The Phase 11 ownership and Phase 12 rescue integration modules described below were included in this successful suite. Those modules do not prove every production integration or physical-device behavior. Test synthetic fixtures only; direct pytest requires an explicitly configured isolated environment.

## Coverage plan and historical evidence

Generate contract checks from implemented OpenAPI and compare behavior with [endpoint inventory](../backend/API_ENDPOINTS.md). Cover schema validation, safe error envelopes, idempotency mismatch, pagination, rate limits, and cache headers.

For every resource endpoint, use owner A, owner B, revoked installation, expired helper, merchant, support, and tenant fixtures as relevant. Verify both authorized success and non-enumerating denial.

Test provider callback authentication, duplicate events, signed-body tampering, timestamp/nonce replay, and rejected old-epoch ingestion. Confirm 202 command acceptance does not imply execution.

WebSocket tests include origin, expiry, resource scope, reconnect, and revocation racing with delivery. See [security tests](SECURITY_TESTS.md), [API specification](../backend/API_SPECIFICATION.md), and TB-032/TB-044 in [requirements](../../REQUIREMENTS.md).

RIE Phase 5 tests must cover safe-zone owner/epoch CRUD, radius bounds, consent and active installation/key gates, disabled/delete when consent is withdrawn, alert-history denial for non-owners, PostGIS meter distance, inside/outside transitions, uncertainty overlap, stale/future/out-of-order suppression, duplicate source report and notification idempotency, consent-driven pause, and cascade deletion with source-location retention. Durable in-app notification creation is not evidence of push delivery. See TB-051.


## Phase 08 location integration matrix

| Scenario | Expected result | Evidence status |
| --- | --- | --- |
| No network / offline queue | Client retains encrypted pending event; server receives nothing until reconnect | Platform test pending |
| GPS disabled or permission revoked | Client does not capture/report; existing history remains timestamped and can become stale | Platform test pending |
| Restart/background restriction | No continuous execution claim; reconciliation occurs only when app resumes and may be delayed | Platform test pending |
| Low battery | Client uses adaptive cadence and reports its actual observation time | Platform/device test pending |
| Network reconnect | Duplicate/idempotent sync does not duplicate evidence | Queue integration test pending |
| Unauthorized owner | Location list returns 404 and audit is written only for authorized access | API integration test pending |
| Wrong installation key, ownership epoch, or revoked consent | Reject before inserting location/telemetry | API integration test pending |
| Stale observation | History response labels stale from server clock and preserves receipt/observation timestamps | API integration test pending |

## Phase 12 emergency and guard integration

`backend/tests/test_phase12_rescue_integration.py` covers step-up authenticated owner contact invite, recipient acceptance, explicit location-consent denial, user-selected Lost Mode request, case/snapshot creation, outsider denial, contact inbox/read, protection-health unknown states, owner-only preferences, BLE disabled state, and revocation invalidating contact access. This test requires PostgreSQL/PostGIS and Redis and passed as part of the 2026-12-06 isolated suite.

The focused Pydantic/canonical-payload tests are in `backend/tests/test_location_recovery.py` and are included in the runner. Direct focused pytest also requires valid backend configuration at import time. Full API/migration tests require PostgreSQL/PostGIS and Redis; the runner applied migrations successfully on 2026-12-06.

## Phase 11 ownership integration

`backend/tests/test_ownership_schemas.py` covers transfer, IMEI, and evidence input validation. `backend/tests/test_ownership_lifecycle_integration.py` requires PostgreSQL/PostGIS, Redis, development OTP delivery, and a migration at head. It exercises MFA, buyer binding, device possession proof, lost/dispute blocks, epoch and key revocation, owner denial, retailer approval, token replay, minimal status, evidence review, and admin dispute resolution. Earlier host attempts were blocked by Docker-only service DNS; both modules passed in the isolated suite on 2026-12-06. Web lint and five Playwright smoke tests also passed; their scope is public navigation and authentication/input rejection, not a full buyer/seller browser workflow.
