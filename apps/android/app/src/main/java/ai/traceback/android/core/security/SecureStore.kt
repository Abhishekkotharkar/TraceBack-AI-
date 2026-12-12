package ai.traceback.android.core.security

import android.content.Context
import android.annotation.SuppressLint
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.util.Base64
import java.security.KeyStore
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec
import javax.crypto.SecretKeyFactory
import javax.crypto.spec.PBEKeySpec
import java.security.MessageDigest
import java.security.SecureRandom

/** Encrypts small credentials and queue payloads with a non-exportable Android Keystore key. */
class SecureStore(context: Context) {
    private val prefs = context.getSharedPreferences("secure_v1", Context.MODE_PRIVATE)
    private val keyAlias = "traceback.local-data.aes-gcm.v1"
    private val key: SecretKey
        get() {
            val store = KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
            (store.getKey(keyAlias, null) as? SecretKey)?.let { return it }
            return KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore").run {
                init(KeyGenParameterSpec.Builder(keyAlias, KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT)
                    .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                    .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
                    .setRandomizedEncryptionRequired(true)
                    .build())
                generateKey()
            }
        }

    // Synchronous commit is intentional: losing a session/revocation write can
    // leave encrypted credentials or queued authorization state out of sync.
    @SuppressLint("ApplySharedPref", "UseKtx")
    @Synchronized fun put(name: String, value: String) {
        val cipher = Cipher.getInstance("AES/GCM/NoPadding").apply { init(Cipher.ENCRYPT_MODE, key) }
        val blob = cipher.iv + cipher.doFinal(value.toByteArray(Charsets.UTF_8))
        check(prefs.edit().putString(name, Base64.encodeToString(blob, Base64.NO_WRAP)).commit())
    }

    @Synchronized fun get(name: String): String? = runCatching {
        val blob = Base64.decode(prefs.getString(name, null) ?: return null, Base64.NO_WRAP)
        require(blob.size > 12)
        val cipher = Cipher.getInstance("AES/GCM/NoPadding")
        cipher.init(Cipher.DECRYPT_MODE, key, GCMParameterSpec(128, blob.copyOfRange(0, 12)))
        cipher.doFinal(blob.copyOfRange(12, blob.size)).toString(Charsets.UTF_8)
    }.getOrNull()

    @SuppressLint("ApplySharedPref", "UseKtx")
    @Synchronized fun remove(name: String) { prefs.edit().remove(name).commit() }

    fun encryptPayload(value: String): String {
        val cipher = Cipher.getInstance("AES/GCM/NoPadding").apply { init(Cipher.ENCRYPT_MODE, key) }
        return Base64.encodeToString(cipher.iv + cipher.doFinal(value.toByteArray(Charsets.UTF_8)), Base64.NO_WRAP)
    }
    fun decryptPayload(value: String): String {
        val blob = Base64.decode(value, Base64.NO_WRAP)
        require(blob.size > 12)
        val cipher = Cipher.getInstance("AES/GCM/NoPadding")
        cipher.init(Cipher.DECRYPT_MODE, key, GCMParameterSpec(128, blob.copyOfRange(0, 12)))
        return cipher.doFinal(blob.copyOfRange(12, blob.size)).toString(Charsets.UTF_8)
    }

    fun saveSession(access: String, refresh: String, userId: String, phoneVerified: Boolean? = null) {
        put("access", access); put("refresh", refresh); put("user_id", userId)
        if (phoneVerified == null) remove("phone_verified") else put("phone_verified", phoneVerified.toString())
    }
    fun accessToken(): String? = get("access")
    fun refreshToken(): String? = get("refresh")
    fun userId(): String? = get("user_id")
    fun phoneVerified(): Boolean? = get("phone_verified")?.toBooleanStrictOrNull()
    fun clearSession() { remove("access"); remove("refresh"); remove("user_id"); remove("phone_verified") }
    fun saveActiveDevice(deviceId: String, installationId: String) {
        put("active_device_id", deviceId); put("active_installation_id", installationId)
    }
    fun activeDeviceId(): String? = get("active_device_id")
    fun activeInstallationId(): String? = get("active_installation_id")
    fun saveDeviceIdentity(deviceId: String, installationId: String, keyAlias: String) {
        put("device_${deviceId}_installation", installationId); put("device_${deviceId}_key_alias", keyAlias)
        saveActiveDevice(deviceId, installationId)
    }
    fun deviceInstallationId(deviceId: String): String? = get("device_${deviceId}_installation")
    fun deviceKeyAlias(deviceId: String): String? = get("device_${deviceId}_key_alias")
    fun saveDeviceOwnershipEpoch(deviceId: String, epoch: Int) { require(epoch > 0); put("device_${deviceId}_ownership_epoch", epoch.toString()) }
    fun deviceOwnershipEpoch(deviceId: String): Int? = get("device_${deviceId}_ownership_epoch")?.toIntOrNull()
    fun setRemoteLostMode(deviceId: String, enabled: Boolean) { put("device_${deviceId}_remote_lost_mode", enabled.toString()) }
    fun remoteLostModeEnabled(deviceId: String): Boolean = get("device_${deviceId}_remote_lost_mode") == "true"
    fun setRemoteRingNotificationId(deviceId: String, notificationId: Int) { put("device_${deviceId}_remote_ring_notification", notificationId.toString()) }
    fun remoteRingNotificationId(deviceId: String): Int? = get("device_${deviceId}_remote_ring_notification")?.toIntOrNull()
    fun clearRemoteRingNotificationId(deviceId: String) { remove("device_${deviceId}_remote_ring_notification") }
    fun setLocationConsent(deviceId: String, granted: Boolean) { put("device_${deviceId}_location_consent", granted.toString()) }
    fun hasLocationConsent(deviceId: String): Boolean = get("device_${deviceId}_location_consent") == "true"

    fun setAppPin(pin: String) {
        require(pin.matches(Regex("^\\d{6,12}$"))) { "Use a 6 to 12 digit app PIN." }
        val salt = ByteArray(16).also(SecureRandom()::nextBytes)
        val chars = pin.toCharArray()
        val spec = PBEKeySpec(chars, salt, 180_000, 256)
        val hash = try { SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256").generateSecret(spec).encoded } finally { spec.clearPassword(); chars.fill(0.toChar()) }
        put("app_pin_verifier", Base64.encodeToString(salt, Base64.NO_WRAP) + ":" + Base64.encodeToString(hash, Base64.NO_WRAP))
    }
    fun appPinConfigured(): Boolean = get("app_pin_verifier") != null
    @Synchronized fun verifyAppPin(pin: String): Boolean = runCatching {
        if (!pin.matches(Regex("^\\d{6,12}$"))) return false
        val now = System.currentTimeMillis()
        val blockedUntil = get("app_pin_blocked_until")?.toLongOrNull() ?: 0L
        if (now < blockedUntil) return false
        val parts = (get("app_pin_verifier") ?: return false).split(":", limit = 2)
        val salt = Base64.decode(parts[0], Base64.NO_WRAP); val expected = Base64.decode(parts[1], Base64.NO_WRAP)
        val chars = pin.toCharArray(); val spec = PBEKeySpec(chars, salt, 180_000, 256)
        val actual = try { SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256").generateSecret(spec).encoded } finally { spec.clearPassword(); chars.fill(0.toChar()) }
        val valid=MessageDigest.isEqual(expected, actual)
        if (valid) { remove("app_pin_failures");remove("app_pin_blocked_until") }
        else {
            val failures=(get("app_pin_failures")?.toIntOrNull() ?: 0)+1
            put("app_pin_failures",failures.toString())
            if (failures>=5) { put("app_pin_failures","0");put("app_pin_blocked_until",(now+300_000L).toString()) }
        }
        valid
    }.getOrDefault(false)
}
