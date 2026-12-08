# Monitoring

Observe API latency/error rate, auth denials, OTP cost and delivery failures, transfer conflicts, queue age, command expiry, ingestion rejection reasons, report age, backup age, and deletion backlog.

Use redacted structured logs with request/event IDs. Metric labels must not contain user IDs, phone numbers, IMEIs, coordinates, or high-cardinality secrets. Traces exclude payloads containing recovery evidence.

Alerts distinguish service failure from normal mobile unavailability. A stale device report is not automatically an infrastructure incident or theft signal. On-call runbooks define triage and feature-disable actions.

Measure policy targets before publishing service objectives. See [requirements P08/P09](../../REQUIREMENTS.md), [incident response](../security/INCIDENT_RESPONSE.md), and [backup recovery](BACKUP_RECOVERY.md). Monitoring is planned, not running.
