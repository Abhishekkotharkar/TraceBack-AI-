# Safe zones

RIE Phase 5 implements owner-authorized server geofencing from already-consented signed location reports. The current owner can create up to 20 per-device zones (100–50,000 m radius), select centers in the owner web MapLibre map or enter coordinates, and choose whether to queue in-app entry/exit notifications. This adds no native safe-zone screen or push delivery integration.

Evaluate only fresh reports within the configured location freshness threshold, no more than 30 seconds future-dated and with accuracy <=200 m. Emit a transition only when the full accuracy circle is clearly inside or outside the configured radius. Boundary-overlap uncertainty does not change state. The first definite observation establishes a baseline without an alert. Ignore out-of-order reports. Geometry/radius edits and re-enabling reset the baseline. Database uniqueness prevents duplicate transition and notification records.

Enabling requires current owner account location consent and an active enrolled installation/key with location permission. Consent withdrawal immediately disables zones and resets baselines; restoring consent does not auto-enable them. Disabling/deleting remains available after withdrawal. Zones and alert history are scoped to the current ownership epoch; alert records cascade with source location retention/deletion. The map selector discloses that its tile provider can infer the viewed area.

Zones must not become a hidden location history or a way for another person to enforce movement restrictions. Family grants do not automatically reveal them. Alert records include zone name, transition, reported accuracy and times but no coordinates. Native app status UI and push delivery remain unavailable.

See [separation guard](SEPARATION_GUARD.md), [location privacy](../security/LOCATION_PRIVACY.md), [RIE API behavior](../recovery-intelligence/RECOVERY_API.md), and TB-051 in [requirements](../../REQUIREMENTS.md).
