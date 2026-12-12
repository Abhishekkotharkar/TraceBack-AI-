package ai.traceback.android.core.location

import android.content.Context
import androidx.core.content.edit

/** Persists the user's cloud-session opt-in; it stores no location or account data. */
object LocationSessionPreferences {
    private const val FILE = "location_session_preferences"
    private const val CLOUD_REPORTING_ENABLED = "cloud_reporting_enabled"

    fun isCloudReportingEnabled(context: Context): Boolean =
        preferences(context).getBoolean(CLOUD_REPORTING_ENABLED, false)

    fun setCloudReportingEnabled(context: Context, enabled: Boolean) {
        preferences(context).edit { putBoolean(CLOUD_REPORTING_ENABLED, enabled) }
    }

    /** Cloud opt-in takes priority so Home never silently downgrades cloud reporting to local-only. */
    fun resumeMode(cloudEnabled: Boolean, localEnabled: Boolean): LocationSessionMode? = when {
        cloudEnabled -> LocationSessionMode.CLOUD
        localEnabled -> LocationSessionMode.LOCAL
        else -> null
    }

    private fun preferences(context: Context) =
        context.getSharedPreferences(FILE, Context.MODE_PRIVATE)
}
