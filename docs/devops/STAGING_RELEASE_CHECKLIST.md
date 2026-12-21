# Staging release checklist: `/demo` and `/location`

## Current preflight - 2026-12-20

Authorized read-only SSH access succeeded to the existing Oracle staging VM. The active symlink still targets `/srv/traceback-web/releases/20261213-1`; `20261213-2` remains an incomplete candidate and must not be activated. Web, API, PostgreSQL, Redis and Nginx were active; API readiness returned 200. Staging database revision is `0007_unverified_contact_phone` and PostGIS is installed. The current API contract supports basic owner sign-in, devices and saved locations, but lacks the newer command, address, safe-zone and advanced-history operations. This release is web-only: set `TRACEBACK_WEB_BASELINE_API=1` in the web service environment so unsupported controls are clearly unavailable. Retain the prior web release and an environment backup. No API migration is authorized by this checklist.

Source now builds an immutable Linux standalone artifact in CI after web tests. A focused synthetic baseline-view browser check, TypeScript and lint passed locally. The CI artifact and checksum, remote web environment backup, activation and external smoke checks are pending. Production remains NO-GO; the public hostname is staging only.

Status: **deployment incomplete; staging unreachable from this workstation** (2026-12-13, approximately 22:54 IST). The user authorized deployment, but no release activation occurred. Candidate `20261213-2` contains an incomplete build and must not be activated. The last verified active symlink was `20261213-1`. SSH banner exchange and HTTPS requests now time out; recover through the authorized Oracle console and inspect processes/logs before continuing. Local SSH interruption did not verify remote process termination. Future artifacts must be built outside the 952 MiB website VM, checked, and uploaded with a checksum. This web release does not authorize a database migration.

## Current difference

Workspace source contains an isolated synthetic `/demo` and an anonymous route guard for `/location`. Read-only HTTPS probes on 2026-12-13 observed `/demo` **404**, `/location` **200**, `/download` **200**, `/dashboard` **307** to the same-origin `/login`, and unauthenticated `/api/devices` **401**. Thus the demo and route guard have not reached staging. The staged response for `/location` was not authenticated; no owner data was requested. Staging CSP frame ancestry, DENY framing, no-referrer, HSTS and nosniff headers were present.

Workspace branch `dev` is at commit `6e6c75d` with uncommitted source and documentation changes. It is not an immutable release artifact and must not be deployed directly. The latest deployment record says staging database migration head `0007_unverified_contact_phone`; this is historical evidence only. Current staging database head was **not queried** in this audit. Source Alembic head is `0013_append_only_audit`.

## Pre-deployment gates

1. Review the exact diff and make a clean, reviewed staging commit. Confirm no `.env`, `confidential/`, production records, real location trails, signing keys or credentials are included.
2. Build the web artifact from that commit with locked dependencies. Record commit, build logs, artifact checksum, environment variable names (never values), and previous release path.
3. Using the authorized staging operator session, query `alembic current` and `alembic heads` read-only against the **staging** API/database. Record the database and revision. Stop if the database identity is ambiguous, a revision is behind the required API, or migration state is dirty.
4. This web-only `/demo` and middleware release introduces **no database migration**. Do not run `alembic upgrade` as part of this route deployment. If a separate approved API release needs migrations, review those revisions independently, rehearse from the staged current revision using the disposable PostgreSQL/PostGIS harness, and obtain a separately approved migration window.
5. Before any separately authorized migration, create a consistent encrypted database backup using the operator's secret-managed `.pgpass`/vault path (not a command-line password), verify the backup checksum and restore it into an isolated database. Record backup ID, timestamp, schema head and restore evidence without including credentials or customer data in this repository.
6. Confirm the configured canonical `TRACEBACK_WEB_ORIGIN` equals the HTTPS staging origin and the reverse proxy forwards the external HTTPS scheme. Keep `/qa-location` and `/api/qa/*` unavailable in the public process.

## Deployment and smoke checks (staging only, after approval)

Deploy the immutable web artifact using the existing release/symlink procedure in [deployment](DEPLOYMENT.md), retaining the prior release and environment backup. Restart only the web service. Do not modify API, Nginx, database, OTP provider, Android release or production infrastructure for this web-only change.

Verify externally:

- `/demo` is 200 and labels the complete experience synthetic; browser network inspection shows no owner/QA API call, no session cookie and no third-party map/tile request.
- Anonymous `/location`, `/dashboard`, and `/admin` redirect to the same-origin sign-in. No owner/device/location field appears in anonymous HTML.
- `/download` remains 200; `/api/devices` remains 401 without authentication; QA routes remain 404.
- CSP (`frame-ancestors 'none'`), X-Frame-Options `DENY`, Referrer-Policy `no-referrer`, HSTS and `nosniff` remain present and consistent.
- Authenticated owner/non-owner isolation and consent revocation are verified only with approved disposable staging accounts/devices. Never use this checklist to request a personal phone's location.

## Rollback

If route, authentication, security-header or demo-isolation checks fail, point the web `current` symlink back to the exact prior immutable release recorded before deployment, restore only that release's prior web environment backup if needed, restart the web service, then repeat anonymous route/API and security-header smoke checks. Do not revert or roll back database ownership epochs, audit rows, consent or command records.

Because this route release has no schema change, no database rollback is expected. If a separately approved migration has occurred, application rollback is allowed only if the prior API is compatible with the current schema. Otherwise disable the affected feature and use the reviewed forward-repair plan; restore the verified encrypted backup only under the separate database recovery procedure, including deletion/revocation replay and authorization checks. Never run destructive `alembic downgrade` or restore a backup over live data as an improvised rollback.

## Not currently cleared

The current handset is CPH2691 / Android 17 / API 37, with public app 0.6.1 installed. It remains unchanged. ADB can see the device, but `127.0.0.1:8102` is not listening in this workspace. OTP delivery, test-owner enrollment, consented cloud location sync, history, ring execution/acknowledgement and offline replay are not physically verified. Production provider and database controls are not verified here. These gaps do not block preparing the static web artifact, but they do block claiming full recovery readiness or starting the gated RIE 2.0 work.
