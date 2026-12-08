# Battery Guardian

Android now provides an optional local battery reminder. The owner enables it and chooses a threshold for the phone running the app; unique WorkManager periodic work checks at the Android minimum interval (15 minutes) and emits at most one notification per low-battery episode, re-arming after the battery recovers above the threshold plus a 5-point hysteresis. The scheduler is best-effort: Android may delay or stop it, notification permission may be denied, and force-stop prevents work until the user opens the app again. It does not upload location or guarantee a final report.

Implementation evidence: `BatteryGuardianPolicyTest` covers threshold, duplicate suppression, missing readings and re-arm behavior. `BatteryGuardianWorker` was built into staging, but no low battery was induced on the physical phone; notification delivery and energy impact remain unverified.

Separately, Phase 12 stores an owner-selected battery threshold for a registered cloud device and exposes available telemetry and the most recent permitted observation through current-owner flows. The Android settings distinguish the local phone reminder threshold from the selected device's server-side protection threshold. Automatic threshold-triggered final location reporting remains inactive. The last saved observation remains historical evidence; a shutdown report is never guaranteed.

Use a cooldown and state transition rather than uploading repeatedly near a threshold. Preserve uncertainty about delivery: the device can lose power or execution permission before submission. Only an acknowledged report becomes new evidence.

Measure incremental energy and upload cost under realistic workloads. Do not drain the phone through aggressive recovery polling or claim the feature enables power-off tracking.

See [location services](../mobile/LOCATION_SERVICES.md), [background execution](../mobile/BACKGROUND_EXECUTION.md), and TB-026 in [requirements](../../REQUIREMENTS.md).
