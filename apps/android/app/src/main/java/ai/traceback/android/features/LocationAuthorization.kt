package ai.traceback.android.features

/** Server denials that invalidate the Android client's cached cloud-location authorization. */
internal fun locationAuthorizationRecoveryMessage(code: String?): String? = when (code) {
    "location_consent_required" ->
        "The server no longer has active location consent. Record location consent again in Recovery before syncing."
    "location_permission_required" ->
        "Android location permission is not active for this installation. Grant foreground location access in Android settings, then refresh before syncing."
    else -> null
}
