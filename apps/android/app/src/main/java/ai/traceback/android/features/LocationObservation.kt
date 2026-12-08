package ai.traceback.android.features

data class LocationObservation(
    val latitude: Double,
    val longitude: Double,
    val accuracyM: Double,
    val observedAt: String,
    val receivedAt: String?,
    val fresh: Boolean,
    val localOnly: Boolean = false
)
