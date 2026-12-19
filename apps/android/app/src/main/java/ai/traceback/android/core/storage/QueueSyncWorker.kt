package ai.traceback.android.core.storage

import android.Manifest
import android.content.Context
import android.content.pm.PackageManager
import androidx.work.CoroutineWorker
import androidx.work.WorkerParameters
import ai.traceback.android.TraceBackApplication
import ai.traceback.android.core.network.ApiFailure
import ai.traceback.android.core.location.LocationSessionMode
import ai.traceback.android.core.location.LocationSessionState
import ai.traceback.android.core.location.LocationCaptureService
import android.content.Intent

class QueueSyncWorker(context: Context, params: WorkerParameters) : CoroutineWorker(context, params) {
    override suspend fun doWork(): Result {
        val app = applicationContext as TraceBackApplication
        if (app.secureStore.accessToken() == null) return Result.success()
        return try {
            while (true) {
                val batch = app.eventQueue.pending()
                if (batch.isEmpty()) break
                for (event in batch) {
                try {
                    val deviceId = event.payload.optString("device_id").takeIf(String::isNotBlank)
                    if (deviceId == null) {
                        app.eventQueue.mark(event.eventId, "rejected_server")
                        continue
                    }
                    val installationId = event.payload.optString("installation_id").takeIf(String::isNotBlank)
                    if (installationId == null) {
                        app.eventQueue.mark(event.eventId, "rejected_server")
                        continue
                    }
                    val hasLocationPermission = applicationContext.checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED ||
                        applicationContext.checkSelfPermission(Manifest.permission.ACCESS_COARSE_LOCATION) == PackageManager.PERMISSION_GRANTED
                    app.api.reportLocationPermission(installationId, hasLocationPermission)
                    app.api.uploadLocation(deviceId, event.payload)
                    app.eventQueue.remove(event.eventId)
                } catch (failure: ApiFailure) {
                    if (failure.status in 400..499 && failure.status != 408 && failure.status != 429) {
                        if ((failure.status == 401 || failure.status == 403) && LocationSessionState.state.value.mode == LocationSessionMode.CLOUD) {
                            applicationContext.stopService(Intent(applicationContext, LocationCaptureService::class.java))
                            app.eventQueue.purgeLocations()
                            LocationSessionState.stopped("Cloud location reporting stopped. Sign in again and recheck ownership and consent.")
                            return Result.success()
                        }
                        app.eventQueue.mark(event.eventId, if (failure.status == 401 || failure.status == 403) "authorization_required" else "rejected_server")
                        continue
                    }
                    return Result.retry()
                }
                }
            }
            Result.success()
        } catch (_: Exception) { Result.retry() }
    }
}
