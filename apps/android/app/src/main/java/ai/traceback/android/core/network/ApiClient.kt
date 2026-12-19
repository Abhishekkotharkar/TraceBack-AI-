package ai.traceback.android.core.network

import ai.traceback.android.BuildConfig
import ai.traceback.android.core.security.SecureStore
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONArray
import org.json.JSONObject
import java.io.IOException
import java.util.concurrent.TimeUnit
import java.util.UUID

data class ApiFailure(val status: Int, override val message: String, val code: String? = null) : IOException(message)
data class ApiSession(val accessToken: String, val refreshToken: String, val userId: String, val profileComplete: Boolean, val phoneVerified: Boolean?)
data class ApiDevice(val id: String, val label: String, val platform: String, val epoch: Int = 1)
data class Enrollment(val deviceId: String, val installationId: String, val ownershipId: String, val challengeId: String, val challenge: String)

class ApiClient(private val secureStore: SecureStore, baseUrl: String = BuildConfig.API_BASE_URL) {
    private val base = baseUrl.trimEnd('/') + "/"
    private val jsonType = "application/json; charset=utf-8".toMediaType()
    private val http = OkHttpClient.Builder()
        .connectTimeout(8, TimeUnit.SECONDS).readTimeout(12, TimeUnit.SECONDS)
        .callTimeout(18, TimeUnit.SECONDS).build()

    private fun JSONObject.asPasswordSession() = ApiSession(getString("access_token"), getString("refresh_token"), getString("user_id"), true, if (has("phone_verified")) optBoolean("phone_verified") else null)
    suspend fun registerAccount(name: String, phone: String, email: String, password: String): ApiSession =
        call("POST", "api/v1/auth/register/email", JSONObject().put("name", name).put("phone", phone).put("email", email).put("password", password), false).asPasswordSession()
    suspend fun passwordLogin(email: String, password: String): ApiSession =
        call("POST", "api/v1/auth/login", JSONObject().put("email", email).put("password", password), false).asPasswordSession()
    suspend fun logout(): JSONObject = call("POST", "api/v1/auth/logout")
    suspend fun sendOtp(phone: String): JSONObject = call("POST", "api/v1/auth/otp/challenges", JSONObject().put("phone", phone), false)
    suspend fun startPhoneLink(phone: String): JSONObject = call("POST", "api/v1/auth/phone-link/challenges", JSONObject().put("phone", phone))
    suspend fun verifyPhoneLink(challengeId: String, code: String): JSONObject = call("POST", "api/v1/auth/phone-link/verify", JSONObject().put("challenge_id", challengeId).put("code", code))
    suspend fun verifyOtp(challengeId: String, code: String): ApiSession {
        val result = call("POST", "api/v1/auth/otp/verify", JSONObject().put("challenge_id", challengeId).put("code", code), false)
        return ApiSession(result.getString("access_token"), result.getString("refresh_token"), result.getString("user_id"), result.optBoolean("profile_complete", false), true)
    }
    suspend fun completeProfile(name: String, email: String, password: String): JSONObject =
        call("PUT", "api/v1/auth/profile", JSONObject().put("name", name).put("email", email).put("password", password))
    suspend fun devices(): List<ApiDevice> {
        val result = call("GET", "api/v1/devices")
        val rows = result.optJSONArray("__array") ?: JSONArray()
        return (0 until rows.length()).map { i -> rows.getJSONObject(i).let {
            ApiDevice(it.getString("id"), it.getString("label"), it.getString("platform"), it.optInt("ownership_epoch", 1))
        } }
    }
    suspend fun register(label: String, platform: String, publicKey: String, hardware: JSONObject): Enrollment {
        val response = call("POST", "api/v1/devices", JSONObject().put("label", label).put("platform", platform).put("public_key", publicKey).put("hardware_info", hardware))
        return response.toEnrollment()
    }
    suspend fun restore(deviceId: String, label: String, platform: String, publicKey: String, hardware: JSONObject): Enrollment {
        return call("POST", "api/v1/devices/$deviceId/installations", JSONObject().put("label", label).put("platform", platform).put("public_key", publicKey).put("hardware_info", hardware)).toEnrollment()
    }
    suspend fun prove(challengeId: String, signature: String): JSONObject = call("POST", "api/v1/installations/prove", JSONObject().put("challenge_id", challengeId).put("signature", signature))
    suspend fun passport(deviceId: String): JSONObject = call("GET", "api/v1/devices/$deviceId/passport")
    suspend fun consent(installationId: String, purpose: String, granted: Boolean): JSONObject =
        call("POST", "api/v1/installations/$installationId/consents", JSONObject().put("purpose", purpose).put("granted", granted))
    suspend fun reportLocationPermission(installationId: String, granted: Boolean): JSONObject =
        call("POST", "api/v1/installations/$installationId/permissions", JSONObject().put("purpose", "location").put("granted", granted))
    suspend fun registerImei(deviceId: String, imei: String): JSONObject =
        call("POST", "api/v1/devices/$deviceId/identifiers/imei", JSONObject().put("imei", imei))
    suspend fun uploadLocation(deviceId: String, payload: JSONObject): JSONObject = call("POST", "api/v1/devices/$deviceId/locations", payload)
    suspend fun locations(deviceId: String, limit: Int = 100): JSONObject = call("GET", "api/v1/devices/$deviceId/locations?limit=${limit.coerceIn(1, 200)}")
    suspend fun trustedContacts(): JSONArray = call("GET", "api/v1/trusted-contacts").optJSONArray("__array") ?: JSONArray()
    suspend fun contactInvitations(): JSONArray = call("GET", "api/v1/trusted-contacts/invitations").optJSONArray("__array") ?: JSONArray()
    suspend fun inviteContact(userId: String): JSONObject = call("POST", "api/v1/trusted-contacts", JSONObject().put("contact_user_id", userId).put("expires_in_days", 30))
    suspend fun acceptContact(contactId: String): JSONObject = call("POST", "api/v1/trusted-contacts/$contactId/accept")
    suspend fun revokeContact(contactId: String): JSONObject = call("DELETE", "api/v1/trusted-contacts/$contactId")
    suspend fun createEmergencyRescue(deviceId: String, contactIds: JSONArray, includeLocation: Boolean, activateLostMode: Boolean): JSONObject =
        call("POST", "api/v1/emergency-rescues", JSONObject().put("device_id", deviceId).put("contact_ids", contactIds).put("include_last_location", includeLocation).put("activate_lost_mode", activateLostMode).put("create_recovery_case", true).put("message", "Please contact me about device recovery."))
    suspend fun revokeEmergencyRescue(rescueId: String): JSONObject = call("DELETE", "api/v1/emergency-rescues/$rescueId")
    suspend fun protectionHealth(deviceId: String): JSONObject = call("GET", "api/v1/devices/$deviceId/protection-health")
    suspend fun protectionPreferences(deviceId: String): JSONObject = call("GET", "api/v1/devices/$deviceId/protection-preferences")
    suspend fun setLostMode(deviceId: String, enabled: Boolean): JSONObject = call("PUT", "api/v1/devices/$deviceId/lost-mode", JSONObject().put("enabled", enabled).put("idempotency_key", UUID.randomUUID().toString()))
    suspend fun pullRemoteCommands(installationId: String, proof: InstallationProof): JSONArray {
        val response = call("POST", "api/v1/installations/$installationId/commands/pull", proof.json(), authenticated = false)
        return response.optJSONArray("items") ?: JSONArray()
    }
    suspend fun acknowledgeRemoteCommand(commandId: String, installationId: String, proof: InstallationProof, status: String, failureCode: String? = null): JSONObject {
        val body = proof.json().put("installation_id", installationId).put("status", status)
        if (failureCode != null) body.put("failure_code", failureCode)
        return call("POST", "api/v1/remote-commands/$commandId/ack", body, authenticated = false)
    }
    suspend fun verifyMfa(code: String): JSONObject = call("POST", "api/v1/auth/mfa/totp/verify", JSONObject().put("code", code))
    suspend fun enrollMfa(): JSONObject = call("POST", "api/v1/auth/mfa/totp/enroll")
    suspend fun confirmMfa(code: String): JSONObject = call("POST", "api/v1/auth/mfa/totp/confirm", JSONObject().put("code", code))
    suspend fun createRecoveryCode(): JSONObject = call("POST", "api/v1/auth/recovery-codes")
    suspend fun accountSecurityStatus(): JSONObject = call("GET", "api/v1/auth/security-status")
    suspend fun setProtectionPreferences(deviceId: String, travel: Boolean, separation: Boolean, threshold: Int): JSONObject =
        call("PUT", "api/v1/devices/$deviceId/protection-preferences", JSONObject().put("travel_guard_enabled", travel).put("separation_enabled", separation).put("battery_alert_threshold", threshold))
    suspend fun createTransfer(deviceId: String, buyerPhone: String, method: String): JSONObject =
        call("POST", "api/v1/devices/$deviceId/transfers", JSONObject().put("buyer_phone", buyerPhone).put("method", method))
    suspend fun acceptTransfer(invitationToken: String): JSONObject =
        call("POST", "api/v1/ownership-transfers/accept", JSONObject().put("invitation_token", invitationToken))
    suspend fun completeTransfer(transferId: String, signature: String): JSONObject =
        call("POST", "api/v1/ownership-transfers/complete", JSONObject().put("transfer_id", transferId).put("signature", signature))
    suspend fun cancelTransfer(deviceId: String, transferId: String): JSONObject =
        call("POST", "api/v1/devices/$deviceId/transfers/$transferId/cancel")
    suspend fun transferReceipt(transferId: String): JSONObject =
        call("GET", "api/v1/ownership-transfers/$transferId/receipt")

    private fun JSONObject.toEnrollment() = Enrollment(getString("traceback_device_id"), getString("installation_id"), getString("device_ownership_id"), getString("enrollment_challenge_id"), getString("challenge"))

    private suspend fun call(method: String, path: String, body: JSONObject? = null, authenticated: Boolean = true): JSONObject = withContext(Dispatchers.IO) {
        val first = execute(method, path, body, if (authenticated) secureStore.accessToken() else null)
        if (first.code != 401 || !authenticated) return@withContext first.readJson()
        val refresh = secureStore.refreshToken()
        if (refresh.isNullOrBlank()) {
            secureStore.clearSession()
            throw ApiFailure(401, "Your session expired or is no longer valid. Sign in again.", "session_expired")
        }
        val session = try {
            execute("POST", "api/v1/auth/refresh", JSONObject().put("refresh_token", refresh), null).readJson()
        } catch (failure: ApiFailure) {
            if (!shouldDiscardSessionAfterRefresh(failure.status)) throw failure
            secureStore.clearSession()
            throw ApiFailure(401, "Your session expired or is no longer valid. Sign in again.", "session_expired")
        }
        secureStore.saveSession(session.getString("access_token"), session.getString("refresh_token"), session.optString("user_id", secureStore.userId().orEmpty()), if (session.has("phone_verified")) session.optBoolean("phone_verified") else secureStore.phoneVerified())
        try {
            execute(method, path, body, secureStore.accessToken()).readJson()
        } catch (failure: ApiFailure) {
            if (!shouldDiscardSessionAfterRefresh(failure.status)) throw failure
            secureStore.clearSession()
            throw ApiFailure(401, "Your session expired or is no longer valid. Sign in again.", "session_expired")
        }
    }

    private fun execute(method: String, path: String, body: JSONObject?, token: String?): okhttp3.Response {
        val request = Request.Builder().url(base + path.removePrefix("/"))
            .header("Accept", "application/json")
            .apply { if (token != null) header("Authorization", "Bearer $token") }
            .method(method, if (body == null) null else body.toString().toRequestBody(jsonType)).build()
        return http.newCall(request).execute()
    }

    private fun okhttp3.Response.readJson(): JSONObject {
        val code = code
        val payload = body.string()
        close()
        val obj = runCatching { JSONObject(payload) }.getOrElse {
            if (payload.trimStart().startsWith("[")) JSONObject().put("__array", JSONArray(payload)) else JSONObject()
        }
        if (code !in 200..299) {
            val error = obj.optJSONObject("error")
            val detail = obj.optJSONObject("detail")
            val failureCode = detail?.optString("code")?.takeIf(String::isNotBlank)
                ?: error?.optString("code")?.takeIf(String::isNotBlank)
            val message = error?.optString("message")?.takeIf(String::isNotBlank)
                ?: detail?.optString("message")?.takeIf(String::isNotBlank)
                ?: obj.optString("detail").takeIf(String::isNotBlank) ?: "Request failed ($code)."
            throw ApiFailure(code, message, failureCode)
        }
        return obj
    }
}

internal fun shouldDiscardSessionAfterRefresh(status: Int): Boolean = status == 401
