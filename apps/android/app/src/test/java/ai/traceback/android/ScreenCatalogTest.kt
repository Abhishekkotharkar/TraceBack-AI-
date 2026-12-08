package ai.traceback.android

import ai.traceback.android.features.AppScreens
import ai.traceback.android.features.SettingsDestinationCatalog
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class ScreenCatalogTest {
    @Test fun includesTheExistingScreensAndPhaseTwelveTravelGuard() {
        assertEquals(35, AppScreens.all.size)
        assertEquals(35, AppScreens.all.map { it.route }.distinct().size)
        assertTrue(AppScreens.all.any { it.route == "phone_verification" })
        assertTrue(AppScreens.all.any { it.route == "live_location" })
        assertTrue(AppScreens.all.any { it.route == "lost_mode" })
        assertTrue(AppScreens.all.any { it.route == "passport" })
        assertTrue(AppScreens.all.any { it.route == "travel_guard" })
        assertTrue(AppScreens.all.any { it.route == "settings" })
        assertTrue(AppScreens.all.any { it.route == "protect" })
        assertTrue(AppScreens.all.any { it.route == "recover" })
    }

    @Test fun everySettingsDestinationHasANavigationRoute() {
        val settingsDestinations = setOf(
            "devices", "add_device", "passport", "imei", "ownership_transfer", "buy_used_phone",
            "live_location", "location_history", "lost_mode", "offline_recovery", "reset_recovery",
            "emergency_rescue", "trusted_contacts", "separation_guard", "battery_guardian", "travel_guard",
            "phone_verification", "profile", "security", "privacy", "notifications", "help"
        )
        val routes = AppScreens.all.map { it.route }.toSet()
        assertTrue("Missing Settings destinations: ${settingsDestinations - routes}", routes.containsAll(settingsDestinations))
        val catalogRoutes = SettingsDestinationCatalog.all.map { it.route }
        assertEquals("Every Settings route must have exactly one visible availability summary", settingsDestinations, catalogRoutes.toSet())
        assertEquals("Settings availability summaries must not be duplicated", catalogRoutes.size, catalogRoutes.distinct().size)
        assertTrue("Settings availability summaries must be meaningful", SettingsDestinationCatalog.all.all { it.status.isNotBlank() })
    }
}
