# Recovery Intelligence Engine API

## Existing source of truth

FastAPI already exposes:

```http
GET /api/v1/devices
Authorization: Bearer <short-lived access token>
Cache-Control: no-store
```

The API returns only devices owned by the current account. For a selected returned UUID:

```http
GET /api/v1/devices/{device_id}/locations?limit=50
Authorization: Bearer <short-lived access token>
Cache-Control: no-store
```

FastAPI checks current ownership, checks current account consent and active installation permission, filters to the current ownership epoch, permitted installation and retained history, applies account/device/IP rate limiting, records an audit event, and returns:

```json
{
  "items": [
    {
      "latitude": 0.0,
      "longitude": 0.0,
      "accuracy_m": 20,
      "observed_at": "server-returned timestamp",
      "received_at": "server-returned timestamp",
      "source": "fused",
      "fresh": false
    }
  ],
  "latest_telemetry": null,
  "retention_days": 7,
  "max_retention_days": 7,
  "next_cursor": null
}
```

The numeric values above describe schema shape only and are not usable coordinates or fixtures.

## Browser boundary

- The browser must never receive a long-lived refresh token or call FastAPI directly with a token in a URL.
- The Next.js server route uses the existing HttpOnly access/refresh cookies and `proxyAuthenticatedJson` helper, no-store caching, origin checks for mutations, and generated request IDs.
- The FastAPI endpoint remains the authority for owner/epoch checks. The UI cannot authorize a device by accepting its ID from the browser.
- Clear displayed device and location data when session refresh returns 401.
- QA routes remain development-only, loopback-only and are not a production location API.

## Phase 2 implementation

`GET /api/devices` and `GET /api/locations?device_id=<UUID>` use the normal HttpOnly session and existing refresh rotation. The browser never handles tokens. A UUID only selects a resource; FastAPI enforces authorization. Invalid UUIDs return 422, unauthenticated requests return 401, non-owner or nonexistent devices return the same 404, and withdrawn/missing consent or installation permission returns 403 with `location_consent_required` or `location_permission_required`. All BFF responses are no-store. `POST /api/auth/logout` uses the existing server logout endpoint and clears cookies at their original paths.

The additive API fields `server_time`, `stale_after_seconds`, `connection_status` and telemetry `received_at` use existing stored data. Connection status is `unknown`: a location upload is not a live heartbeat. Network, battery and charging are timestamped snapshots, not assertions of current availability. No database migration is required.

Reads and uploads serialize with consent changes through the existing account row and ownership locks. Following committed withdrawal, subsequent reads and uploads are denied. Current consent is account-wide in the existing model; installation permission additionally restricts the selected phone. Location and telemetry both obey retention and current ownership/installation filters.

The viewer clears prior reports on selection, failed refresh, 401/403/404 and browser disconnection. It refreshes manually, on visible-page resume/reconnection and every two minutes while visible. There is no push revocation channel: already delivered browser data cannot be recalled instantly; the next authorization check clears it. Local freshness ages without further uploads. Android OS permission changes are unknown until the handset reports them.

QA fallback remains development-only and uses its separate cookies/API. Production login opens the existing phone OTP path and production recovery never falls back to QA. SMS delivery must be configured before using that login in a shared environment.

## Phase 3: history, retention and deletion

`GET /api/v1/devices/{device_id}/locations` also accepts optional timezone-aware ISO `start_at` and `end_at` timestamps, `limit` (1–200, default 50), and an opaque `cursor`. Start must precede end, the range cannot include the future, and the start cannot predate the retained window. Results are ordered by `observed_at DESC, id DESC` and include item `id` and `next_cursor`; the cursor is a time/UUID keyset and conveys no authorization. The normal owner, epoch, installation, consent, permission and retention filters apply to every page.

The owner preference is account-wide and selectable as 1, 3 or 7 days (default 7, maximum 7, additionally bounded by deployment configuration). The response returns both `retention_days` and `max_retention_days`. `PUT /api/v1/devices/{device_id}/locations/retention` accepts `{"retention_days": 1|3|7}` and requires current ownership. Shortening the setting immediately deletes older active location and telemetry records for all of the owner's currently owned devices.

`DELETE /api/v1/devices/{device_id}/locations` deletes location and telemetry rows for the selected device's current ownership epoch. It requires current ownership but remains available after location consent is revoked; reading history still requires active consent and installation permission. Retention updates and deletions are rate-limited, audited, and `no-store`. Deleting active rows is not immediate physical erasure from protected backups; backups expire under their separate lifecycle and must replay deletion records before restore is served.

Playback traverses only saved observations. The map's dashed connector is a visual aid between recorded fixes, not a measured/verified route; no intermediate coordinates are synthesized. Each saved fix retains its capture time, server receipt time and reported accuracy.

## Phase 4: real-time update channel

The owner web client may use `POST /api/v1/realtime/location-ticket` through its same-origin BFF. The request body selects one UUID already authorized by FastAPI. The endpoint requires the current owner, active account location consent, and at least one active current-ownership installation permission. It applies account/device/IP rate limits and returns a random single-use ticket, bound to the current session, device, epoch and access-token expiry, with at most 30 seconds to use it. The access and refresh tokens never appear in a URL or WebSocket frame.

The browser opens `wss://<configured-api-host>/api/v1/realtime/locations` and sends the ticket in its first JSON frame. Configure exact public web origins in `TRACEBACK_WEBSOCKET_ALLOWED_ORIGINS`, and set `NEXT_PUBLIC_TRACEBACK_WS_URL` at web build/runtime to the public WSS endpoint. Nginx routes the WebSocket path to FastAPI with upgrade headers. Missing URL, unavailable ticket/socket, or QA session uses the polling path.

The API sends only `location.available` hints (device UUID and capture timestamp). It does not send precise coordinates; the page fetches current location through the no-store REST BFF after a hint. The socket is bound to one device and checks session validity, token expiry, current owner and epoch, consent and active installation permission at connection, every ten seconds, and before every delivered hint. Revocation/ownership changes close it on the next check. Redis pub/sub is non-durable; the web client reconnects with exponential backoff and performs 90-second anti-entropy polling while visible. A notification can be delayed or missed without losing the saved API report.

New Android reports carry a UUID covered by the installation signature. The encrypted queue preserves the same report body across retries. PostgreSQL uniqueness on installation/event ID prevents duplicate locations, telemetry or events; conflicting reuse returns 409. Older clients without this field remain accepted using a deterministic identity derived from the unchanged signature. The existing Android foreground service keeps its visible notification and requests adaptive 30/60/180-second intervals; Android and the location provider may schedule less often or pause. No exact cadence or uninterrupted service is promised. The existing WorkManager queue remains best-effort and the server rechecks ownership/epoch, installation, signature and consent at upload.

This phase does not enable a server-driven remote start, iOS continuous location mode, FCM/APNs location command, or tracking while offline/reset/powered off. Realtime is a best-effort map refresh of reports the phone has already uploaded.

## Phase 5: owner safe zones and geofence alerts

The authenticated owner can create up to 20 safe zones per device/current ownership epoch, with a name, center, 100–50,000 m radius, enabled state, and separate entry/exit in-app notification preferences. The owner web portal provides MapLibre click-to-select and radius controls after disclosing that the map provider receives the viewed tile area and ordinary network metadata. Coordinate fields provide an alternative. No TraceBack IDs or coordinates are added to tile URLs.

Enabling a zone requires current account location-sync consent and an active proved installation with current key and location permission. Only new signed reports are evaluated. Reports older than the configured freshness threshold, more than 30 seconds future-dated, or accuracy above 200 m do not produce a transition. PostGIS `ST_Distance(geography, geography)` returns meters. A report is definitely inside only when `distance + accuracy <= radius`, definitely outside only when `distance - accuracy > radius`; boundary-overlap uncertainty yields no state change/event. The first definite fix establishes a baseline. Per-zone row locking and the monotonic observed-time watermark ignore out-of-order locations. Changing center/radius or re-enabling resets the baseline to avoid synthetic transitions.

Transition and optional in-app notification rows commit together. A unique zone/source-location/transition constraint and unique notification source event prevent duplicate alerts. Disabling a notification preference suppresses that notification row but retains owner alert history. This is durable in-app event recording only; push delivery/OS notification delivery is not configured. Alert history includes zone name, transition, capture/receipt time, distance and accuracy but no coordinates; it requires the current owner/epoch, active consent and active installation permission and expires with its source location under the owner's <=7-day retention.

Withdrawing location consent disables every enabled zone for that owner and resets its baseline in the same consent transaction. Regrant does not resume monitoring until the owner enables a zone again. Disable/delete remain available after withdrawal. Former owners lose access as soon as the ownership epoch changes. Native Android/iOS safe-zone screens and push delivery are not integrated in this phase. Monitoring happens only when the device sends a new consented signed report.

## Phase 7: evidence-grounded recovery assistant

`POST /api/v1/devices/{device_id}/recovery-assistant` accepts a 2–800 character `question` plus optional `use_local_ollama` and `include_incident_report` booleans. It requires the normal authenticated session, current device owner and ownership epoch. The endpoint applies a 30-per-hour account/device/IP limit, audits the request without storing the question, and returns `Cache-Control: no-store`. The same-origin web BFF at `POST /api/recovery-assistant?device_id=<UUID>` uses the normal HttpOnly session and CSRF/origin protections. There is no QA fallback or unauthenticated assistant route.

Location/history/telemetry records are queried only when current account location consent and a current active installation's recorded location permission grant both exist. The query filters current ownership epoch, permitted installation and owner retention. A recorded grant does not prove present OS permission. Without access, the response contains no location/history/telemetry. Non-owner and nonexistent devices return the same 404. Connection state is always unknown because no live heartbeat is established by this endpoint. Recent/Last seen refers only to saved observation age. History summaries describe recorded fixes, not an inferred route.

The response contains the chosen intent, deterministic answer, `facts`, `estimates`, `recommendations`, generation time, classifier source/fallback note and an optional `incident_report`. Current-owner case states may be summarized independently of location consent; case narrative/evidence is not read. The report is `null` by default. Report data is included only when the owner explicitly sets `include_incident_report: true`; the web UI uses a separate Generate & Download action. The report is an owner-held JSON summary and is not submitted to any authority or service.

Answers are generated locally from server-authorized facts using rules. If `use_local_ollama` is true, the backend calls Ollama only when `TRACEBACK_RECOVERY_ASSISTANT_OLLAMA_ENABLED=true` and a valid local/private endpoint is configured. The model receives only the bounded question for allow-listed intent classification. Its text output is not returned or used for advice or commands. Missing config, timeout, malformed response or unsupported intent uses deterministic rules. Ollama is not auto-started, bundled or required; no external model provider is used. No schema migration was required. See [TB-053](../../REQUIREMENTS.md) and [AT-053](../testing/ACCEPTANCE_CRITERIA.md).
