# Safe zones

Safe-zone geometry is not sent to the server. The Phase 12 API persists only guard preferences; local safe-zone creation, geofence evaluation and alert suppression are not yet implemented and must be shown as unavailable until native storage and behavior are added and tested.

Use coarse boundaries and uncertainty-aware entry/exit logic. A GPS jump or delayed background event should not trigger repeated alarms. The user can inspect, rename, disable, and delete zones without losing basic recovery access.

Zones must not become a hidden location history or a way for another person to enforce movement restrictions. Family grants do not automatically reveal them.

See [separation guard](SEPARATION_GUARD.md), [location privacy](../security/LOCATION_PRIVACY.md), and TB-028 in [requirements](../../REQUIREMENTS.md).
