package ai.traceback.android.core.network

import android.Manifest
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import androidx.core.app.NotificationCompat
import androidx.core.app.NotificationManagerCompat
import androidx.core.content.ContextCompat
import ai.traceback.android.MainActivity
import ai.traceback.android.core.security.SecureStore

/** Best-effort app notification actions; Android still controls sound, visibility and delivery. */
object RemoteCommandNotifications {
    const val CHANNEL_ID = "traceback_remote_recovery"

    fun createChannel(context: Context) {
        if (Build.VERSION.SDK_INT < 26) return
        val channel = NotificationChannel(CHANNEL_ID, "Recovery requests", NotificationManager.IMPORTANCE_HIGH).apply {
            description = "Owner-authorized recovery alerts. Android notification settings may silence them."
            enableVibration(true)
            setShowBadge(false)
        }
        context.getSystemService(NotificationManager::class.java).createNotificationChannel(channel)
    }

    private fun allowed(context: Context): Boolean =
        NotificationManagerCompat.from(context).areNotificationsEnabled() &&
            (Build.VERSION.SDK_INT < 33 || ContextCompat.checkSelfPermission(context, Manifest.permission.POST_NOTIFICATIONS) == PackageManager.PERMISSION_GRANTED)

    fun ring(context: Context, secure: SecureStore, deviceId: String, commandId: String): Boolean {
        if (!allowed(context)) return false
        val notificationId = commandId.hashCode().let { if (it == 0) 1 else it }
        val openApp = PendingIntent.getActivity(context, notificationId,
            Intent(context, MainActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP),
            PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT)
        val notification = NotificationCompat.Builder(context, CHANNEL_ID)
            .setSmallIcon(android.R.drawable.ic_lock_idle_alarm)
            .setContentTitle("TraceBack recovery ring")
            .setContentText("This enrolled phone received an owner-authorized ring request.")
            .setContentIntent(openApp)
            .setCategory(NotificationCompat.CATEGORY_ALARM)
            .setPriority(NotificationCompat.PRIORITY_HIGH)
            .setVisibility(NotificationCompat.VISIBILITY_PUBLIC)
            .setOnlyAlertOnce(true)
            .setAutoCancel(false)
            .setTimeoutAfter(30_000L)
            .build()
        try {
            NotificationManagerCompat.from(context).notify(notificationId, notification)
        } catch (_: SecurityException) {
            // Notification permission can be revoked between the check and notify.
            return false
        }
        secure.setRemoteRingNotificationId(deviceId, notificationId)
        return true
    }

    fun stopRing(context: Context, secure: SecureStore, deviceId: String): Boolean {
        if (!allowed(context)) return false
        secure.remoteRingNotificationId(deviceId)?.let { NotificationManagerCompat.from(context).cancel(it) }
        secure.clearRemoteRingNotificationId(deviceId)
        return true
    }

    fun showContactMessage(context: Context, commandId: String, message: String): Boolean {
        if (!allowed(context)) return false
        val notificationId = commandId.hashCode().let { if (it == 0) 2 else it }
        val openApp = PendingIntent.getActivity(context, notificationId,
            Intent(context, MainActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP),
            PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT)
        return try {
            NotificationManagerCompat.from(context).notify(notificationId, NotificationCompat.Builder(context, CHANNEL_ID)
                .setSmallIcon(android.R.drawable.ic_dialog_info)
                .setContentTitle("TraceBack lost-phone contact")
                .setContentText(message.take(160))
                .setContentIntent(openApp)
                .setCategory(NotificationCompat.CATEGORY_MESSAGE)
                .setPriority(NotificationCompat.PRIORITY_HIGH)
                .setVisibility(NotificationCompat.VISIBILITY_PUBLIC)
                .setAutoCancel(true)
                .setTimeoutAfter(24 * 60 * 60 * 1000L)
                .build())
            true
        } catch (_: SecurityException) {
            // Notification permission can be revoked between the check and notify.
            false
        }
    }
}
