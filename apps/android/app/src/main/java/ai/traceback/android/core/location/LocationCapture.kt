package ai.traceback.android.core.location

import android.annotation.SuppressLint
import android.content.Context
import android.location.Location
import android.os.Looper
import com.google.android.gms.location.CurrentLocationRequest
import com.google.android.gms.location.Granularity
import com.google.android.gms.location.LocationCallback
import com.google.android.gms.location.LocationAvailability
import com.google.android.gms.location.LocationRequest
import com.google.android.gms.location.LocationResult
import com.google.android.gms.location.LocationServices
import com.google.android.gms.location.Priority
import kotlinx.coroutines.suspendCancellableCoroutine
import java.util.concurrent.TimeUnit
import kotlin.coroutines.resume

data class LocationEvidence(val latitude: Double, val longitude: Double, val accuracyM: Float, val observedAt: Long, val source: String)

class LocationCapture(context: Context) {
    private val client = LocationServices.getFusedLocationProviderClient(context)

    @SuppressLint("MissingPermission")
    suspend fun current(): LocationEvidence? = suspendCancellableCoroutine { continuation ->
        val request = CurrentLocationRequest.Builder()
            .setPriority(Priority.PRIORITY_HIGH_ACCURACY)
            .setGranularity(Granularity.GRANULARITY_PERMISSION_LEVEL)
            .setMaxUpdateAgeMillis(TimeUnit.SECONDS.toMillis(15))
            .build()
        val cancellation = com.google.android.gms.tasks.CancellationTokenSource()
        continuation.invokeOnCancellation { cancellation.cancel() }
        client.getCurrentLocation(request, cancellation.token).addOnSuccessListener { location ->
            if (continuation.isActive) continuation.resume(location?.toEvidence("fused"))
        }.addOnFailureListener { if (continuation.isActive) continuation.resume(null) }
    }

    @SuppressLint("MissingPermission")
    fun listen(
        policy: LocationReportingPolicy = LocationReportingPolicy.adaptive(null, false, false),
        onStarted: () -> Unit = {},
        onFailure: (Exception) -> Unit = {},
        onAvailability: (Boolean) -> Unit = {},
        onLocation: (LocationEvidence) -> Unit
    ): LocationCallback {
        val callback = object : LocationCallback() {
            override fun onLocationResult(result: LocationResult) { result.locations.forEach { onLocation(it.toEvidence("fused")) } }
            override fun onLocationAvailability(availability: LocationAvailability) { onAvailability(availability.isLocationAvailable) }
        }
        val priority = if (policy.highAccuracy) Priority.PRIORITY_HIGH_ACCURACY else Priority.PRIORITY_BALANCED_POWER_ACCURACY
        val request = LocationRequest.Builder(priority, policy.intervalMillis)
            .setGranularity(Granularity.GRANULARITY_PERMISSION_LEVEL)
            .setMinUpdateIntervalMillis(policy.intervalMillis / 2)
            .setMaxUpdateDelayMillis(policy.intervalMillis)
            .setMaxUpdateAgeMillis(15_000L)
            .build()
        client.requestLocationUpdates(request, callback, Looper.getMainLooper())
            .addOnSuccessListener { onStarted() }
            .addOnFailureListener(onFailure)
        return callback
    }
    fun stop(callback: LocationCallback) { client.removeLocationUpdates(callback) }

    private fun Location.toEvidence(source: String) = LocationEvidence(latitude, longitude, accuracy, time, source)
}
