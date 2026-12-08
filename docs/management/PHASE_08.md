# Phase 08 - Online device recovery

**Status:** In progress; PostGIS-backed signed location ingestion/history, telemetry, retention-on-ingest and owner Lost Mode state are implemented. Platform delivery, push, command acknowledgement and device coverage remain unverified.
**Authorized scope:** Online device recovery supersedes the earlier Phase 08 BLE feasibility plan. BLE protocol research remains deferred and unassigned. Do not begin Phase 09.
**Requirements:** TB-010-TB-013, TB-022-TB-023 and TB-044 retain their canonical acceptance criteria in [REQUIREMENTS.md](../../REQUIREMENTS.md).

## Tasks

| Task | Work | Reviewable output |
| --- | --- | --- |
| P08-01 | Store GPS observations as PostGIS geography with owner-scoped history | Indexed geography records, accuracy, observed/received times, freshness and retention pruning |
| P08-02 | Authenticate reports with current installation key, ownership epoch and location consent | Signature over canonical payload, owner/installation/epoch and OS consent checks, rate limits and audit rows |
| P08-03 | Add owner view APIs for last-known evidence and telemetry | No-store owner access, stale indicators, battery/charging/network age |
| P08-04 | Add owner Lost Mode state and supported capability status | Durable requested state, honest unacknowledged state; unsupported ring remains unavailable |
| P08-05 | Add recovery failure/security tests and platform cadence guidance | Integration cases for network, GPS, restart, background limits, revocation, low battery, reconnect and cross-owner denial |

## Implemented

`POST /api/v1/devices/{id}/locations` validates geographic ranges, accuracy, observation time, telemetry values, current account ownership and epoch, active installation/key, active installation and account location consent, and a P-256 signature over a canonical representation. It applies account/device/IP rate limits, stores a PostGIS SRID 4326 geography point, prunes expired observations for the reporting device, and writes audit/event records. `GET .../locations` returns owner-only history with observed time, receipt time, source, accuracy, freshness, retention days and latest battery/charging/network report. `PUT .../lost-mode` changes owner-authorized durable state and clearly reports acknowledgement as false.

Coordinates are sensitive. PostGIS supports geographic queries; production must use encrypted database/storage volumes, TLS and restricted access. Audit records intentionally avoid coordinate payloads. Retention currently prunes on new ingests and limits history reads; an operational periodic purge job is still needed for inactive devices.

## Limits and deferred capabilities

A user web request cannot retrieve GPS directly from a phone. An enrolled device app must submit an authorized signed observation while iOS/Android, permissions, consent, power and connectivity permit. Reports are best effort and adaptive client cadences are platform policy, not a five-second guarantee. The API does not implement push delivery, remote ring command issuance/acknowledgement, offline BLE sightings, safe-zone rules or emergency dispatch. Lost Mode state is persisted but no app command reconciliation channel exists yet. Never label an observation live solely because it is the latest stored item; use server freshness and timestamps.

## Exit gate

Phase remains open until database migration and API tests pass, retention has an operational purge schedule, mobile queue synchronization/report cadence is validated through restart/background/permission/network fault tests, and unauthorized cross-owner/epoch/key/consent attempts are rejected in integration tests. No production rollout is authorized.

## Verification evidence

On 2026-12-01 Python compilation succeeded for backend sources/tests and the PostGIS migration. API/database tests and migration execution are pending in this workspace; no passing integration result is claimed. See [online recovery](../recovery/ONLINE_RECOVERY.md), [database PostGIS design](../database/POSTGIS_DESIGN.md), and [API tests](../testing/API_TESTS.md).
