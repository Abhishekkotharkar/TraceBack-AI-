package ai.traceback.android.core.battery

import android.content.Context
import androidx.core.content.edit

object BatteryGuardianPreferences {
    private const val FILE = "battery_guardian_preferences"
    private const val ENABLED = "enabled"
    private const val THRESHOLD = "threshold_percent"
    private const val ALERTED = "alerted_for_low_episode"

    fun isEnabled(context: Context): Boolean = prefs(context).getBoolean(ENABLED, false)
    fun threshold(context: Context): Int = prefs(context).getInt(THRESHOLD, 15).coerceIn(5, 50)

    fun configure(context: Context, enabled: Boolean, threshold: Int) {
        prefs(context).edit {
            putBoolean(ENABLED, enabled)
            putInt(THRESHOLD, threshold.coerceIn(5, 50))
        }
        if (!enabled) resetAlert(context)
    }

    fun wasAlerted(context: Context): Boolean = prefs(context).getBoolean(ALERTED, false)
    fun markAlerted(context: Context) { prefs(context).edit { putBoolean(ALERTED, true) } }
    fun resetAlert(context: Context) { prefs(context).edit { putBoolean(ALERTED, false) } }

    private fun prefs(context: Context) = context.getSharedPreferences(FILE, Context.MODE_PRIVATE)
}

object BatteryGuardianPolicy {
    fun shouldAlert(percent: Int?, threshold: Int, alreadyAlerted: Boolean): Boolean =
        percent != null && percent in 0..threshold.coerceIn(5, 50) && !alreadyAlerted

    fun shouldRearm(percent: Int?, threshold: Int): Boolean =
        percent != null && percent > (threshold.coerceIn(5, 50) + 5).coerceAtMost(100)
}
