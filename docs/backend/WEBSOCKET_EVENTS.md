# WebSocket events

Proposed events are device.updated, location.available, command.updated, grant.revoked, transfer.completed, and session.revoked. Payloads carry event_id, resource_id, ownership_epoch_id where relevant, resource_version, and occurred_at; precise coordinates are fetched through authorized endpoints.

Handshake checks origin and current session. Subscription and each delivery recheck resource permission and epoch; token expiry and revocation close access. Do not rely solely on a subscription-time check.

Events are hints, not an authoritative ledger. Reconnect uses a bounded cursor then refetches current state; duplicates and gaps are expected. Redis pub/sub loss cannot lose durable business state.

Test transfer and grant revocation while a socket is active, including delivery racing with commit. See [authorization](API_AUTHORIZATION.md), [data flow](../architecture/DATA_FLOW.md), and TB-019/TB-032 in [requirements](../../REQUIREMENTS.md).
