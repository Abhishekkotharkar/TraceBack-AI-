package ai.traceback.android.core.battery

import android.content.Context
import android.content.Intent
import android.app.NotificationChannel
import android.app.NotificationManager
import android.os.Build
import android.os.BatteryManager
import androidx.core.app.NotificationCompat
import androidx.core.app.NotificationManagerCompat
import androidx.work.CoroutineWorker
import androidx.work.WorkerParameters

class BatteryGuardianWorker(context: Context, params: WorkerParameters) : CoroutineWorker(context, params) {
    override suspend fun doWork(): Result {
        if (!BatteryGuardianPreferences.isEnabled(applicationContext)) return Result.success()
        val percent = batteryPercent() ?: return Result.success()
        val threshold = BatteryGuardianPreferences.threshold(applicationContext)

        if (BatteryGuardianPolicy.shouldRearm(percent, threshold)) {
            BatteryGuardianPreferences.resetAlert(applicationContext)
            return Result.success()
        }
        if (!BatteryGuardianPolicy.shouldAlert(percent, threshold, BatteryGuardianPreferences.wasAlerted(applicationContext)))
            return Result.success()

        return try {
            if (Build.VERSION.SDK_INT >= 26) {
                applicationContext.getSystemService(NotificationManager::class.java).createNotificationChannel(
                    NotificationChannel(CHANNEL_ID, "Battery Guardian", NotificationManager.IMPORTANCE_DEFAULT)
                )
            }
            NotificationManagerCompat.from(applicationContext).notify(
                NOTIFICATION_ID,
                NotificationCompat.Builder(applicationContext, CHANNEL_ID)
                    .setSmallIcon(android.R.drawable.ic_lock_idle_low_battery)
                    .setContentTitle("Battery Guardian")
                    .setContentText("This phone's battery is at $percent%. Connect a charger when possible.")
                    .setStyle(NotificationCompat.BigTextStyle().bigText("Battery is at $percent%, at or below your $threshold% alert threshold. This is a local battery reminder; it does not send location or guarantee a final recovery report."))
                    .setPriority(NotificationCompat.PRIORITY_DEFAULT)
                    .setAutoCancel(true)
                    .build()
            )
            BatteryGuardianPreferences.markAlerted(applicationContext)
            Result.success()
        } catch (_: SecurityException) {
            // Keep the alert eligible so it can be delivered if notification permission is later granted.
            Result.success()
        }
    }

    private fun batteryPercent(): Int? {
        val manager = applicationContext.getSystemService(BatteryManager::class.java)
        val capacity = manager?.getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY)?.takeIf { it in 0..100 }
        if (capacity != null) return capacity
        val battery = applicationContext.registerReceiver(null, android.content.IntentFilter(Intent.ACTION_BATTERY_CHANGED)) ?: return null
        val level = battery.getIntExtra(BatteryManager.EXTRA_LEVEL, -1)
        val scale = battery.getIntExtra(BatteryManager.EXTRA_SCALE, -1)
        return if (level >= 0 && scale > 0) (level * 100 / scale).coerceIn(0, 100) else null
    }

    companion object {
        const val CHANNEL_ID = "battery_guardian"
        const val NOTIFICATION_ID = 7302
    }
}
