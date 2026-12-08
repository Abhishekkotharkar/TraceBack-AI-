# Remaining limitations

These items remain open after the Phase 13 source review. They must be read alongside the status of earlier phases; authorization of Phase 13 does not imply that earlier work passed its exit gates.

## Runtime and integration

- No reachable PostgreSQL/PostGIS or Redis service was available for migrations or API integration. The complete backend run had four service-dependent failures at Redis connection setup.
- No active APNs/FCM delivery, SMS provider, Google OIDC linking, Apple identity verification, CEIR API, telecom operator integration, external retailer registry, enterprise vendor adapter, or manufacturer-level protection integration exists.
- Website auth/device BFF paths exist; admin and most recovery/ownership views remain incomplete or preview-only. iOS source has not been compiled. Android has no connected physical device verification.
- Offline BLE scan/advertisement, rotating identifier relay, fake sighting detection, two-device measurement and anti-stalking protocol validation are not implemented.

## Security and privacy

- Security coverage is partial. Full BOLA/IDOR, CSRF, SSRF, injection, XSS, spoofing, admin misuse, replay, deletion and log-integrity exercises have not all been run.
- Account deletion, complete retention enforcement and tombstone replay after restoring old backups are not proven. Privacy and terms are drafts.
- No production KMS, secret manager, key rotation/escrow process, immutable audit sink, encrypted backup, tested restore, production monitoring, incident paging or access review exists.
- Stored location, device identifiers and ownership/evidence records are high-impact data. Current code-level access controls require live database-backed testing and independent review.
- Manual IMEI and document checks do not establish legal title. There is no access to telecom tower location. A normal app cannot track a deleted installation, powered-off phone, or later buyer without eligible authorized system enrollment.

## Release, performance and legal

- iOS Xcode build, signing and platform tests need macOS and Apple developer credentials. Android signing identity and an approved API hostname are not supplied.
- No load profile, query plan benchmark, GPS overhead, battery measurement, BLE reliability, offline sync recovery, network fault test, restore drill or rollback drill is available.
- Accessibility and Hindi/Marathi critical-flow translations have not received review.
- Indian counsel must identify the operator/data-fiduciary/processor roles, applicable DPDP commencement dates, retention/rights/grievance process, messaging/telecom duties and any additional state/sector rules for the launch model. No legal advice or compliance certification is provided.
- Google Play Data Safety/account deletion and Apple App Privacy/account deletion declarations must be completed against final behavior. Store approval is not guaranteed.
- Docker/Nginx configuration was not runtime-tested; production TLS certificates, host, trusted proxy range, secret store, backups, monitoring, CI/CD, SBOM/signing, rollout owner and support process are unresolved.

The current release decision is **no-go**. See [production readiness](../devops/PRODUCTION_READINESS.md) and [Phase 13](PHASE_13.md).
