package ai.traceback.android.core.security

import androidx.biometric.BiometricManager
import androidx.biometric.BiometricPrompt
import androidx.core.content.ContextCompat
import androidx.fragment.app.FragmentActivity

fun confirmWithDeviceAuthentication(activity: FragmentActivity, title: String, onResult: (Boolean, String?) -> Unit) {
    val authenticators = BiometricManager.Authenticators.BIOMETRIC_STRONG or BiometricManager.Authenticators.DEVICE_CREDENTIAL
    if (BiometricManager.from(activity).canAuthenticate(authenticators) != BiometricManager.BIOMETRIC_SUCCESS) {
        onResult(false, "Device authentication is not configured or available.")
        return
    }
    val prompt = BiometricPrompt(activity, ContextCompat.getMainExecutor(activity), object : BiometricPrompt.AuthenticationCallback() {
        override fun onAuthenticationSucceeded(result: BiometricPrompt.AuthenticationResult) = onResult(true, null)
        override fun onAuthenticationError(errorCode: Int, errString: CharSequence) = onResult(false, errString.toString())
        override fun onAuthenticationFailed() = onResult(false, "Authentication was not confirmed.")
    })
    val info = BiometricPrompt.PromptInfo.Builder().setTitle(title).setSubtitle("Confirm this sensitive TraceBack action").setAllowedAuthenticators(authenticators).build()
    prompt.authenticate(info)
}
