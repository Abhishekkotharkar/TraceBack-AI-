# Phase 12 - Smart security and emergency rescue

**Status:** In progress; owner-scoped rescue, protection-health/preferences APIs and Android/iOS source are implemented. Database-backed integration, iOS build, and platform validation remain pending.
**Original authorized scope:** TB-020, TB-026, TB-027, TB-028, TB-047. Phase 12 remains in progress; Phase 13 has since been explicitly authorized and does not close Phase 12 requirements.
**Requirement source:** [Canonical requirements](../../REQUIREMENTS.md). User request defines this phase; the earlier release-readiness plan is deferred to Phase 13.

## Tasks and deliverables

| Task | Work | Reviewable output |
| --- | --- | --- |
| P12-01 | Implement owner-controlled emergency rescue and trusted contacts | Accepted contact grant, expiring/revocable snapshot, lost-mode request and recovery case with authorization tests |
| P12-02 | Implement protection health and recovery readiness | Owner-only health summary with explicit unknowns, sync time, MFA/recovery-code state and active-consent state |
| P12-03 | Implement battery, travel and separation preferences | Validated owner/device/epoch preference API; RIE Phase 5 later adds server safe-zone geometry; BLE background behavior stays gated |
| P12-04 | Add mobile protection and rescue UI | Android and iOS screens disclose permissions, battery constraints, uncertainty and unavailable backend capabilities |
| P12-05 | Implement app lock and phase verification | Platform biometric/PIN gate source, backend authorization and test evidence plus documentation |

## Scope and limits

Emergency Rescue is user-initiated assistance, not emergency dispatch. Only accepted trusted contacts selected by the owner can read a snapshot; it expires within one hour, can be revoked, and is invalidated by ownership-epoch change. Expired ciphertext is swept every five minutes by an idempotent API-process cleanup task; downtime delays physical deletion but not access denial. Precise location is included only when separately selected and current location consent is active; historical location is labeled with its observation time. Recovery-case creation and Lost Mode status are distinct from OS locking or device acknowledgement.

Battery Guardian can preserve the latest location that was already permitted and stored. A final low-battery send is best-effort and may never happen. Travel Guard is an explicit user mode; server safe-zone behavior is tracked separately under RIE Phase 5 and is not a native platform geofence. Separation Guard settings do not activate background BLE discovery until physical-device measurements and independent anti-stalking review satisfy the existing BLE gate. Android/iOS may suspend work, suppress notifications, revoke permissions or stop the app.

Protection health distinguishes server-known consent/MFA/recovery-code/sync state from client-reported OS permission and battery restrictions; client reports can be missing or stale. App PIN and biometrics gate in-app screens/actions only. They cannot prevent force shutdown, app removal, recovery-mode access, or factory reset.

## Exit gate

Required backend migration and authorization/revocation/expiry tests pass against PostgreSQL and Redis; native builds and platform tests pass on supported toolchains; emergency snapshots are verified for owner/contact/epoch/consent isolation; user-facing unavailable and stale states are reviewed; residual BLE, push and platform scheduling limitations are explicit.

## Verification evidence

`python -m compileall -q backend/app backend/tests database/alembic/versions` passed. The focused offline backend selection passed 17 tests, including managed-extension eligibility; documentation validation passed for 182 documents and 855 relative links. Android `:app:assembleDebug :app:testDebugUnitTest` passed, including the 31-route catalog and four JVM tests. Alembic history resolves through `0005_smart_security_rescue`; the migration was not applied. OpenAPI generation confirmed the new MFA, rescue, contact-acceptance and protection-health routes. The Phase 12 database-backed integration test is authored and collected, but was not executed: the Compose environment lacks required database configuration. No Swift/Xcode compiler, iOS simulator, or physical-device tests are available in this Windows workspace. See [project status](../../STATUS.md) and [API tests](../testing/API_TESTS.md).

## Deferred release-readiness work

Independent security/privacy review, legal/store-policy review, load and restore drills, accessibility/localization sign-off, SBOM review and release decision remain open. Phase 13 is underway and records these shared release gates in [Phase 13](PHASE_13.md); this does not close the Phase 12 runtime validation listed above.
