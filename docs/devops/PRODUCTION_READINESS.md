# Production readiness

**Decision: No-go.** This repository can build local development artifacts, but it is not ready to process real user accounts, IMEIs, locations or recovery evidence. No production deployment or store submission was performed.

| Area | State | Evidence or blocker |
| --- | --- | --- |
| API/container | Staging API verified; container unverified | FastAPI runs natively as a restricted systemd service on loopback; public live/readiness checks returned 200. Docker image/runtime validation remains unavailable. |
| PostgreSQL/PostGIS and Redis | Staging services active; production not ready | Isolated `traceback` database is at migration `0007_unverified_contact_phone`; Redis and PostgreSQL bind to loopback. No encrypted backup, restore or failure drill verified. Existing `jarvis` database was not changed. |
| Nginx/HTTPS | Staging edge verified; production not ready | Oracle VM at `STAGING_HOST_OR_IP` proxies API/health over a publicly trusted six-day IP certificate; external curl verified HTTPS and HTTP-to-HTTPS redirect. Certbot timer is enabled, but its renewal dry run did not complete. |
| Client IP and rate limits | Proxy contract documented/configured | Nginx overwrites `X-Forwarded-For`; API trusts only fixed proxy IP in edge profile. Validate deployed network addresses before use. |
| Secrets | Not production-ready | No KMS/secret manager, rotation, escrow or production secret values supplied. Keep `.env.traceback` local and excluded from Git/Docker context. |
| API authentication | Staging email/password flow verified; partial overall | Synthetic registration/login and authenticated owner-device list passed; account was deleted. No external OTP delivery or OIDC production credential exists. |
| Admin/retailer integration | Partial | API-backed retailer checks exist; admin/user surfaces and several routes remain previews/unavailable. |
| Notifications | Not integrated | No APNs/FCM credentials, delivery service or acknowledgement pipeline. |
| Recovery/transfer/BLE | Partial/blocked | Backend source includes recovery/transfer pieces; integration not run. Offline BLE relay is absent. |
| Backups/deletion | Not ready | No encrypted backup job, restore drill, deletion tombstone replay or account deletion contract. |
| Monitoring/error reporting | Not ready | No configured metrics, traces, alert routing, privacy-reviewed telemetry or on-call handoff. |
| CI/CD/provenance | Not ready | No validated pipeline, SBOM/signature/provenance or immutable artifact promotion evidence. |
| Android release | Not ready | Release build now requires a configured HTTPS API URL. Signing key, store forms and supported-device release matrix are absent. |
| iOS release | Not ready | Xcode project generation/build/signing/device tests not run; production URL remains a documented placeholder; APNs/store metadata incomplete. |
| Web release | Not ready | Lint, production build and five E2E cases passed on updated dependencies; production host, CSP/security-header review, monitoring and deployment topology absent. |
| Legal/store review | Not approved | Privacy/terms are drafts; Indian counsel and accurate Google/Apple disclosures are pending. |

## Required before reconsideration

1. Run tests and migrations against disposable PostgreSQL/PostGIS and Redis; exercise backup restore and deletion replay.
2. Build and test iOS on supported Xcode/macOS; execute Android and iOS device lifecycle tests, including permissions and battery constraints.
3. Run a reviewed security test plan and independent abuse/insider review; send audit events to a restricted tamper-resistant sink.
4. Configure HTTPS, certificates, KMS/secret manager, hardened network policy, backups, alerting, support ownership, rollback and migration controls.
5. Implement and verify deletion request paths and retention behavior; finalize privacy notices, Google Play Data Safety/account deletion and Apple App Privacy/account deletion declarations against actual processing.
6. Complete accessibility/localization, dependency/license review, SBOM and release artifact provenance.
7. Obtain separate explicit approval before any production deployment or public app release.

Related: [deployment](DEPLOYMENT.md), [Docker setup](DOCKER_SETUP.md), [environment config](ENVIRONMENT_CONFIG.md), [rollback](ROLLBACK.md), and [Phase 13](../management/PHASE_13.md).

## Remediation update - 2026-12-11

The source tree now contains separate PostgreSQL bootstrap/migration/runtime roles for a fresh database, migration revision `0013_append_only_audit`, a schema-version readiness check, fail-closed optional Twilio delivery, same-origin web authentication redirects, browser headers, disabled public admin preview, CI checks, Dependabot update configuration, web/backend CycloneDX SBOMs, and an `age`-encrypted dump/isolated restore workflow. These are repository changes only; none was deployed or applied to the existing VM/database.

Current verification is summarized in [the security audit](../recovery-intelligence/FINAL_AUDIT.md). Production stays **NO-GO**: Docker/PostGIS/Redis integration could not run because the local Docker Desktop engine is unavailable; migration 0013 was not applied; current live routes still redirect to `localhost:3000` and expose the old admin preview; no volume encryption, cloud secret manager, external immutable audit sink, monitoring/alerts, SMS/push credentials/delivery checks, backup restore drill, signed release provenance, or physical location/background test is evidenced. `npm audit` and `pip-audit` report no known findings for the audited web/backend manifests. Android unit tests and lint pass with outstanding warnings; iOS/macOS remains unbuilt.
