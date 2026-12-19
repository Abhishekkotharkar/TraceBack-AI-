package ai.traceback.android.features

import ai.traceback.android.core.location.LocationSessionMode
import org.junit.Assert.assertEquals
import org.junit.Test

class LocationSettingsStatusTest {
    @Test fun masterLocationToggleReflectsEitherPersistedMode() {
        assertEquals(true, automaticLocationUpdatesEnabled(localEnabled = true, cloudEnabled = false))
        assertEquals(true, automaticLocationUpdatesEnabled(localEnabled = false, cloudEnabled = true))
        assertEquals(false, automaticLocationUpdatesEnabled(localEnabled = false, cloudEnabled = false))
    }

    @Test fun disablingAutomaticUpdatesStopsRunningOrStartingSessions() {
        assertEquals(true, shouldStopLocationSessionAfterPreferenceChange(false, running = true, starting = false))
        assertEquals(true, shouldStopLocationSessionAfterPreferenceChange(false, running = false, starting = true))
        assertEquals(false, shouldStopLocationSessionAfterPreferenceChange(false, running = false, starting = false))
        assertEquals(false, shouldStopLocationSessionAfterPreferenceChange(true, running = true, starting = false))
    }

    @Test fun newInstallDoesNotResumeLocationWithoutAnExplicitOptIn() {
        assertEquals(false, shouldResumeAutomaticLocationSession(appResumed = true, enabled = false, running = false, starting = false))
        assertEquals(true, shouldResumeAutomaticLocationSession(appResumed = true, enabled = true, running = false, starting = false))
        assertEquals(false, shouldResumeAutomaticLocationSession(appResumed = false, enabled = true, running = false, starting = false))
        assertEquals(false, shouldResumeAutomaticLocationSession(appResumed = true, enabled = true, running = true, starting = false))
        assertEquals(false, shouldResumeAutomaticLocationSession(appResumed = true, enabled = true, running = false, starting = true))
    }

    @Test fun savedPreferenceDoesNotClaimTheServiceIsRunning() {
        assertEquals(
            "Enabled, but not running yet. Open Home to resume and check permissions.",
            locationSettingsStatus(true, false, false, null, null)
        )
    }

    @Test fun showsActiveLocalAndCloudModesAccurately() {
        assertEquals(
            "Running on this phone. Updates stay local and are not uploaded.",
            locationSettingsStatus(true, false, true, LocationSessionMode.LOCAL, null)
        )
        assertEquals(
            "Cloud reporting session is running. Check the recovery screen for server acknowledgements.",
            locationSettingsStatus(true, false, true, LocationSessionMode.CLOUD, null)
        )
    }

    @Test fun givesFailureAndPausedStatePrecedenceOverEnabledCopy() {
        assertEquals("Not running: Permission denied", locationSettingsStatus(true, false, false, null, "Permission denied"))
        assertEquals("Paused. Turn on Automatic location updates to resume from Home.", locationSettingsStatus(false, false, false, null, null))
    }
}
