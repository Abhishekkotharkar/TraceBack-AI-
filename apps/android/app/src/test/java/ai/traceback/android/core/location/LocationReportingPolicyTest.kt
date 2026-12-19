package ai.traceback.android.core.location

import org.junit.Assert.*
import org.junit.Test

class LocationReportingPolicyTest {
    @Test fun optedInCloudModeWinsOverLocalHomePreferenceOnResume() {
        assertEquals(LocationSessionMode.CLOUD, LocationSessionPreferences.resumeMode(cloudEnabled = true, localEnabled = true))
        assertEquals(LocationSessionMode.CLOUD, LocationSessionPreferences.resumeMode(cloudEnabled = true, localEnabled = false))
    }

    @Test fun localModeResumesOnlyWithoutCloudOptIn() {
        assertEquals(LocationSessionMode.LOCAL, LocationSessionPreferences.resumeMode(cloudEnabled = false, localEnabled = true))
        assertNull(LocationSessionPreferences.resumeMode(cloudEnabled = false, localEnabled = false))
    }

    @Test fun batterySaverAndLowBatterySlowRequestedUpdates() {
        assertEquals(LocationReportingPolicy(180_000L, false), LocationReportingPolicy.adaptive(15, false, false))
        assertEquals(LocationReportingPolicy(180_000L, false), LocationReportingPolicy.adaptive(85, true, true))
        assertEquals(LocationReportingPolicy(60_000L, false), LocationReportingPolicy.adaptive(null, false, false))
    }

    @Test fun chargingAllowsMoreFrequentUpdatesWithoutAnExactSchedulingPromise() {
        assertEquals(LocationReportingPolicy(30_000L, true), LocationReportingPolicy.adaptive(10, true, false))
        assertEquals(LocationReportingPolicy(60_000L, false), LocationReportingPolicy.adaptive(80, false, false))
    }

    @Test fun rejectsDuplicatesOutOfOrderStaleAndInvalidReports() {
        val now = 1_000_000L
        val fix = LocationEvidence(18.5, 73.8, 10f, now, "test")
        assertTrue(acceptsLocationEvidence(fix, now - 1, now))
        assertFalse(acceptsLocationEvidence(fix, now, now))
        assertFalse(acceptsLocationEvidence(fix, now + 1, now))
        assertFalse(acceptsLocationEvidence(fix.copy(observedAt = now - 300_001L), null, now))
        assertFalse(acceptsLocationEvidence(fix.copy(observedAt = now + 60_001L), null, now))
        assertFalse(acceptsLocationEvidence(fix.copy(latitude = Double.NaN), null, now))
        assertFalse(acceptsLocationEvidence(fix.copy(longitude = 181.0), null, now))
        assertFalse(acceptsLocationEvidence(fix.copy(accuracyM = -1f), null, now))
    }

    @Test fun startingIsNotRunningAndSwitchingModesClearsOldSessionPointsAndQueueMetadata() {
        LocationSessionState.starting(LocationSessionMode.CLOUD)
        LocationSessionState.running(60_000L)
        val fix = LocationEvidence(18.5, 73.8, 20f, 123_456L, "test")
        LocationSessionState.observe(fix)
        LocationSessionState.queued(123_999L)
        LocationSessionState.starting(LocationSessionMode.LOCAL)
        val state = LocationSessionState.state.value
        assertTrue(state.starting)
        assertFalse(state.running)
        assertNull(state.observation) // A cloud observation must not be presented as a local-only fix.
        assertTrue(state.recentObservations.isEmpty())
        assertNull(state.queuedAt)
        assertEquals(LocationSessionMode.LOCAL, state.mode)
    }

    @Test fun stoppingAndFailedLaunchCannotLeaveRunningStatus() {
        LocationSessionState.stopped()
        LocationSessionState.starting(LocationSessionMode.LOCAL)
        LocationSessionState.running(60_000L)
        LocationSessionState.stopped()
        assertFalse(LocationSessionState.state.value.running)
        assertFalse(LocationSessionState.state.value.starting)
        LocationSessionState.starting(LocationSessionMode.LOCAL)
        LocationSessionState.startFailed("Permission denied")
        assertEquals("Permission denied", LocationSessionState.state.value.error)
        assertFalse(LocationSessionState.state.value.running)
        assertFalse(LocationSessionState.state.value.starting)
    }

    @Test fun serverAuthorizationDenialStopsCloudAndClearsItsInMemoryLocations() {
        val fix = LocationEvidence(18.5, 73.8, 15f, 4_000_000L, "test")
        LocationSessionState.starting(LocationSessionMode.CLOUD)
        LocationSessionState.running(60_000L)
        LocationSessionState.observe(fix)
        LocationSessionState.queued(4_000_100L)

        LocationSessionState.authorizationRevoked("Consent required")

        val state = LocationSessionState.state.value
        assertFalse(state.running)
        assertFalse(state.starting)
        assertNull(state.mode)
        assertNull(state.observation)
        assertTrue(state.recentObservations.isEmpty())
        assertNull(state.queuedAt)
        assertEquals("Consent required", state.error)
    }

    @Test fun serverCloudDenialDoesNotStopAnIndependentLocalSession() {
        val fix = LocationEvidence(18.5, 73.8, 15f, 4_000_000L, "test")
        LocationSessionState.starting(LocationSessionMode.LOCAL)
        LocationSessionState.running(60_000L)
        LocationSessionState.observe(fix)

        LocationSessionState.authorizationRevoked("Consent required")

        val state = LocationSessionState.state.value
        assertTrue(state.running)
        assertEquals(LocationSessionMode.LOCAL, state.mode)
        assertEquals(fix, state.observation)
    }

    @Test fun duplicateStartDoesNotTurnARunningSessionIntoStarting() {
        LocationSessionState.stopped()
        LocationSessionState.starting(LocationSessionMode.LOCAL)
        LocationSessionState.running(60_000L)
        LocationSessionState.starting(LocationSessionMode.LOCAL)
        assertTrue(LocationSessionState.state.value.running)
        assertFalse(LocationSessionState.state.value.starting)
    }

    @Test fun recentSessionHistoryIsOrderedDeduplicatedAndBounded() {
        LocationSessionState.stopped()
        LocationSessionState.starting(LocationSessionMode.LOCAL)
        repeat(120) { index ->
            LocationSessionState.observe(LocationEvidence(18.5, 73.8, 12f, 2_000_000L + index, "test"))
        }
        val duplicateTimestamp = LocationEvidence(18.5, 73.8, 10f, 2_000_119L, "test")
        LocationSessionState.observe(duplicateTimestamp)
        val history = LocationSessionState.state.value.recentObservations
        assertEquals(100, history.size)
        assertEquals(2_000_020L, history.first().observedAt)
        assertEquals(2_000_119L, history.last().observedAt)
        assertEquals(12f, history.last().accuracyM)
    }

    @Test fun sameModeResumeKeepsRecentSamplesUntilProcessStateEnds() {
        val fix = LocationEvidence(18.5, 73.8, 15f, 3_000_000L, "test")
        LocationSessionState.stopped()
        LocationSessionState.starting(LocationSessionMode.LOCAL)
        LocationSessionState.observe(fix)
        val beforeResume = LocationSessionState.state.value.recentObservations
        LocationSessionState.stopped()
        LocationSessionState.starting(LocationSessionMode.LOCAL)
        assertEquals(fix, LocationSessionState.state.value.observation)
        assertEquals(beforeResume, LocationSessionState.state.value.recentObservations)
    }
}
