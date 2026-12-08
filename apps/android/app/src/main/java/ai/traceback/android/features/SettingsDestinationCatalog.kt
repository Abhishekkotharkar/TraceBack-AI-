package ai.traceback.android.features

data class SettingsDestination(val route: String, val status: String)

/** Short, honest availability summaries shown beside each Android Settings link. */
object SettingsDestinationCatalog {
    val devices = listOf(
        SettingsDestination("devices", "Refresh devices registered to your account."),
        SettingsDestination("add_device", "Registers the Android phone running this app; phone verification may be required."),
        SettingsDestination("passport", "Owner and device record from the API; select a device first."),
        SettingsDestination("imei", "Manual entry and checksum validation; no automatic IMEI access."),
        SettingsDestination("ownership_transfer", "Requires verified parties, MFA, seller-device proof and backend access."),
        SettingsDestination("buy_used_phone", "Consumer check unavailable; no result can prove clean title.")
    )

    val recovery = listOf(
        SettingsDestination("live_location", "Owner-authorized reports need consent, an enrolled device and network access."),
        SettingsDestination("location_history", "Shows saved server reports; local map fixes are not included."),
        SettingsDestination("lost_mode", "Records an owner request; remote action awaits device acknowledgement."),
        SettingsDestination("offline_recovery", "BLE finding is disabled pending physical and anti-stalking validation."),
        SettingsDestination("reset_recovery", "Shows saved ownership history and guidance; no tracking after reset."),
        SettingsDestination("emergency_rescue", "Time-limited contact snapshot; no emergency-service dispatch."),
        SettingsDestination("trusted_contacts", "Rescue-only invitations and revocation require backend access."),
        SettingsDestination("separation_guard", "Preference can be saved; continuous proximity alerts are inactive."),
        SettingsDestination("battery_guardian", "Best-effort on-device reminders; Android may delay or skip checks."),
        SettingsDestination("travel_guard", "Preference can be saved; automatic detection and alerts are inactive.")
    )

    val account = listOf(
        SettingsDestination("profile", "Account identifier and phone-verification state."),
        SettingsDestination("security", "App PIN, device authentication, MFA and recovery status; account status needs the API."),
        SettingsDestination("privacy", "Location consent is separate from Android permission."),
        SettingsDestination("notifications", "System permission is visible; remote push is not configured."),
        SettingsDestination("help", "Official recovery and support guidance.")
    )

    val phoneVerification = SettingsDestination(
        "phone_verification",
        "Link and verify a phone on this account when the verification provider is available."
    )

    val all = devices + recovery + account + phoneVerification
    private val byRoute = all.associateBy(SettingsDestination::route)

    fun forRoute(route: String): SettingsDestination =
        requireNotNull(byRoute[route]) { "No Settings entry registered for route: $route" }
}
