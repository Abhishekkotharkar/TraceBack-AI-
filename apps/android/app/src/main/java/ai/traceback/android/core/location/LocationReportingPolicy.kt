package ai.traceback.android.core.location

data class LocationReportingPolicy(val intervalMillis: Long, val highAccuracy: Boolean) {
    companion object {
        /** Requested cadence only; Android and the location provider control actual delivery. */
        fun adaptive(batteryPercent: Int?, charging: Boolean, powerSaver: Boolean): LocationReportingPolicy = when {
            powerSaver || (!charging && batteryPercent != null && batteryPercent <= 20) -> LocationReportingPolicy(180_000L, false)
            charging -> LocationReportingPolicy(30_000L, true)
            else -> LocationReportingPolicy(60_000L, false)
        }
    }
}

/** Reject repeats and out-of-order batched observations before displaying or queueing them. */
internal fun acceptsLocationEvidence(fix: LocationEvidence, previousAt: Long?, now: Long): Boolean =
    fix.latitude.isFinite() && fix.latitude in -90.0..90.0 &&
        fix.longitude.isFinite() && fix.longitude in -180.0..180.0 &&
        fix.accuracyM.isFinite() && fix.accuracyM >= 0 &&
        fix.observedAt > 0 && fix.observedAt <= now + 60_000L &&
        now - fix.observedAt <= 300_000L && (previousAt == null || fix.observedAt > previousAt)
