package ai.traceback.android.qa

import android.net.Uri
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import ai.traceback.android.BuildConfig
import ai.traceback.android.TraceBackApplication
import ai.traceback.android.core.location.SignedLocationReport
import ai.traceback.android.core.network.ApiClient
import ai.traceback.identity.DeviceIdentityKeyStore
import kotlinx.coroutines.runBlocking
import org.json.JSONObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Assume.assumeTrue
import org.junit.Test
import org.junit.runner.RunWith
import java.time.OffsetDateTime
import java.util.UUID
import kotlin.math.abs

/** Explicitly invoked, loopback-only phone-to-web test using fixed synthetic coordinates. */
@RunWith(AndroidJUnit4::class)
class SyntheticLocationSyncTest {
    @Test
    fun uploadsSyntheticLocationWithEnrolledPhoneKeyAndConsent() = runBlocking {
        val arguments = InstrumentationRegistry.getArguments()
        assumeTrue(
            "Pass syntheticLocationUpload=true to run this data-writing QA fixture.",
            arguments.getString("syntheticLocationUpload") == "true"
        )

        val apiOrigin = Uri.parse(BuildConfig.API_BASE_URL)
        assumeTrue(BuildConfig.APP_ENVIRONMENT == "local-qa")
        assumeTrue(apiOrigin.scheme == "http" && apiOrigin.host in setOf("localhost", "127.0.0.1") && apiOrigin.port == 8102)

        val context = InstrumentationRegistry.getInstrumentation().targetContext
        val application = context.applicationContext as TraceBackApplication
        val secure = application.secureStore
        val deviceId = requireNotNull(secure.activeDeviceId()) { "Sign in and enroll this phone first." }
        val installationId = requireNotNull(secure.deviceInstallationId(deviceId)) { "This phone has no active installation." }
        val keyAlias = requireNotNull(secure.deviceKeyAlias(deviceId)) { "The installation signing key is unavailable." }
        assertTrue("Record location consent in the app before running this fixture.", secure.hasLocationConsent(deviceId))
        assertTrue("Sign in to the disposable local QA account first.", !secure.accessToken().isNullOrBlank())

        val api = ApiClient(secure)
        val device = api.devices().firstOrNull { it.id == deviceId }
        assertTrue("The local API must return this enrolled device to its owner.", device != null)
        val epoch = device!!.epoch
        val latitude = 37.4219999
        val longitude = -122.0840575
        val accuracyM = 18.0
        val observedAt = SignedLocationReport.serverTimestamp(System.currentTimeMillis())
        val eventId = UUID.randomUUID().toString()
        val canonical = SignedLocationReport.canonicalPayload(
            installationId, epoch, latitude, longitude, accuracyM, observedAt,
            batteryPercent = null, charging = null, networkType = "unknown", eventId = eventId
        )
        val signature = DeviceIdentityKeyStore(secure).sign(keyAlias, canonical)
        val report = JSONObject()
            .put("event_id", eventId)
            .put("installation_id", installationId)
            .put("ownership_epoch", epoch)
            .put("latitude", latitude)
            .put("longitude", longitude)
            .put("accuracy_m", accuracyM)
            .put("observed_at", observedAt)
            .put("battery_percent", JSONObject.NULL)
            .put("charging", JSONObject.NULL)
            .put("network_type", "unknown")
            .put("signature", signature)

        val acknowledgement = api.uploadLocation(deviceId, report)
        assertEquals("accepted", acknowledgement.optString("status"))
        assertEquals(eventId, acknowledgement.optString("event_id"))
        val rows = api.locations(deviceId).optJSONArray("items")
        val saved = (0 until (rows?.length() ?: 0))
            .mapNotNull { rows?.optJSONObject(it) }
            .firstOrNull {
                abs(it.optDouble("latitude") - latitude) < 0.0000001 &&
                    abs(it.optDouble("longitude") - longitude) < 0.0000001 &&
                    abs(
                        OffsetDateTime.parse(it.optString("observed_at")).toInstant().toEpochMilli() -
                            OffsetDateTime.parse(observedAt).toInstant().toEpochMilli()
                    ) <= 1_000
            }
        assertTrue("The owner API must return the synthetic report just uploaded.", saved != null)
        assertEquals(latitude, saved!!.getDouble("latitude"), 0.0000001)
        assertEquals(longitude, saved.getDouble("longitude"), 0.0000001)
    }
}
