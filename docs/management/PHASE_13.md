# Phase 13 - Security, integration, testing and release readiness

**Status:** In progress; release decision is no-go on current evidence.
**Scope:** Security review, runnable verification, integration/deployment preparation, privacy and store-readiness review.
**Authorization:** Review and local fixes are authorized. Production deployment and app publication are not.

**Requirement coverage:** TB-032, TB-033, TB-035, TB-037, TB-038, TB-039, TB-040, TB-041, TB-054, TB-055. Acceptance definitions remain in [REQUIREMENTS.md](../../REQUIREMENTS.md).

Phase 13 does not close earlier phases. The [canonical requirements](../../REQUIREMENTS.md) remain the only normative feature/acceptance register. This phase records which existing requirements have evidence, which are blocked, and why.

## Tasks

| Task | Work | Current state |
| --- | --- | --- |
| P13-01 | Review security controls and fix confirmed defects | Two auth/session defects and one audit-correlation defect fixed; independent review remains required |
| P13-02 | Run backend, web and Android suites | 21 service-independent backend tests, web lint/build/5 E2E, Android debug build/4 JVM tests and 1 connected UI test passed; 4 DB integration tests blocked at Redis; iOS unavailable |
| P13-03 | Review app, web, admin, retailer, notification, recovery, transfer and BLE integration | Owner and administrator sign-in consolidated into one portal; map-first recovery UI updated on web/Android; 26 web E2E tests and 29 Android unit tests passed; physical UI/admin MFA and production deployment checks remain NOT RUN |
| P13-04 | Prepare container, edge proxy and mobile release configuration | Non-root API container, Docker ignore, Compose config validation, optional TLS Nginx edge and Android HTTPS release-host guard added; runtime validation and signing remain open |
| P13-05 | Review Indian privacy/telecom and store disclosures | Current official sources reviewed; legal counsel and provider/processor decisions remain required |
| P13-06 | Performance, recovery, backup/restore and deletion exercises | Not run; no environment, data set or service endpoints available |
| P13-07 | Accessibility, localization, dependencies and immutable release evidence | Next/PostCSS patched and npm audit clean; full accessibility, locale, license, SBOM and build provenance reviews remain open |
| P13-08 | Rollback, monitoring, support and incident readiness | Documents reviewed; no service, alerting, encrypted backup, operator roster or rollback drill exists |
| P13-09 | Issue readiness decision | No-go; see [production readiness](../devops/PRODUCTION_READINESS.md) |
| P13-10 | Deploy or publish after all gates and explicit approval | Not authorized and not performed |

## Security review summary

Confirmed defects fixed in this phase:

- Account recovery now uses the existing Redis-backed limiter with both client-IP and account dimensions (5 attempts per 15 minutes per dimension).
- Missing `TRACEBACK_ENVIRONMENT` now defaults to `production`, preventing the development OTP response and non-Secure cookie behavior from being selected by omission.
- Logout now expires cookies using the same path and environment-appropriate Secure setting used at issuance.
- Device enrollment audit events now use the generated request ID instead of a constant value.
- Next.js and PostCSS were updated to versions with no findings in the production dependency audit at verification time.
- Docker build context excludes secrets/private invention files; the API container runs as an unprivileged UID; an optional Nginx TLS edge profile overwrites client forwarding headers and binds the API trust configuration to that proxy address.

These are code-level fixes, not an independent penetration test. Full route authorization, MFA replay, SQL injection, XSS, CSRF, SSRF, insider access, log tampering and abuse tests have not been comprehensively executed. Current implementation retains important integration and lifecycle gaps described in [remaining limitations](REMAINING_LIMITATIONS.md).

## Platform and deployment boundary

Database-backed earlier checks were unavailable, but local PostgreSQL/PostGIS, Redis and API were started on 2026-12-03; readiness returned ready and migration 0007 was applied. Android APK build and four JVM tests passed; one connected registration/password-login integration test passed on CPH2691 / Android 16. The icon is in package metadata; install and launch passed. The physical test preserved/restored the existing phone session and removed its synthetic account. No production deployment, app store submission, provider integration, performance test, recovery drill, or legal approval occurred.

## Legal and store review

The official MeitY Gazette materials reviewed on 2026-12-02 show staggered commencement of the DPDP Act and 2025 Rules; exact provisions and commencement dates must be rechecked by Indian counsel against the launch date and processing model. Do not state that staged dates establish compliance. Telecom checks remain official user-directed CEIR/Sanchar Saathi guidance; TraceBack has no operator location or CEIR API. Google Play account deletion and data-safety disclosures and Apple privacy, location-purpose and account-deletion requirements are release blockers until working flows and declarations match actual behavior.

Source links and status are recorded in [India DPDP review](../compliance/INDIA_DPDP_REVIEW.md), [telecom compliance](../compliance/TELECOM_COMPLIANCE.md), [Google Play policy](../compliance/GOOGLE_PLAY_POLICY.md), and [App Store policy](../compliance/APP_STORE_POLICY.md). These are engineering notes, not legal advice or policy approval.

## Completion gate

Phase 13 remains open until the critical enabled-feature security tests and PostgreSQL/Redis integration tests pass, each target platform has supported build/runtime evidence, data deletion/backup restoration and rollback are proven, external integrations are either authorized and verified or disabled from product claims, privacy/store documents match shipped collection, and a human release owner accepts residual risk. Deployment and publication require separate explicit authorization.

## Exit gate

The release decision remains no-go until the documented security, integration, platform, privacy, store, operations and recovery evidence is complete and independently reviewed. A source build or green unit suite alone does not meet this gate.

## Verification evidence

See the [final test report](../testing/FINAL_TEST_REPORT.md), [security audit](../security/SECURITY_AUDIT_REPORT.md), and [production readiness](../devops/PRODUCTION_READINESS.md) for current command outcomes and unsupported integrations. The previously recorded full backend run still has four Redis-dependent failures; on 2026-12-03 the focused real registration/login service test passed with PostgreSQL and Redis available. Android connected instrumentation passed one real registration/login test. OTP is deferred and the submitted phone is unverified; no telecom or tracking capability is inferred. No production deployment or publication occurred.

See [final test report](../testing/FINAL_TEST_REPORT.md), [security audit](../security/SECURITY_AUDIT_REPORT.md), [production readiness](../devops/PRODUCTION_READINESS.md), [final project report](FINAL_PROJECT_REPORT.md), and [remaining limitations](REMAINING_LIMITATIONS.md).
