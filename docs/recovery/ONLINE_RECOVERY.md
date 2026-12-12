# Online recovery

## Location protocol

An active installation submits a report through `POST /api/v1/devices/{device_id}/locations`. The bearer session identifies the account; server checks current device ownership and epoch, installation status, active public key, installation and account location consent, report time/ranges, rate limits and a P-256 signature over a stable payload that binds coordinates, accuracy, time, battery, charging and network state. The server stores geography in PostGIS SRID 4326 and writes access/audit events without copying coordinates into the audit record.

`GET /api/v1/devices/{device_id}/locations` returns history only to the current owner. Each observation includes accuracy, source, observation time, receipt time and a server-computed freshness flag. Latest battery, charging and network telemetry has its own timestamp and freshness. Location history is account-configurable at 1, 3 or 7 days (default and maximum: 7 days), is keyset-paginated, and is filtered on every read. Shortening the setting immediately removes older active location and telemetry rows for currently owned devices. Owners can delete active history for a device even after withdrawing location consent. Protected backup media follows its separate expiry and deletion-replay policy; active-row deletion does not assert instant physical erasure from backups. See [Recovery Intelligence API](../recovery-intelligence/RECOVERY_API.md) for request and response details.

Never treat the latest stored row as live solely because it is the newest. The UI must label stale status from server freshness, show timestamp and accuracy, and distinguish no observation from an empty location. PostGIS database volumes must be encrypted at rest; API transport must use TLS and all location retrieval remains owner-authorized and rate-limited.

## Lost Mode and commands

`PUT /api/v1/devices/{device_id}/lost-mode` persists the current owner's requested server state. The response reports `acknowledged: false`; no mobile command reconciliation endpoint exists yet. Remote ring, notification delivery and device acknowledgement remain unavailable. Never imply an iOS/Android system lock or action execution.

## Platform collection and battery policy

The device application collects only after OS permission and product consent. It submits reports when platform lifecycle and connectivity allow, and queues observations encrypted for later sync where implemented. Reporting cadence must adapt to charging state, battery, network, movement and platform background limits. Do not assume constant five-second GPS reports or uninterrupted background execution. GPS disabled, permission revoked, restart, force-stop, low-power and network loss are explicit unavailable/delayed states. The backend cannot locate a disconnected phone by itself.

## Open gates

Push/APNs/FCM, bounded ring commands, offline event ingestion, safe zones and a periodic retention job need separate implementation and review. Device restart/background/permission/network fault tests must run on supported physical devices before any recovery coverage claim. See [Phase 08](../management/PHASE_08.md), [PostGIS design](../database/POSTGIS_DESIGN.md), [location privacy](../security/LOCATION_PRIVACY.md), and [API endpoints](../backend/API_ENDPOINTS.md).
