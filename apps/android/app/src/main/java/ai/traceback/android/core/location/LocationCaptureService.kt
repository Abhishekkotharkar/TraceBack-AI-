package ai.traceback.android.core.location

import android.Manifest
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.content.pm.PackageManager
import android.content.pm.ServiceInfo
import android.location.LocationManager
import android.os.BatteryManager
import android.os.Build
import android.os.Handler
import android.os.IBinder
import android.os.Looper
import android.os.PowerManager
import androidx.core.app.NotificationCompat
import androidx.core.app.NotificationManagerCompat
import androidx.core.app.ServiceCompat
import androidx.core.content.ContextCompat
import androidx.core.location.LocationManagerCompat
import ai.traceback.android.MainActivity
import ai.traceback.android.TraceBackApplication
import ai.traceback.android.core.storage.enqueueLocationSync
import ai.traceback.identity.DeviceIdentityKeyStore
import com.google.android.gms.location.LocationCallback
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.cancel
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

/** Explicit, visible session. A system process restart may resume an opted-in mode after revalidation. */
class LocationCaptureService : Service() {
    private val handler = Handler(Looper.getMainLooper())
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Main.immediate)
    private lateinit var capture: LocationCapture
    private var callback: LocationCallback? = null
    private var mode: LocationSessionMode? = null
    private var authorization: CloudAuthorization? = null
    private var policy: LocationReportingPolicy? = null
    private var previousObservedAt: Long? = null
    private var receiverRegistered = false
    @Volatile private var generation = 0
    private var active = false
    private val app get() = application as TraceBackApplication

    private data class CloudAuthorization(
        val userId: String,
        val deviceId: String,
        val installationId: String,
        val keyAlias: String,
        val epoch: Int
    )

    private val environmentReceiver = object : BroadcastReceiver() {
        override fun onReceive(context: Context?, intent: Intent?) {
            if (active) checkEnvironment()
        }
    }
    private val watchdog = object : Runnable {
        override fun run() {
            if (!active) return
            checkEnvironment()
            if (active) handler.postDelayed(this, 15_000L)
        }
    }

    override fun onCreate() { super.onCreate(); capture = LocationCapture(this) }
    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        if (intent?.action == ACTION_STOP) {
            LocationAutoPreferences.setEnabled(this, false)
            LocationSessionPreferences.setCloudReportingEnabled(this, false)
            // Stopping collection does not withdraw consent. Keep already-authorized
            // offline reports so the normal sync worker can deliver them later.
            endSession(purgeCloudQueue = false)
            return START_NOT_STICKY
        }
        val requestedMode = when (intent?.action) {
            ACTION_START_LOCAL -> LocationSessionMode.LOCAL
            ACTION_START -> LocationSessionMode.CLOUD
            null -> LocationSessionPreferences.resumeMode(
                LocationSessionPreferences.isCloudReportingEnabled(this),
                LocationAutoPreferences.isEnabled(this)
            ) ?: run { stopSelf(); return START_NOT_STICKY }
            else -> { stopSelf(); return START_NOT_STICKY }
        }
        if (active && mode == requestedMode) return START_STICKY
        stopCapture(purgeCloudQueue = mode == LocationSessionMode.CLOUD)
        mode = requestedMode
        if (intent?.action == ACTION_START) LocationSessionPreferences.setCloudReportingEnabled(this, true)
        LocationSessionState.starting(requestedMode)
        permissionProblem(requestedMode)?.let {
            endSession(it, purgeCloudQueue = true)
            return START_NOT_STICKY
        }
        if (requestedMode == LocationSessionMode.CLOUD) {
            authorization = cloudAuthorization()
            if (authorization == null) {
                endSession("Register this installation and enable location consent before starting cloud reports.", true)
                return START_NOT_STICKY
            }
        }
        try {
            showNotification(requestedMode)
            active = true
            ContextCompat.registerReceiver(this, environmentReceiver, IntentFilter().apply {
                addAction(LocationManager.PROVIDERS_CHANGED_ACTION)
                addAction(Intent.ACTION_BATTERY_CHANGED)
                addAction(PowerManager.ACTION_POWER_SAVE_MODE_CHANGED)
            }, ContextCompat.RECEIVER_NOT_EXPORTED)
            receiverRegistered = true
            listen(adaptivePolicy())
            // Seed the map once, then use the battery-aware repeating request.
            val token = generation
            scope.launch {
                val first = runCatching { capture.current() }.getOrNull()
                if (first != null && active && token == generation) observe(first, token)
            }
            handler.postDelayed(watchdog, 15_000L)
        } catch (failure: Exception) {
            android.util.Log.e(
                "TraceBackLocation",
                "session_start_failed mode=${requestedMode.name} exception=${failure.javaClass.simpleName}"
            )
            endSession("Android could not start location updates. Open the app, check permissions and try again.", true)
        }
        // Android can recreate this foreground service after reclaiming its process. A null
        // restart intent restores only the persisted mode, then repeats all consent/auth checks.
        return START_STICKY
    }

    private fun showNotification(sessionMode: LocationSessionMode) {
        val manager = getSystemService(NotificationManager::class.java)
        if (Build.VERSION.SDK_INT >= 26) manager.createNotificationChannel(
            NotificationChannel(CHANNEL_ID, "Location updates", NotificationManager.IMPORTANCE_LOW)
        )
        val open = PendingIntent.getActivity(this, 7200,
            Intent(this, MainActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP),
            PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT)
        val stop = PendingIntent.getService(this, 7201,
            Intent(this, LocationCaptureService::class.java).setAction(ACTION_STOP),
            PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT)
        val notification = NotificationCompat.Builder(this, CHANNEL_ID)
            .setSmallIcon(android.R.drawable.ic_menu_mylocation)
            .setContentTitle(if (sessionMode == LocationSessionMode.LOCAL) "Location updates on this phone" else "Recovery location reporting")
            .setContentText(if (sessionMode == LocationSessionMode.LOCAL) "Updating your map. Locations stay on this phone." else "Authorized reports may wait for a connection.")
            .setContentIntent(open)
            .addAction(android.R.drawable.ic_media_pause, "Stop", stop)
            .setOngoing(true)
            .setOnlyAlertOnce(true)
            .setForegroundServiceBehavior(NotificationCompat.FOREGROUND_SERVICE_IMMEDIATE)
            .setCategory(NotificationCompat.CATEGORY_SERVICE)
            .build()
        ServiceCompat.startForeground(this, NOTIFICATION_ID, notification,
            if (Build.VERSION.SDK_INT >= 29) ServiceInfo.FOREGROUND_SERVICE_TYPE_LOCATION else 0)
    }

    private fun permissionProblem(sessionMode: LocationSessionMode): String? {
        fun granted(permission: String) = ContextCompat.checkSelfPermission(this, permission) == PackageManager.PERMISSION_GRANTED
        if (!granted(Manifest.permission.ACCESS_COARSE_LOCATION) && !granted(Manifest.permission.ACCESS_FINE_LOCATION))
            return "Allow location access before starting updates."
        if (sessionMode == LocationSessionMode.CLOUD && Build.VERSION.SDK_INT >= 29 && !granted(Manifest.permission.ACCESS_BACKGROUND_LOCATION))
            return "Choose Allow all the time in Android location permissions for background cloud reporting."
        if ((Build.VERSION.SDK_INT >= 33 && !granted(Manifest.permission.POST_NOTIFICATIONS)) || !NotificationManagerCompat.from(this).areNotificationsEnabled())
            return "Allow notifications so location activity and its Stop control stay visible."
        if (Build.VERSION.SDK_INT >= 26 && getSystemService(NotificationManager::class.java).getNotificationChannel(CHANNEL_ID)?.importance == NotificationManager.IMPORTANCE_NONE)
            return "Enable the Location updates notification channel to keep activity and its Stop control visible."
        if (!LocationManagerCompat.isLocationEnabled(getSystemService(LocationManager::class.java)))
            return "Turn on Location in Android settings, then start updates again."
        return null
    }

    private fun cloudAuthorization(): CloudAuthorization? {
        val secure = app.secureStore
        if (secure.accessToken() == null) return null
        val user = secure.userId() ?: return null
        val device = secure.activeDeviceId() ?: return null
        if (!secure.hasLocationConsent(device)) return null
        val installation = secure.activeInstallationId() ?: return null
        if (secure.deviceInstallationId(device) != installation) return null
        val alias = secure.deviceKeyAlias(device) ?: return null
        val epoch = secure.deviceOwnershipEpoch(device) ?: return null
        return CloudAuthorization(user, device, installation, alias, epoch)
    }

    private fun checkEnvironment() {
        val sessionMode = mode ?: return
        permissionProblem(sessionMode)?.let { endSession(it, true); return }
        if (sessionMode == LocationSessionMode.CLOUD && cloudAuthorization() != authorization) {
            endSession("Location reporting stopped because the account, device identity or consent changed.", true)
            return
        }
        val nextPolicy = adaptivePolicy()
        if (nextPolicy != policy) listen(nextPolicy)
    }

    private fun adaptivePolicy(): LocationReportingPolicy {
        val battery = registerReceiver(null, IntentFilter(Intent.ACTION_BATTERY_CHANGED))
        val level = battery?.getIntExtra(BatteryManager.EXTRA_LEVEL, -1) ?: -1
        val scale = battery?.getIntExtra(BatteryManager.EXTRA_SCALE, -1) ?: -1
        val percent = if (level >= 0 && scale > 0) (100 * level / scale).coerceIn(0, 100) else null
        val status = battery?.getIntExtra(BatteryManager.EXTRA_STATUS, -1)
        val charging = status == BatteryManager.BATTERY_STATUS_CHARGING || status == BatteryManager.BATTERY_STATUS_FULL
        return LocationReportingPolicy.adaptive(percent, charging, getSystemService(PowerManager::class.java).isPowerSaveMode)
    }

    private fun listen(nextPolicy: LocationReportingPolicy) {
        callback?.let(capture::stop)
        callback = null
        policy = nextPolicy
        val token = ++generation
        try {
            callback = capture.listen(nextPolicy,
                onStarted = { if (active && token == generation) LocationSessionState.running(nextPolicy.intervalMillis) },
                onFailure = { if (active && token == generation) endSession("Location updates could not start. Check location settings and try again.", true) },
                onAvailability = { available ->
                    if (active && token == generation) LocationSessionState.warning(if (available) null else "Waiting for a location fix. The last position may be stale.")
                }
            ) { fix ->
                if (active && token == generation) observe(fix, token)
            }
        } catch (_: SecurityException) {
            endSession("Location permission was removed. Allow it in Android settings to restart updates.", true)
        }
    }

    private fun observe(fix: LocationEvidence, token: Int) {
        if (!acceptsLocationEvidence(fix, previousObservedAt, System.currentTimeMillis())) return
        permissionProblem(mode ?: return)?.let { endSession(it, true); return }
        previousObservedAt = fix.observedAt
        if (mode == LocationSessionMode.LOCAL) {
            LocationSessionState.observe(fix)
            return // No identity lookup, queue write or API call exists on the local path.
        }
        val expected = authorization ?: return
        if (cloudAuthorization() != expected) { endSession("Recovery consent or installation identity changed. Reporting stopped.", true); return }
        LocationSessionState.observe(fix)
        scope.launch {
            try {
                val queued = withContext(Dispatchers.IO) {
                    val report = SignedLocationReport.create(this@LocationCaptureService, app.secureStore,
                        DeviceIdentityKeyStore(app.secureStore), expected.deviceId, expected.epoch, fix)
                    synchronized(app.eventQueue) {
                        if (token != generation || cloudAuthorization() != expected) false
                        else { app.eventQueue.enqueueLocation(expected.deviceId, report, fix.observedAt); true }
                    }
                }
                if (queued && active && token == generation) {
                    LocationSessionState.queued(System.currentTimeMillis())
                    enqueueLocationSync(this@LocationCaptureService)
                }
            } catch (_: Exception) {
                if (active && token == generation) endSession("Could not securely save the location report. Check device registration and restart.", true)
            }
        }
    }

    private fun endSession(error: String? = null, purgeCloudQueue: Boolean = false) {
        if (mode == LocationSessionMode.CLOUD) LocationSessionPreferences.setCloudReportingEnabled(this, false)
        stopCapture(purgeCloudQueue)
        LocationSessionState.stopped(error)
        stopSelf()
    }

    private fun stopCapture(purgeCloudQueue: Boolean = false) {
        active = false
        generation++
        handler.removeCallbacks(watchdog)
        callback?.let { runCatching { capture.stop(it) } }
        callback = null
        if (receiverRegistered) { unregisterReceiver(environmentReceiver); receiverRegistered = false }
        if (purgeCloudQueue && mode == LocationSessionMode.CLOUD) runCatching { app.eventQueue.purgeLocations() }
        previousObservedAt = null
        authorization = null
        policy = null
        stopForeground(STOP_FOREGROUND_REMOVE)
    }

    override fun onDestroy() {
        stopCapture()
        scope.cancel()
        LocationSessionState.stopped()
        super.onDestroy()
    }

    companion object {
        const val ACTION_START = "ai.traceback.android.location.START"
        const val ACTION_START_LOCAL = "ai.traceback.android.location.START_LOCAL"
        const val ACTION_STOP = "ai.traceback.android.location.STOP"
        private const val CHANNEL_ID = "recovery_session"
        private const val NOTIFICATION_ID = 7201
    }
}
