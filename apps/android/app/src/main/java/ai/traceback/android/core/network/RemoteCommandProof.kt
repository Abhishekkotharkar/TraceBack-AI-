package ai.traceback.android.core.network

import android.util.Base64
import ai.traceback.identity.DeviceIdentityKeyStore
import java.security.SecureRandom

data class InstallationProof(val epoch: Int, val timestamp: Long, val nonce: String, val signature: String) {
    fun json() = org.json.JSONObject()
        .put("ownership_epoch", epoch)
        .put("timestamp", timestamp)
        .put("nonce", nonce)
        .put("signature", signature)
}

/** Canonical P-256 installation proof shared with backend remote-command routes. */
object RemoteCommandProof {
    fun canonical(purpose: String, installationId: String, epoch: Int, timestamp: Long, nonce: String, vararg fields: String): ByteArray {
        require(purpose in setOf("commands-pull", "command-ack", "push-register", "push-revoke"))
        require(epoch > 0 && installationId.isNotBlank())
        return (listOf("traceback-$purpose-v1", installationId, epoch.toString(), timestamp.toString(), nonce) + fields)
            .joinToString("|").toByteArray(Charsets.UTF_8)
    }

    fun create(keys: DeviceIdentityKeyStore, keyAlias: String, purpose: String,
               installationId: String, epoch: Int, vararg fields: String): InstallationProof {
        val timestamp = System.currentTimeMillis() / 1000
        val nonceBytes = ByteArray(24).also(SecureRandom()::nextBytes)
        val nonce = Base64.encodeToString(nonceBytes, Base64.URL_SAFE or Base64.NO_WRAP or Base64.NO_PADDING)
        val canonical = canonical(purpose, installationId, epoch, timestamp, nonce, *fields)
        return InstallationProof(epoch, timestamp, nonce, keys.sign(keyAlias, canonical))
    }
}
