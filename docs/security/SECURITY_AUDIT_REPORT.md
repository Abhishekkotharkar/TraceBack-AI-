# Security audit report

## Follow-up review - 2026-12-06

Two confirmed issues were fixed in workspace source:

| Finding | Change | Evidence and limits |
| --- | --- | --- |
| Both authenticated phone-link handlers called an async step-up guard without awaiting it, allowing processing without enforcing recent login or MFA | Await the guard before rate limiting, challenge access or credential mutation; retain the existing development-only delivery guard | Database-backed HTTP tests reject stale sessions at both endpoints and accept the same challenge after reauthentication. Four handler regression cases reject missing/stale MFA before side effects. This enforces TB-043; the patch is not deployed. |
| Formatted settings-validation exceptions could include sensitive environment inputs | Enable Pydantic `hide_input_in_errors` for Settings | Two regression cases cover missing and invalid encryption-key inputs. This protects formatted exceptions, not arbitrary serialization of `ValidationError.errors()` or `.json()`; logging those structures still requires explicit redaction (TB-033). |

`python scripts/test_backend.py` passed all 44 backend tests against freshly migrated PostgreSQL/PostGIS and Redis, with two dependency deprecation warnings. Runtime/unraisable warnings are treated as errors. The dedicated test network exposes no host ports, uses generated credentials and tmpfs data, and is removed after the run. A read-only async-call review found no further missing awaits of backend-defined async functions; this is not proof that every asynchronous security path is correct. Web lint and the five existing Playwright smoke tests passed. See [current test evidence](../testing/FINAL_TEST_REPORT.md).

No production or staging deployment was performed for these patches, and the running phone backend was not restarted. Phase 13 remains no-go for production: full adversarial coverage, complete deletion/restore, independent review, immutable audit export, platform evidence and external delivery integrations remain outstanding. The historical report below includes unavailable-service statements from its original date; the database-backed tests above supersede those statements only for the executed suite, not every planned security scenario.

## Historical review - 2026-12-02

**Review date:** 2026-12-02.
**Review type:** Engineering source/configuration review with available automated tests and package advisory scan. This is not a third-party penetration test, certification, or assurance that the whole system is secure.

## Findings fixed

| Finding | Severity before fix | Change | Evidence / remaining caveat |
| --- | --- | --- | --- |
| Account recovery lacked a Redis distributed limiter | High | Added `account_recovery` limit of 5 per 15 minutes with account and source-IP dimensions | Unit regression test covers the rate-limit call; live Redis integration remains unavailable. |
| Backend default environment enabled development behavior | High | Missing environment now defaults to production; OTP code disclosure and non-Secure cookies require explicit development setting | Unit regression test covers the default; production runtime config is not deployed. |
| Logout refresh-cookie path did not match issuance path | Medium | Logout deletes access and refresh cookies with matching path, SameSite and environment Secure attributes | Regression test checks both paths and local development behavior. |
| Device enrollment audit event used constant request ID | Medium | Uses request-scoped UUID from middleware | No DB-backed audit-integrity test has run. |
| Web framework/dependency advisories | High/Critical | Updated Next.js to 15.5.29 and PostCSS to 8.5.23; full npm audit reported zero findings | Lint, production build and E2E all passed after the update. Keep lockfile reviewed in CI and repeat audit before release. |
| Docker build context could include ignored local secrets/private files | High | Added root `.dockerignore` for environment files, confidential material and local artifacts | Docker build not run because daemon is unavailable. |
| API container used default root user | Medium | Dockerfile runs as UID/GID 10001 | Container build/runtime and file permission checks not run. |
| Release build inherited the Android emulator HTTP API URL | High | Release variant now requires an explicit HTTPS API URL and no longer inherits debug endpoint | Debug/unit/instrumented APK assembly passed. Release task failed closed without API origin as expected; no signing configuration was supplied. |

## Reviewed controls and residual issues

- Authentication uses hashed credentials/tokens, short-lived signed access tokens, session revocation, refresh rotation, MFA step-up and OTP/recovery workflows. Live Redis/PostgreSQL tests did not run; recovery throttling is newly covered only at function boundary.
- Resource paths usually resolve current owner and ownership epoch in service queries. Existing integration tests exercise device ownership and transfer but were blocked before assertions by missing Redis. This is not full BOLA/IDOR coverage.
- Browser cookie authentication checks CSRF tokens on unsafe cookie-authenticated requests. The web E2E suite covers malformed inputs and anonymous access, not hostile-origin/browser CSRF behavior.
- SQLAlchemy query construction is parameterized. No dedicated SQL injection fuzzing was executed. No arbitrary user-controlled fetch URL or file-upload SSRF flow is shipped; SSRF fuzzing was not run.
- IMEI responses are masked and owner-scoped; IMEI checksum/private matching is not legal-title proof. No broad automated disclosure scan was run.
- BLE scan/advertisement and sighting relay are not implemented. BLE spoofing and fake sighting tests are therefore unrun and no BLE protection is claimed.
- GPS spoofing cannot be reliably detected from current client reports. The app verifies installation signatures/ownership provenance but does not establish physical sensor authenticity.
- Audit rows are ordinary database records; they are not tamper-proof against privileged database access. No immutable external audit sink, independent log signatures, or integrity drill exists.
- There is no end-to-end account deletion/tombstone/backup replay implementation verified as a complete workflow. This blocks privacy/store readiness.
- Admin APIs are limited to evidenced review workflows; broad admin privilege misuse tests and independent insider review remain open.

## Release decision

No-go. PostgreSQL/Redis integration, migration application, iOS validation, full security coverage, immutable audit export, deletion/restore guarantees, provider integrations, production secret management and independent review remain open. Do not deploy or publish based on this source review.

See [threat model](THREAT_MODEL.md), [API security](API_SECURITY.md), [final test report](../testing/FINAL_TEST_REPORT.md), and [remaining limitations](../management/REMAINING_LIMITATIONS.md).
