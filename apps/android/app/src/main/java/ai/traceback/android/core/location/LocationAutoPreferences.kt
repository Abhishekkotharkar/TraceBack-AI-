package ai.traceback.android.core.location

import android.content.Context
import androidx.core.content.edit

/** Non-sensitive user controls for automatic, local-only location sessions. */
object LocationAutoPreferences {
    private const val FILE = "location_auto_preferences"
    private const val AUTO_ENABLED = "local_auto_enabled"
    private const val LOCATION_PROMPTED = "location_permission_prompted"
    private const val NOTIFICATION_PROMPTED = "notification_permission_prompted"

    fun isEnabled(context: Context): Boolean = prefs(context).getBoolean(AUTO_ENABLED, false)

    fun setEnabled(context: Context, enabled: Boolean) {
        prefs(context).edit { putBoolean(AUTO_ENABLED, enabled) }
    }

    /** Returns true once per install, allowing the app to avoid repeating a denied OS prompt. */
    fun markLocationPromptedIfFirst(context: Context): Boolean = markFirst(context, LOCATION_PROMPTED)

    fun markNotificationPromptedIfFirst(context: Context): Boolean = markFirst(context, NOTIFICATION_PROMPTED)

    private fun markFirst(context: Context, key: String): Boolean {
        val preferences = prefs(context)
        if (preferences.getBoolean(key, false)) return false
        preferences.edit { putBoolean(key, true) }
        return true
    }

    private fun prefs(context: Context) = context.getSharedPreferences(FILE, Context.MODE_PRIVATE)
}
