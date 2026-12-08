package ai.traceback.android.core.network

import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.app.ActivityManager
import android.net.ConnectivityManager
import android.net.NetworkCapabilities
import android.os.BatteryManager
import android.os.Build
import android.os.StatFs
import org.json.JSONObject

object HardwareInfoCollector {
    fun collect(context: Context): JSONObject {
        val memory = ActivityManager.MemoryInfo().also { (context.getSystemService(Context.ACTIVITY_SERVICE) as ActivityManager).getMemoryInfo(it) }
        val storage = StatFs(context.filesDir.absolutePath)
        val battery = context.registerReceiver(null, IntentFilter(Intent.ACTION_BATTERY_CHANGED))
        val batteryPct = battery?.let { intent ->
            val level = intent.getIntExtra(BatteryManager.EXTRA_LEVEL, -1)
            val scale = intent.getIntExtra(BatteryManager.EXTRA_SCALE, -1)
            if (level >= 0 && scale > 0) (level * 100 / scale) else null
        }
        val charging = battery?.getIntExtra(BatteryManager.EXTRA_STATUS, -1)?.let { status ->
            when (status) {
                BatteryManager.BATTERY_STATUS_CHARGING, BatteryManager.BATTERY_STATUS_FULL -> true
                BatteryManager.BATTERY_STATUS_DISCHARGING, BatteryManager.BATTERY_STATUS_NOT_CHARGING -> false
                else -> null
            }
        }
        val cm = context.getSystemService(Context.CONNECTIVITY_SERVICE) as ConnectivityManager
        val capabilities = cm.activeNetwork?.let(cm::getNetworkCapabilities)
        val network = when {
            capabilities == null -> "offline"
            capabilities.hasTransport(NetworkCapabilities.TRANSPORT_WIFI) -> "wifi"
            capabilities.hasTransport(NetworkCapabilities.TRANSPORT_CELLULAR) -> "cellular"
            capabilities.hasTransport(NetworkCapabilities.TRANSPORT_ETHERNET) -> "ethernet"
            else -> "unknown"
        }
        return JSONObject()
            .put("manufacturer", Build.MANUFACTURER.take(128))
            .put("model", Build.MODEL.take(128))
            .put("brand", Build.BRAND.take(128))
            .put("os_version", "Android ${Build.VERSION.RELEASE}".take(128))
            .put("architecture", Build.SUPPORTED_ABIS.firstOrNull().orEmpty().take(128))
            .put("ram_bytes", memory.totalMem.coerceAtLeast(0))
            .put("storage_bytes", storage.totalBytes.coerceAtLeast(0))
            .put("battery_percent", batteryPct?.coerceIn(0, 100) ?: JSONObject.NULL)
            .put("charging", charging ?: JSONObject.NULL)
            .put("network_type", network)
    }
}
