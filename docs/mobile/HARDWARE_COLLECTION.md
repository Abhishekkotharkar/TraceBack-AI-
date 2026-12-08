# Hardware collection

Collect only data needed for compatibility and owner recognition: platform, OS version, app version, user-selected device label, model family when available, and capability flags. Label model information as client-reported; it is spoofable. Android registration may include RAM/storage size, battery percentage, charging state, and network type; unavailable battery or charging values are null, and the server must accept or reject the same documented field set consistently.

IMEI is optional owner-supplied evidence from settings/packaging or a permitted managed integration. Store source, verification level, and limited access metadata; mask it in ordinary views. Do not request broad permissions merely to enrich a fingerprint, and do not collect contacts, installed-app inventories, or persistent MAC addresses.

An IMEI digest used for authorized duplicate checks needs a secret-keyed construction and rate-limited lookup because identifier space is enumerable. It still cannot prove ownership or reconnect a reset installation.

See [device matching](../recovery/DEVICE_MATCHING.md), [identity](../security/DEVICE_IDENTITY.md), and [platform evidence](../architecture/PLATFORM_FEASIBILITY.md).
