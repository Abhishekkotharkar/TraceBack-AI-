package ai.traceback.android.features

import ai.traceback.android.core.location.LocationSessionMode

/** The master location toggle is on when either the local or cloud mode is opted in. */
fun automaticLocationUpdatesEnabled(localEnabled: Boolean, cloudEnabled: Boolean): Boolean =
    localEnabled || cloudEnabled

/** Turning the master location switch off must stop either session type. */
fun shouldStopLocationSessionAfterPreferenceChange(enabled: Boolean, running: Boolean, starting: Boolean): Boolean =
    !enabled && (running || starting)

/** Home may resume a location session only after an explicit saved opt-in. */
fun shouldResumeAutomaticLocationSession(appResumed: Boolean, enabled: Boolean, running: Boolean, starting: Boolean): Boolean =
    appResumed && enabled && !running && !starting

/** Human-readable service state; never infer a running service from its saved preference. */
fun locationSettingsStatus(
    automaticEnabled: Boolean,
    starting: Boolean,
    running: Boolean,
    mode: LocationSessionMode?,
    error: String?
): String = when {
    running && mode == LocationSessionMode.LOCAL ->
        "Running on this phone. Updates stay local and are not uploaded."
    running && mode == LocationSessionMode.CLOUD ->
        "Cloud reporting session is running. Check the recovery screen for server acknowledgements."
    starting -> "Starting. Android will show a persistent notification when active."
    !automaticEnabled -> "Paused. Turn on Automatic location updates to resume from Home."
    error != null -> "Not running: $error"
    else -> "Enabled, but not running yet. Open Home to resume and check permissions."
}
