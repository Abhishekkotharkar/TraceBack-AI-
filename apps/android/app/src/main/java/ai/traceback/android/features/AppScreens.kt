package ai.traceback.android.features

import ai.traceback.android.R

data class AppScreen(val route: String, val titleRes: Int, val group: String)

object AppScreens {
    val all = listOf(
        AppScreen("splash", R.string.screen_splash, "Start"),
        AppScreen("onboarding", R.string.screen_onboarding, "Start"),
        AppScreen("login", R.string.screen_login, "Account"),
        AppScreen("otp", R.string.screen_otp, "Account"),
        AppScreen("phone_verification", R.string.screen_phone_verification, "Account"),
        AppScreen("registration", R.string.screen_registration, "Account"),
        AppScreen("google", R.string.screen_google, "Account"),
        AppScreen("permissions", R.string.screen_permissions, "Setup"),
        AppScreen("hardware", R.string.screen_hardware, "Setup"),
        AppScreen("passport", R.string.screen_passport, "Devices"),
        AppScreen("home", R.string.screen_home, "Home"),
        AppScreen("devices", R.string.screen_devices, "Devices"),
        AppScreen("protect", R.string.screen_protect, "Protect"),
        AppScreen("recover", R.string.screen_recover, "Recover"),
        AppScreen("add_device", R.string.screen_add_device, "Devices"),
        AppScreen("device_details", R.string.screen_device_details, "Devices"),
        AppScreen("live_location", R.string.screen_live_location, "Recovery"),
        AppScreen("location_history", R.string.screen_location_history, "Recovery"),
        AppScreen("offline_recovery", R.string.screen_offline_recovery, "Recovery"),
        AppScreen("lost_mode", R.string.screen_lost_mode, "Recovery"),
        AppScreen("reset_recovery", R.string.screen_reset_recovery, "Recovery"),
        AppScreen("imei", R.string.screen_imei, "Devices"),
        AppScreen("emergency_rescue", R.string.screen_emergency_rescue, "Recovery"),
        AppScreen("trusted_contacts", R.string.screen_trusted_contacts, "Account"),
        AppScreen("separation_guard", R.string.screen_separation_guard, "Recovery"),
        AppScreen("battery_guardian", R.string.screen_battery_guardian, "Recovery"),
        AppScreen("travel_guard", R.string.screen_travel_guard, "Recovery"),
        AppScreen("ownership_transfer", R.string.screen_ownership_transfer, "Devices"),
        AppScreen("buy_used_phone", R.string.screen_buy_used_phone, "Devices"),
        AppScreen("notifications", R.string.screen_notifications, "Account"),
        AppScreen("privacy", R.string.screen_privacy, "Account"),
        AppScreen("security", R.string.screen_security, "Account"),
        AppScreen("profile", R.string.screen_profile, "Account"),
        AppScreen("settings", R.string.screen_settings, "Account"),
        AppScreen("help", R.string.screen_help, "Account")
    )
    fun byRoute(route: String): AppScreen = all.first { it.route == route }
}
