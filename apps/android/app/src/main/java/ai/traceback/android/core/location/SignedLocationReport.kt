package ai.traceback.android.core.location

import android.content.Context
import ai.traceback.android.core.network.HardwareInfoCollector
import ai.traceback.android.core.security.SecureStore
import ai.traceback.identity.DeviceIdentityKeyStore
import org.json.JSONObject
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import java.util.TimeZone
import java.util.UUID

/** Builds the exact canonical report the backend verifies with the installation P-256 key. */
object SignedLocationReport {
    fun create(
        context: Context,
        secureStore: SecureStore,
        keyStore: DeviceIdentityKeyStore,
        deviceId: String,
        ownershipEpoch: Int,
        fix: LocationEvidence
    ): JSONObject {
        val installationId = requireNotNull(secureStore.deviceInstallationId(deviceId)) {
            "This installation is not registered for the selected device."
        }
        val alias = requireNotNull(secureStore.deviceKeyAlias(deviceId)) {
            "The installation signing key is unavailable. Re-register this installation."
        }
        val hardware = HardwareInfoCollector.collect(context)
        val battery = hardware.opt("battery_percent")
            ?.takeUnless { it === JSONObject.NULL }
            ?.toString()?.toIntOrNull()
        val charging = hardware.opt("charging")
            ?.takeUnless { it === JSONObject.NULL }
            ?.toString()?.toBooleanStrictOrNull()
        val network = hardware.optString("network_type", "unknown")
            .takeIf { it in setOf("unknown", "offline", "wifi", "cellular", "ethernet") }
            ?: "unknown"
        val observedAt = serverTimestamp(fix.observedAt)
        val eventId = UUID.randomUUID().toString()
        val canonical = canonicalPayload(
            installationId, ownershipEpoch, fix.latitude, fix.longitude,
            fix.accuracyM.toDouble(), observedAt, battery, charging, network, eventId
        )
        return JSONObject()
            .put("event_id", eventId)
            .put("installation_id", installationId)
            .put("ownership_epoch", ownershipEpoch)
            .put("latitude", fix.latitude)
            .put("longitude", fix.longitude)
            .put("accuracy_m", fix.accuracyM.toDouble())
            .put("observed_at", observedAt)
            .put("battery_percent", battery ?: JSONObject.NULL)
            .put("charging", charging ?: JSONObject.NULL)
            .put("network_type", network)
            .put("signature", keyStore.sign(alias, canonical))
    }

    fun canonicalPayload(
        installationId: String,
        ownershipEpoch: Int,
        latitude: Double,
        longitude: Double,
        accuracyM: Double,
        observedAt: String,
        batteryPercent: Int?,
        charging: Boolean?,
        networkType: String,
        eventId: String? = null
    ): ByteArray {
        fun decimal(value: Double, places: Int) = String.format(Locale.US, "%.${places}f", value)
        val fields = listOf(
            installationId,
            ownershipEpoch.toString(),
            decimal(latitude, 7),
            decimal(longitude, 7),
            decimal(accuracyM, 2),
            observedAt,
            batteryPercent?.toString() ?: "None",
            when (charging) { true -> "True"; false -> "False"; null -> "None" },
            networkType
        )
        return (if (eventId != null) fields + eventId else fields).joinToString("|").toByteArray(Charsets.UTF_8)
    }

    /** Python datetime.isoformat() emits six fractional digits and +00:00 for these reports. */
    fun serverTimestamp(epochMillis: Long): String {
        val seconds = SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss", Locale.US).apply {
            timeZone = TimeZone.getTimeZone("UTC")
        }.format(Date(epochMillis))
        val micros = Math.floorMod(epochMillis, 1000L).toInt() * 1000
        val fraction = if (micros == 0) "" else String.format(Locale.US, ".%06d", micros)
        return "$seconds$fraction+00:00"
    }
}
