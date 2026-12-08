# Location privacy

Collect location only for an explicit recovery purpose and permitted platform state. Minimize cadence and precision to the purpose. Retain observation time and uncertainty so users can interpret evidence safely.

Read access is limited to the owner or a valid scoped grant for the active epoch. Retailers receive no coordinates. Support has no default access. Analytics, traces, crash reports, URLs, and notification payloads must exclude precise location and sensitive identifiers.

Map providers can infer viewed areas from tile requests; evaluate proxying/caching and disclose the chosen provider's role. Do not imply that using MapLibre removes tile-provider privacy considerations.

See [retention](../database/DATA_RETENTION.md), [anti-stalking](ANTI_STALKING.md), [maps requirement TB-042](../../REQUIREMENTS.md), and [privacy draft](../compliance/PRIVACY_POLICY_DRAFT.md).
