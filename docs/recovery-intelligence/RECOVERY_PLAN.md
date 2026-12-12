# Recovery Intelligence Engine plan

**Scope:** OSIRIS reference audit and RIE Phases 1–8: map, authorized location, history, best-effort realtime updates, consent-based safe zones, remote recovery controls, an evidence-grounded recovery assistant, and offline BLE feasibility research. RIE Phase 8 is documentation/research only; it does not enable or implement a tracking mode. No production deployment is authorized.

**Delivery state:** Phases 1–5 have recorded source and verification status below. Phase 6 remote command source work is present but remains partially verified per AT-052; it is unchanged here. RIE Phase 7 assistant API and owner web UI are implemented in source with no migration. For Phase 7, web lint/type/build and backend syntax compilation passed; automated tests, API/PostGIS runtime integration and configured Ollama behavior have not been run. RIE Phase 8 research documentation is delivered; no BLE scan/advertise or report-relay code was added, and no physical-device or battery results exist. Physical-phone checks, push delivery and production SMS remain unverified; no deployment was performed.

## Workspace audit

The repository was clean on branch `dev` before this work. Existing relevant pieces are:

| Area | Classification | Evidence and limit |
| --- | --- | --- |
| Web recovery portal | Partially implemented | `apps/web/app/location` renders the owner QA viewer; its QA API routes are development-only and loopback-only. The general dashboard remains a prototype. |
| Web map | UI placeholder | `components/recovery-map.tsx` is an illustrative CSS map used with explicit sample labels; the owner viewer previously linked out to OpenStreetMap. No browser MapLibre dependency existed. |
| Web authentication | Implemented but not production-complete | OTP BFF routes issue HttpOnly cookies. The password/QA account path is isolated for development. No production SMS delivery is configured. |
| Web device list | Implemented | `/api/devices` forwards the bearer cookie to FastAPI and rotates refresh credentials. It is no-store. |
| Web location BFF | Missing for normal sessions | A loopback QA route exists. No normal-session BFF route for location history existed at audit time. |
| FastAPI location service | Implemented; integration evidence depends on services | `GET /api/v1/devices/{device_id}/locations` checks current ownership, returns current-epoch PostGIS reports, accuracy, observation/receipt times, source and server freshness, and writes an audit record. No new backend endpoint is needed for map rendering. |
| PostGIS | Implemented | `locations.point` is SRID 4326 geography, with device/time indexing and current-epoch filtering in the API. |
| Redis | Implemented dependency | Rate limits are Redis-backed. Backend integration tests need PostgreSQL/PostGIS and Redis. |
| Android MapLibre | Implemented in source | The Android renderer uses MapLibre Native and OpenFreeMap Liberty. Physical validation is recorded separately in mobile test/status documents. |
| iOS map | Not implemented | No web-map parity is implied. |

## Baseline before implementation

Workspace: Windows, Node `v24.16.0`, npm `11.19.0`, Python `3.12.10`; web dependencies were already installed. Docker Desktop's Linux engine was unavailable.

| Command | Result |
| --- | --- |
| `npm run lint` (apps/web) | PASS, exit 0 |
| `npx tsc --noEmit` (apps/web) | PASS, exit 0 |
| `npm run test:e2e` (apps/web) | PASS, 8 tests, exit 0 |
| `npm run build` (apps/web) | PASS, Next.js 15.5.29, exit 0 |
| `python -m pytest backend/tests/test_location_recovery.py -q` | PASS, 3 tests; one existing Pydantic deprecation warning |
| `python scripts/test_backend.py` | NOT RUN: Docker daemon unavailable. Runner exited 1 at Docker image/build startup; no backend suite ran. Runner reported scoped cleanup did not finish because the daemon was unavailable. |

## Delivery stages

### RIE Phase 0 - audit and design

- Record the existing UI/API/database state and test baseline.
- Inspect OSIRIS license, map component coupling, tile/map controls, and dependency tree.
- Define privacy, authorization, map-provider, and UI rules in this directory.
- Keep requirements in [REQUIREMENTS.md](../../REQUIREMENTS.md) and decisions in [architecture decisions](../architecture/ARCHITECTURE_DECISIONS.md).

### RIE Phase 1 - advanced recovery map

- Add MapLibre GL JS to the existing Next.js app, loaded client-side only.
- Render the selected device's newest API-returned owner-authorized location; never render a coordinate fixture outside tests/development.
- Show accuracy as an uncertainty area, timestamps and server freshness outside the canvas.
- Provide zoom/rotation, center, fullscreen, light/dark style and perspective controls, responsive sizing, loading and error states.
- Make the tile-provider disclosure visible before the user loads map tiles. Preserve style-provided attribution.
- Keep recovery access on the existing QA owner viewer in this phase; a production OTP/BFF recovery route remains a separate integration gate, not an auth bypass.

### RIE Phase 2 - authenticated web recovery integration

- Implemented the normal-session location BFF backed by existing HttpOnly access/refresh cookies; the page renders no location before API authorization.
- Added owner/non-owner, invalid/missing device, missing/stale report, current-epoch and revoked consent/permission checks against disposable PostgreSQL/PostGIS/Redis. Added BFF and browser tests for session renewal, no-store denials, report selection, telemetry and clearing revoked/offline views.
- Complete SMS delivery, security review, deletion/retention operations, support and production-readiness blockers before production use.

### RIE Phase 3 - history and movement timeline

- Add account-level owner retention choices of 1/3/7 days with a seven-day maximum and immediate active-store purge when shortened.
- Extend the authorized history endpoint with timezone range filters and keyset pagination over capture time/UUID; scope every page to current owner, current epoch, permitted installation and active consent.
- Add owner deletion of current-epoch location/telemetry rows (available after consent revocation), audit writes, and active-store versus backup-expiry disclosure.
- Extend the current owner recovery view with date filtering, chronological fix timeline, start/end markers, reported accuracy and discrete recorded-fix playback. Never interpolate positions or describe the connector as a verified route.
- Add migration and automated coverage for pagination, bounds, retention, deletion and cross-account denial.

### RIE Phase 4 - best-effort realtime phone location updates

- Mint one-use device-scoped WebSocket tickets through the authenticated owner API; authenticate WSS via a first-frame ticket and exact browser-Origin allowlist. Never put credentials in the URL.
- Publish location-available metadata to Redis only after the signed location transaction commits; treat Redis pub/sub as lossy hints and fetch coordinates from the owner-authorized REST API.
- Recheck the session, token expiry, current owner/epoch, account consent and active installation permission at handshake, on a short interval, and before each hint. Close on revocation or ownership change.
- Deduplicate offline retries with stable event IDs signed by the installation key and a PostgreSQL installation/event uniqueness constraint. Keep the existing encrypted Android queue/WorkManager and server-side consent validation.
- Add web reconnect with exponential backoff plus slow polling anti-entropy fallback. Use the existing Android foreground notification, permission gates and adaptive requested cadence; no exact interval, automatic remote start or continuous tracking guarantee.
- Add integration tests for expired/reused tickets, cross-account denial, delivery metadata privacy, token/session expiry, ownership change, consent withdrawal, disconnect/reconnect, lost pub/sub events and duplicate queued reports.

### RIE Phase 5 - consent-based safe zones and security alerts

- Add owner/current-epoch scoped safe-zone CRUD with at most 20 zones per device, 100–50,000 m radius, entry/exit in-app notification preferences, explicit disable/delete and audit events.
- Add MapLibre click-to-select and typed-coordinate center selection in the authenticated owner portal. Disclose tile-area visibility before loading provider tiles. Native mobile safe-zone screens remain unimplemented.
- Evaluate only new signature-verified location reports after existing owner/epoch/consent/installation checks. Suppress stale reports, reports >30 seconds in the future and reports with >200 m accuracy; require the entire accuracy circle to be on one side of the radius.
- Establish first-fix baseline without alert; ignore boundary-uncertain and out-of-order fixes. Geometry/radius edits and re-enable reset the baseline. Persist unique event and optional in-app notification in the same transaction.
- On consent withdrawal, atomically disable every enabled zone for that owner and reset its baseline. Regrant does not auto-resume. Retain events only while their source location remains within selected location retention.
- Test geometry uncertainty, staleness, future and out-of-order timestamps, duplicate reports/notifications, zone CRUD authorization, consent revocation, retained alert reads and notification preference behavior with pure and PostGIS integration tests.

## RIE Phase 7 - evidence-grounded recovery assistant

- Add a normal-session owner endpoint and same-origin web BFF that recheck current ownership epoch and rate-limit every request. Read retained location/history/telemetry only with active account location consent and an active installation permission record; return no location data otherwise.
- Assemble responses with deterministic rules from authorized saved records. Distinguish phone observation from server receipt, saved point from live position, unknown connectivity, recorded history from any inferred route, and reported accuracy from certainty. Never infer current OS permission from a grant record.
- Allow optional Ollama only when the owner opts in per request and the server is explicitly configured for a local/private Ollama URL. Send only the bounded question for an allow-listed intent; use deterministic rules on any error. No hosted provider, model-authored answer, or tool execution.
- Provide an owner-only assistant UI and a separate explicit incident-summary download action. Include current authorized server evidence and limitations; do not submit the report or execute commands.
- Acceptance is tracked by TB-053/AT-053. Phase 7 source exists, but its test, integration and physical-device evidence remains outstanding; do not call the phase production-ready based on source alone.

## RIE Phase 8 - offline recovery feasibility research

- This phase is separate from the master plan's Phase 08 online recovery. It produces research documentation only; no platform scan/advertise code, relay API, feature flag, or production setting is added.
- Current Android and iOS source only inspects Bluetooth readiness. The `offline_sightings` database model is not an implemented upload/recovery service: there is no authenticated sighting endpoint, end-to-end protocol, deduplication/replay defense, or physical-device result.
- The feasibility report compares Android/iOS advertising and scanning roles, runtime permissions, background delivery, interoperability, helper location, battery measurement, and anti-stalking detection boundaries. A target must be enrolled and explicitly opted in before loss; an offline target cannot receive a command to begin advertising.
- The threat model and prototype plan keep identity resolution, encryption/key lifecycle, retention, opt-out and abuse controls as review gates. No custom cryptography or use of Apple Find My / Google Find Hub networks is assumed.
- Proposed measurable criteria are exploratory and explicitly non-normative until product/security/privacy owners approve them and update the canonical register. All BLE acceptance evidence remains NOT RUN.
- See [feasibility](OFFLINE_FEASIBILITY.md), [threat model](OFFLINE_THREAT_MODEL.md), [prototype plan](OFFLINE_PROTOTYPE_PLAN.md), and [test criteria](OFFLINE_TEST_CRITERIA.md). This research informs TB-022 through TB-024 and AT-022 through AT-024.

## RIE Phase 1 acceptance

See [RECOVERY_RULES.md](RECOVERY_RULES.md) and requirement TB-048. The map must not fabricate location, claim it is current when stale, or report tracking while the phone is disconnected. If the authenticated API returns no location, the UI must show `Not synced` and omit the map marker.

## Open questions and blockers

- The normal-session recovery routes are implemented. Production SMS delivery, deployment validation and physical phone/browser checks remain external gates.
- The configured tile provider is a public service without an SLA. Any replacement style must carry valid source attribution and pass privacy/terms review.
- Docker was unavailable at the Phase 1 baseline; Phase 2 started Docker Desktop and completed the isolated backend suite.
- Production remains no-go per [production readiness](../devops/PRODUCTION_READINESS.md).

## Phase 1 verification

- `npm run lint`: PASS.
- `npx tsc --noEmit`: PASS.
- `npm run test:e2e`: PASS, 10 tests. The map test verifies the tile disclosure gate, stale report label, accuracy display, that provider style requests do not contain the test device ID or precise coordinates, and the empty-report state. The first full rerun exposed an ambiguous heading selector; it was narrowed to an exact match, after which the targeted test and complete suite passed.
- `npm run build`: PASS, optimized Next.js production build.
- `npm audit --omit=dev`: PASS, zero production dependency vulnerabilities reported.
- Full `npm audit`: reports 6 development-tool dependency advisories (1 low, 5 moderate) in the ESLint dependency tree (`glob` through `rimraf`/`flat-cache`/`file-entry-cache`, and nested `minimatch`). The suggested `--force` remedy upgrades ESLint to a breaking major version. No forced dependency upgrade was applied; schedule a reviewed toolchain update. Production dependency audit remains clean.
- `python scripts/verify_docs.py`: PASS, 197 Markdown files and 953 relative links checked; 48 requirements, 48 acceptance cases, 14 phases and 79 phase tasks are consistent.
- `python -m pytest backend/tests/test_location_recovery.py -q` baseline: PASS, 3 tests. The isolated Docker-backed backend suite remains unavailable because the Docker daemon was not running; it was not rerun after the web-only change.
- Physical Android/iOS validation and authenticated production web recovery: NOT RUN / unavailable in this scope.


## Phase 2 verification

- `python scripts/test_backend.py`: PASS, 49 tests, two existing dependency warnings; existing migrations applied to a fresh `traceback_test` PostGIS database and the disposable stack was removed. Tests exercise real auth, verified QA enrollment, key proof, signed upload, second owner session, non-owner denial, no/stale data, out-of-order arrival, permission and consent withdrawal, and ownership-epoch filtering. Reports use synthetic coordinates only.
- `npm run test:e2e`: PASS, 16 tests: 13 browser cases plus three BFF tests using a local upstream fixture. No real phone coordinates or customer accounts used.
- Initial failures fixed: the pre-existing registration test opened a DB pool after lifespan shutdown, causing a different-event-loop failure in the new integration test; it now disposes the cleanup pool. The anonymous test now clears test signup cookies, and browser selectors distinguish the app alert from Next.js's route announcer.
- Physical-device collection and actual production SMS: NOT RUN. This work verifies signed synthetic ingestion/API reads, not hardware GPS operation or public deployment.

## Phase 3 status

Implemented in the existing FastAPI/PostGIS backend and normal-session/isolated-QA web views. Lint, TypeScript, Next.js build, docs verification and 3 existing backend unit tests passed. All 18 Playwright cases reported `ok`; the runner did not exit after the last case and was interrupted, so the command exit status is not clean. Docker-backed integration tests and migration execution were NOT RUN because the Docker Desktop engine was unavailable. Physical-device, backup-restore replay and production checks are also NOT RUN. The feature remains incomplete until database integration and restore/deletion evidence pass. No deployment is authorized by this phase.

## Phase 4 status

Source changes add signed stable report IDs, PostgreSQL duplicate prevention, post-commit Redis hints, one-use origin-checked WebSocket tickets, periodic session/owner/consent/permission/key revalidation, a metadata-only event channel, web exponential reconnect, and 90-second polling fallback. Android continues its existing consent-gated visible foreground session and encrypted WorkManager retry queue with adaptive requested intervals. Focused backend unit tests (14) and Android JVM tests passed; web lint, TypeScript and optimized build passed. Nineteen mocked E2E cases reported `ok`, but Playwright's Windows runner/browser teardown did not return a clean exit. Docker Desktop's Linux engine was unavailable, so migration 0009 and active WebSocket/Redis/PostGIS integration tests were NOT RUN. Physical Android and remote browser validation are NOT RUN. Phase 4 remains incomplete pending those checks; no production deployment is authorized.

## Phase 5 status

Safe-zone API/model/migration source and the authenticated owner web panel are implemented. Nine geometry classification cases plus the model inventory test pass. Web lint, TypeScript, optimized build and seven focused Playwright BFF tests pass. Consent withdrawal is serialized with zone writes, uploads and geofence alert reads; it disables zones without silently re-enabling them later. Entry/exit alerts use fresh signed fixes and accuracy bounds; notification rows are durable in-app records, not OS push delivery. The signed PostGIS/API integration suite and migration 0010 were NOT RUN because Docker Desktop's Linux engine is unavailable. Physical Android/iOS geofence behavior and push delivery are NOT RUN. Phase 5 remains partial pending database/API integration verification; no deployment is authorized.
