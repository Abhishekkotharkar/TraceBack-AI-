package ai.traceback.android.features

import ai.traceback.android.core.network.ApiFailure
import ai.traceback.android.core.network.shouldDiscardSessionAfterRefresh
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class ExpiredSessionHandlingTest {
    @Test
    fun onlyUnauthorizedRefreshFailuresDiscardStoredSession() {
        assertTrue(shouldDiscardSessionAfterRefresh(401))
        assertFalse(shouldDiscardSessionAfterRefresh(403))
        assertFalse(shouldDiscardSessionAfterRefresh(503))
    }

    @Test
    fun onlyExplicitExpiredSessionFailuresReturnToSignIn() {
        assertTrue(requiresSignInAfterFailure(ApiFailure(401, "Invalid session", "session_expired")))
        assertFalse(requiresSignInAfterFailure(ApiFailure(403, "Consent required", "location_consent_required")))
        assertFalse(requiresSignInAfterFailure(IllegalStateException("unexpected failure")))
    }
}
