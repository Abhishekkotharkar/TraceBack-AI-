package ai.traceback.android.features

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class LocationAuthorizationTest {
    @Test fun consentDenialOffersExplicitRecovery() {
        assertEquals(
            "The server no longer has active location consent. Record location consent again in Recovery before syncing.",
            locationAuthorizationRecoveryMessage("location_consent_required")
        )
    }

    @Test fun installationPermissionDenialOffersExplicitRecovery() {
        assertEquals(
            "Android location permission is not active for this installation. Grant foreground location access in Android settings, then refresh before syncing.",
            locationAuthorizationRecoveryMessage("location_permission_required")
        )
    }

    @Test fun unrelatedErrorsDoNotChangeLocationAuthorization() {
        assertNull(locationAuthorizationRecoveryMessage(null))
        assertNull(locationAuthorizationRecoveryMessage("owner_required"))
    }
}
