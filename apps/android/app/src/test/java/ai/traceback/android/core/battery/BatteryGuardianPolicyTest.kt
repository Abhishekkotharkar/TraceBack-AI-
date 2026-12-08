package ai.traceback.android.core.battery

import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class BatteryGuardianPolicyTest {
    @Test fun alertsOnceWhenBatteryIsAtOrBelowThreshold() {
        assertTrue(BatteryGuardianPolicy.shouldAlert(15, 15, false))
        assertTrue(BatteryGuardianPolicy.shouldAlert(8, 15, false))
        assertFalse(BatteryGuardianPolicy.shouldAlert(16, 15, false))
        assertFalse(BatteryGuardianPolicy.shouldAlert(10, 15, true))
        assertFalse(BatteryGuardianPolicy.shouldAlert(null, 15, false))
    }

    @Test fun rearmsOnlyAfterBatteryHasRecoveredAboveHysteresis() {
        assertFalse(BatteryGuardianPolicy.shouldRearm(20, 15))
        assertFalse(BatteryGuardianPolicy.shouldRearm(20, 15))
        assertTrue(BatteryGuardianPolicy.shouldRearm(21, 15))
        assertFalse(BatteryGuardianPolicy.shouldRearm(null, 15))
    }
}
