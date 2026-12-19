package ai.traceback.android.features

import android.Manifest
import android.app.Application
import android.content.pm.PackageManager
import androidx.core.content.ContextCompat
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import ai.traceback.android.TraceBackApplication
import ai.traceback.android.core.location.LocationCapture
import ai.traceback.android.core.location.LocationAutoPreferences
import ai.traceback.android.core.location.LocationSessionPreferences
import ai.traceback.android.core.battery.BatteryGuardianPreferences
import ai.traceback.android.core.battery.BatteryGuardianScheduler
import ai.traceback.android.core.location.LocationSessionMode
import ai.traceback.android.core.location.LocationSessionState
import ai.traceback.android.core.location.SignedLocationReport
import ai.traceback.android.core.network.ApiDevice
import ai.traceback.android.core.network.ApiFailure
import ai.traceback.android.core.network.RemoteCommandProof
import ai.traceback.android.core.network.RemoteCommandNotifications
import ai.traceback.android.core.network.HardwareInfoCollector
import ai.traceback.android.core.storage.enqueueLocationSync
import ai.traceback.identity.DeviceIdentityKeyStore
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import org.json.JSONObject
import org.json.JSONArray

data class DeviceCard(val id: String, val label: String, val platform: String, val epoch: Int)
data class AppUiState(
    val phone: String = "", val otp: String = "", val challengeId: String? = null,
    val phoneLinkChallengeId: String? = null, val phoneLinkCode: String = "", val phoneLinkDevCode: String? = null,
    val registrationName: String = "", val registrationEmail: String = "", val registrationPassword: String = "", val confirmRegistrationPassword: String = "",
    val profileComplete: Boolean = false, val registrationFormValidated: Boolean = false, val phoneVerified: Boolean? = null,
    val devOtp: String? = null, val userId: String? = null, val signedIn: Boolean = false,
    val devices: List<DeviceCard> = emptyList(), val selectedDeviceId: String? = null,
    val selectedInstallationId: String? = null, val selectedOwnershipEpoch: Int? = null, val deviceLabel: String = "My phone",
    val imei: String = "", val result: String? = null, val error: String? = null,
    val busy: Boolean = false, val passport: Map<String, String> = emptyMap(),
    val location: String? = null, val queuePending: Int = 0, val queueBlocked: Int = 0,
    val phonePreview: LocationObservation? = null, val previewBusy: Boolean = false, val previewError: String? = null,
    val locationSessionStarting: Boolean = false, val locationSessionRunning: Boolean = false,
    val locationSessionMode: LocationSessionMode? = null, val sessionLocation: LocationObservation? = null,
    val recentSessionLocations: List<LocationObservation> = emptyList(),
    val locationSessionError: String? = null, val requestedLocationIntervalMs: Long = 60_000,
    val automaticLocationUpdatesEnabled: Boolean = false,
    val serverLocations: List<LocationObservation> = emptyList(), val localLocation: LocationObservation? = null,
    val hardware: JSONObject = JSONObject(), val locationConsent: Boolean = false,
    val locationPermissionGranted: Boolean = false,
    val protectionHealth: JSONObject = JSONObject(), val trustedContactRows: List<String> = emptyList(),
    val pendingContactRows: List<String> = emptyList(), val contactUserIdInput: String = "",
    val contactInvitationIdInput: String = "", val rescueContactIdInput: String = "",
    val includeRescueLocation: Boolean = false, val activateRescueLostMode: Boolean = false,
    val travelGuardEnabled: Boolean = false, val separationGuardEnabled: Boolean = false,
    val batteryAlertThreshold: Int = 15, val batteryGuardianEnabled: Boolean = false,
    val batteryGuardianThreshold: Int = 15, val appPinInput: String = "", val mfaCode: String = "",
    val mfaEnrollmentSecret: String? = null, val recoveryCodeOnce: String? = null,
    val accountSecurityStatusAvailable: Boolean? = null,
    val transferBuyerPhone: String = "", val transferMethod: String = "sale",
    val transferTokenInput: String = "", val transferIdInput: String = "",
    val transferBuyerUserId: String = "", val transferChallengeInput: String = "",
    val transferInvitationToken: String? = null, val transferInvitationExpires: String? = null,
    val transferPossessionChallenge: String? = null, val transferReceipt: JSONObject? = null,
    val appPinConfigured: Boolean = false, val securitySettingsUnlocked: Boolean = false,
    val lastRescueIds: List<String> = emptyList()
)

class MainViewModel(application: Application) : AndroidViewModel(application) {
    private val app = application as TraceBackApplication
    private val secure = app.secureStore
    private val api = app.api
    private val keys = DeviceIdentityKeyStore(secure)
    private var locationAuthorizationGeneration = 0L
    private val mutable = MutableStateFlow(AppUiState(
        signedIn = secure.accessToken() != null,
        userId = secure.userId(),
        selectedDeviceId = secure.activeDeviceId(),
        selectedInstallationId = secure.activeInstallationId(),
        phoneVerified = secure.phoneVerified(),
        hardware = HardwareInfoCollector.collect(application), appPinConfigured = secure.appPinConfigured(),
        automaticLocationUpdatesEnabled = automaticLocationUpdatesEnabled(
            LocationAutoPreferences.isEnabled(application),
            LocationSessionPreferences.isCloudReportingEnabled(application)
        ),
        batteryGuardianEnabled = BatteryGuardianPreferences.isEnabled(application),
        batteryGuardianThreshold = BatteryGuardianPreferences.threshold(application)
    ))
    val state: StateFlow<AppUiState> = mutable.asStateFlow()

    init {
        refreshQueue()
        viewModelScope.launch {
            LocationSessionState.state.collect { session ->
                val history = session.recentObservations.map {
                    LocationObservation(it.latitude, it.longitude, it.accuracyM.toDouble(), SignedLocationReport.serverTimestamp(it.observedAt), null, false, session.mode == LocationSessionMode.LOCAL)
                }
                mutable.update { old -> old.copy(
                    locationSessionStarting = session.starting, locationSessionRunning = session.running,
                    locationSessionMode = session.mode, sessionLocation = history.lastOrNull(), recentSessionLocations = history,
                    locationSessionError = session.error, requestedLocationIntervalMs = session.requestedIntervalMillis
                ) }
            }
        }
        if (mutable.value.signedIn) loadDevices()
    }
    fun updatePhone(v: String) = mutable.update { it.copy(phone = v, registrationFormValidated = false, error = null) }
    fun updateRegistrationName(v: String) = mutable.update { it.copy(registrationName = v.take(100), registrationFormValidated = false, error = null) }
    fun updateRegistrationEmail(v: String) = mutable.update { it.copy(registrationEmail = v.take(254), registrationFormValidated = false, error = null) }
    fun updateRegistrationPassword(v: String) = mutable.update { it.copy(registrationPassword = v.take(128), registrationFormValidated = false, error = null) }
    fun updateConfirmRegistrationPassword(v: String) = mutable.update { it.copy(confirmRegistrationPassword = v.take(128), registrationFormValidated = false, error = null) }
    fun updateOtp(v: String) = mutable.update { it.copy(otp = v.filter(Char::isDigit).take(6), error = null) }
    fun updatePhoneLinkCode(v: String) = mutable.update { it.copy(phoneLinkCode = v.filter(Char::isDigit).take(6), error = null) }
    fun updateLabel(v: String) = mutable.update { it.copy(deviceLabel = v.take(80), error = null) }
    fun updateImei(v: String) = mutable.update { it.copy(imei = v.filter(Char::isDigit).take(15), error = null) }
    fun updateContactUserId(v: String) = mutable.update { it.copy(contactUserIdInput = v.take(36), error = null) }
    fun updateContactInvitationId(v: String) = mutable.update { it.copy(contactInvitationIdInput = v.take(36), error = null) }
    fun updateRescueContactId(v: String) = mutable.update { it.copy(rescueContactIdInput = v.take(500), error = null) }
    fun setRescueLocation(v: Boolean) = mutable.update { it.copy(includeRescueLocation = v) }
    fun setRescueLostMode(v: Boolean) = mutable.update { it.copy(activateRescueLostMode = v) }
    fun setTravelGuard(v: Boolean) = mutable.update { it.copy(travelGuardEnabled = v) }
    fun setSeparationGuard(v: Boolean) = mutable.update { it.copy(separationGuardEnabled = v) }
    fun setBatteryThreshold(v: Int) = mutable.update { it.copy(batteryAlertThreshold = v.coerceIn(5, 50)) }
    fun setBatteryGuardianEnabled(enabled: Boolean) {
        val context = getApplication<Application>()
        val threshold = mutable.value.batteryGuardianThreshold
        BatteryGuardianPreferences.configure(context, enabled, threshold)
        BatteryGuardianScheduler.setEnabled(context, enabled)
        mutable.update { it.copy(batteryGuardianEnabled = enabled, result = if (enabled) "Best-effort local battery alerts enabled on this phone." else "Local battery alerts paused.") }
    }
    fun setBatteryGuardianThreshold(v: Int) {
        val threshold = v.coerceIn(5, 50)
        val context = getApplication<Application>()
        BatteryGuardianPreferences.configure(context, mutable.value.batteryGuardianEnabled, threshold)
        mutable.update { it.copy(batteryGuardianThreshold = threshold) }
    }
    fun updateTransferBuyerPhone(value: String) = mutable.update { it.copy(transferBuyerPhone = value.take(20), error = null) }
    fun setTransferMethod(value: String) { if (value in setOf("sale", "gift", "second_hand")) mutable.update { it.copy(transferMethod = value) } }
    fun updateTransferToken(value: String) = mutable.update { it.copy(transferTokenInput = value.take(128), error = null) }
    fun updateTransferId(value: String) = mutable.update { it.copy(transferIdInput = value.take(36), error = null) }
    fun updateTransferBuyerUserId(value: String) = mutable.update { it.copy(transferBuyerUserId = value.take(36), error = null) }
    fun updateTransferChallenge(value: String) = mutable.update { it.copy(transferChallengeInput = value.take(128), error = null) }

    fun createOwnershipTransferInvitation() = runRequest {
        val value = mutable.value
        require(secure.appPinConfigured()) { "Set an app PIN before creating an ownership transfer." }
        require(value.phoneVerified == true) { "The seller account must have a verified phone number." }
        require(value.protectionHealth.optBoolean("mfa_enabled", false)) { "Set up authenticator MFA in Security before transferring ownership." }
        val device = value.selectedDeviceId ?: error("Select the device you own first.")
        val installation = value.selectedInstallationId ?: error("This phone must have the active enrolled installation key to prove device possession.")
        require(secure.deviceInstallationId(device) == installation) { "The selected installation is not the active key for this device." }
        require(secure.deviceKeyAlias(device) != null) { "The installation signing key is unavailable on this phone." }
        val phone = value.transferBuyerPhone.trim()
        require(phone.matches(Regex("^\\+[1-9]\\d{7,14}$"))) { "Enter the buyer's phone number with country code." }
        require(value.transferMethod in setOf("sale", "gift", "second_hand")) { "Choose a transfer type." }
        verifyFreshMfaForTransfer()
        val response = api.createTransfer(device, phone, value.transferMethod)
        mutable.update { it.copy(
            transferIdInput = response.getString("transfer_id"),
            transferInvitationToken = response.getString("invitation_token"),
            transferInvitationExpires = response.optString("expires_at").takeIf(String::isNotBlank),
            result = "Invitation created. Share the expiring link only with the intended buyer; their verified phone must match."
        ) }
    }

    fun acceptOwnershipTransferInvitation() = runRequest {
        require(secure.appPinConfigured()) { "Set an app PIN before accepting an ownership transfer." }
        require(mutable.value.phoneVerified == true) { "Buyer account phone verification is required to accept this invitation." }
        val input = mutable.value.transferTokenInput.trim()
        val token = input.substringAfter("traceback://transfer/", input).substringBefore('?').trim()
        require(token.length in 40..128) { "Enter the expiring invitation token or TraceBack transfer link." }
        val response = api.acceptTransfer(token)
        mutable.update { it.copy(
            transferIdInput = response.getString("transfer_id"),
            transferPossessionChallenge = response.getString("device_possession_challenge"),
            transferTokenInput = "",
            result = "Invitation accepted. The seller must confirm possession from the enrolled device before ownership changes."
        ) }
    }

    fun completeOwnershipTransfer() = runRequest {
        val value = mutable.value
        require(secure.appPinConfigured()) { "Set an app PIN before confirming ownership transfer." }
        require(value.phoneVerified == true) { "Seller account phone verification is required." }
        require(value.protectionHealth.optBoolean("mfa_enabled", false)) { "Set up authenticator MFA in Security before transferring ownership." }
        val device = value.selectedDeviceId ?: error("Select the device you currently own.")
        val installation = value.selectedInstallationId ?: error("Use the enrolled seller phone to prove device possession.")
        require(secure.deviceInstallationId(device) == installation) { "This phone is not the active enrolled installation for the selected device." }
        val alias = secure.deviceKeyAlias(device) ?: error("The active installation signing key is unavailable.")
        val epoch = value.devices.firstOrNull { it.id == device }?.epoch ?: value.selectedOwnershipEpoch ?: error("Refresh the device ownership epoch first.")
        val transferId = value.transferIdInput.trim()
        val buyerId = value.transferBuyerUserId.trim()
        val challenge = value.transferChallengeInput.trim()
        val proof = OwnershipTransferProof.payload(transferId, challenge, buyerId, epoch)
        verifyFreshMfaForTransfer()
        val signature = keys.sign(alias, proof)
        val completed = api.completeTransfer(transferId, signature)
        mutable.update { old -> old.copy(
            transferInvitationToken = null,
            transferInvitationExpires = null,
            transferPossessionChallenge = null,
            transferBuyerUserId = "",
            transferChallengeInput = "",
            transferReceipt = null,
            result = if (completed.optBoolean("new_owner_reenrollment_required")) "Transfer completed. Your old device access was revoked; the new owner must enroll a fresh installation." else "Transfer completed. Refresh for the transfer receipt."
        ) }
        val receipt = runCatching { api.transferReceipt(transferId) }.getOrNull()
        val devices = runCatching { api.devices().map { DeviceCard(it.id, it.label, it.platform, it.epoch) } }.getOrNull()
        mutable.update { old -> old.copy(
            devices = devices ?: old.devices,
            selectedDeviceId = devices?.firstOrNull()?.id,
            selectedInstallationId = null,
            selectedOwnershipEpoch = devices?.firstOrNull()?.epoch,
            transferReceipt = receipt,
            result = if (completed.optBoolean("new_owner_reenrollment_required")) "Transfer completed. Your old device access was revoked; the new owner must enroll a fresh installation." else "Transfer completed; refresh the redacted receipt when online."
        ) }
    }

    fun cancelOwnershipTransfer() = runRequest {
        val value = mutable.value
        require(value.protectionHealth.optBoolean("mfa_enabled", false)) { "Authenticator MFA is required to cancel an ownership transfer." }
        val device = value.selectedDeviceId ?: error("Select the device you currently own.")
        val transferId = value.transferIdInput.trim().also { require(it.matches(Regex("^[0-9a-fA-F-]{36}$"))) { "Enter a valid transfer ID." } }
        verifyFreshMfaForTransfer()
        api.cancelTransfer(device, transferId)
        mutable.update { it.copy(transferInvitationToken = null, transferInvitationExpires = null, transferPossessionChallenge = null, result = "Pending transfer invitation cancelled.") }
    }
    fun updateAppPin(v: String) = mutable.update { it.copy(appPinInput = v.filter(Char::isDigit).take(12), error = null) }
    fun updateMfaCode(v: String) = mutable.update { it.copy(mfaCode = v.filter(Char::isDigit).take(6), error = null) }
    fun configureAppPin() = runRequest {
        require(!secure.appPinConfigured()) { "An app PIN is already configured. Use it for sensitive confirmations." }
        secure.setAppPin(mutable.value.appPinInput)
        mutable.update { it.copy(appPinInput = "", appPinConfigured = true, securitySettingsUnlocked = true, result = "App PIN is stored encrypted under Android Keystore protection.") }
    }
    fun verifyAppPin(): Boolean {
        val ok=secure.verifyAppPin(mutable.value.appPinInput)
        mutable.update { it.copy(appPinInput="", error = if (ok) null else "App PIN is not set, temporarily locked after failures, or did not match.") }
        return ok
    }
    fun showSecurityError(message: String) { mutable.update { it.copy(error = message) } }
    fun unlockSecuritySettings() { mutable.update { it.copy(securitySettingsUnlocked = true) } }
    fun lockSecuritySettings() { mutable.update { it.copy(securitySettingsUnlocked = false, mfaEnrollmentSecret = null, recoveryCodeOnce = null, mfaCode = "") } }
    fun beginMfaEnrollment() = runRequest {
        val response = api.enrollMfa()
        mutable.update { it.copy(mfaEnrollmentSecret = response.getString("secret"), mfaCode = "", result = "Authenticator setup started. Add the secret to your authenticator and confirm within five minutes.") }
    }
    fun confirmMfaEnrollment() = runRequest {
        val code = mutable.value.mfaCode
        require(code.matches(Regex("^\\d{6}$"))) { "Enter the current six-digit authenticator code." }
        val response = api.confirmMfa(code)
        require(response.optBoolean("enabled")) { "The server did not confirm authenticator enrollment." }
        mutable.update { old -> old.copy(
            mfaEnrollmentSecret = null,
            mfaCode = "",
            protectionHealth = JSONObject(old.protectionHealth.toString()).put("mfa_enabled", true),
            accountSecurityStatusAvailable = true,
            result = "Authenticator MFA is enabled."
        ) }
        loadProtection()
    }
    fun issueRecoveryCode() = runRequest {
        verifyMfaStepUpIfConfigured()
        val response = api.createRecoveryCode()
        mutable.update { it.copy(recoveryCodeOnce = response.getString("recovery_code"), result = "A new single-use recovery code is shown once. Store it somewhere private.") }
        loadProtection()
    }
    fun clearMessage() = mutable.update { it.copy(error = null, result = null) }

    fun sendOtp(onSuccess: () -> Unit) = runRequest {
        val phone = mutable.value.phone.trim()
        require(phone.matches(Regex("^\\+[1-9]\\d{7,14}$"))) { "Enter your phone number with country code, for example +919876543210." }
        val challenge = api.sendOtp(phone)
        mutable.update { it.copy(challengeId = challenge.getString("challenge_id"), devOtp = challenge.optString("development_code").takeIf(String::isNotBlank), result = "Verification code requested.") }
        onSuccess()
    }
    fun verifyOtp(onSuccess: () -> Unit) = runRequest {
        val challenge = mutable.value.challengeId ?: error("Request a verification code first.")
        val session = api.verifyOtp(challenge, mutable.value.otp)
        secure.saveSession(session.accessToken, session.refreshToken, session.userId, session.phoneVerified)
        mutable.update { it.copy(signedIn = true, userId = session.userId, profileComplete = session.profileComplete, phoneVerified = session.phoneVerified, result = "Phone number verified.", error = null) }
        if (!session.profileComplete && registrationFieldsReady()) completeProfileRequest()
        if (mutable.value.profileComplete) loadDevices()
        onSuccess()
    }

    fun registerAccount(onSuccess: () -> Unit) = runRequest {
        validateRegistrationFields()
        val phone = mutable.value.phone.trim()
        require(phone.matches(Regex("^\\+[1-9]\\d{7,14}$"))) { "Enter your phone number with country code, for example +919876543210." }
        val value = mutable.value
        val session = api.registerAccount(value.registrationName.trim(), phone, value.registrationEmail.trim(), value.registrationPassword)
        secure.saveSession(session.accessToken, session.refreshToken, session.userId, false)
        mutable.update { it.copy(signedIn = true, userId = session.userId, profileComplete = true, phoneVerified = false, registrationPassword = "", confirmRegistrationPassword = "", result = "Account created. Phone verification is pending.", error = null) }
        onSuccess()
    }

    fun passwordLogin(onSuccess: () -> Unit) = runRequest {
        require(mutable.value.registrationEmail.isNotBlank()) { "Enter your email address." }
        require(mutable.value.registrationPassword.isNotEmpty()) { "Enter your password." }
        val session = api.passwordLogin(mutable.value.registrationEmail.trim(), mutable.value.registrationPassword)
        secure.saveSession(session.accessToken, session.refreshToken, session.userId, session.phoneVerified)
        mutable.update { it.copy(signedIn = true, userId = session.userId, profileComplete = true, phoneVerified = session.phoneVerified, registrationPassword = "", confirmRegistrationPassword = "", error = null) }
        loadDevices()
        onSuccess()
    }

    fun requestPhoneLinkCode() = runRequest {
        val phone = mutable.value.phone.trim()
        require(phone.matches(Regex("^\\+[1-9]\\d{7,14}$"))) { "Enter the phone number you own in international format, for example +919876543210." }
        val challenge = api.startPhoneLink(phone)
        mutable.update { it.copy(phoneLinkChallengeId = challenge.getString("challenge_id"), phoneLinkCode = "", phoneLinkDevCode = challenge.optString("development_code").takeIf(String::isNotBlank), result = if (challenge.has("development_code")) "A development-only test code is ready." else "A verification code request was accepted.", error = null) }
    }

    fun verifyPhoneLink(onSuccess: () -> Unit) = runRequest {
        val challenge = mutable.value.phoneLinkChallengeId ?: error("Request a phone verification code first.")
        val code = mutable.value.phoneLinkCode
        require(code.matches(Regex("^\\d{6}$"))) { "Enter the six-digit verification code." }
        val response = api.verifyPhoneLink(challenge, code)
        require(response.optBoolean("phone_verified")) { "The server did not confirm phone ownership." }
        secure.saveSession(secure.accessToken().orEmpty(), secure.refreshToken().orEmpty(), secure.userId().orEmpty(), true)
        mutable.update { it.copy(phoneVerified = true, phoneLinkChallengeId = null, phoneLinkCode = "", phoneLinkDevCode = null, result = "Phone ownership verified for this account.", error = null) }
        loadDevices()
        onSuccess()
    }

    fun completeProfile(onSuccess: () -> Unit) = runRequest {
        validateRegistrationFields()
        require(mutable.value.signedIn) { "Verify your phone number before completing registration." }
        completeProfileRequest()
        loadDevices()
        onSuccess()
    }

    private fun registrationFieldsReady() = mutable.value.registrationName.isNotBlank() && mutable.value.registrationEmail.isNotBlank() && mutable.value.registrationPassword.isNotBlank() && mutable.value.confirmRegistrationPassword.isNotBlank()
    private fun validateRegistrationFields() {
        val value = mutable.value
        require(value.registrationName.trim().isNotEmpty()) { "Enter your name." }
        require(value.registrationEmail.trim().matches(Regex("^[^\\s@]+@[^\\s@]+\\.[^\\s@]+$"))) { "Enter a valid email address." }
        require(value.registrationPassword.length >= 12) { "Password must contain at least 12 characters." }
        require(value.registrationPassword == value.confirmRegistrationPassword) { "Passwords do not match." }
    }
    private suspend fun completeProfileRequest() {
        val value = mutable.value
        api.completeProfile(value.registrationName.trim(), value.registrationEmail.trim(), value.registrationPassword)
        mutable.update { it.copy(profileComplete = true, registrationPassword = "", confirmRegistrationPassword = "", result = "Registration completed.", error = null) }
    }

    fun loadDevices() = runRequest {
        val owner = mutable.value.userId ?: return@runRequest
        val devices = api.devices().map { DeviceCard(it.id, it.label, it.platform, it.epoch) }
        if (mutable.value.userId != owner || !mutable.value.signedIn) return@runRequest
        devices.forEach { secure.saveDeviceOwnershipEpoch(it.id, it.epoch) }
        mutable.update { old ->
            val selected = old.selectedDeviceId?.takeIf { id -> devices.any { it.id == id } } ?: devices.firstOrNull()?.id
            val selectedCard = devices.firstOrNull { it.id == selected }
            val retain = selected != null && selected == old.selectedDeviceId && selectedCard?.epoch == old.selectedOwnershipEpoch
            old.copy(
                serverLocations = if (retain) old.serverLocations else emptyList(),
                localLocation = if (retain) old.localLocation else null,
                location = if (retain) old.location else null,
                devices = devices,
                selectedDeviceId = selected,
                selectedInstallationId = selected?.let(secure::deviceInstallationId),
                selectedOwnershipEpoch = selectedCard?.epoch,
                locationConsent = selected?.let(secure::hasLocationConsent) == true,
                result = if (devices.isEmpty()) "No registered devices yet." else null
            )
        }
        mutable.value.selectedDeviceId?.let { syncLocationPermissionState(it) }
        val first = mutable.value.devices.firstOrNull()
        if (first != null && mutable.value.selectedInstallationId == null) selectDevice(first.id)
        mutable.value.selectedDeviceId?.let { deviceId -> runCatching { syncCommandsForLocalInstallation(deviceId) } }
    }

    fun selectDevice(id: String) = runRequest {
        mutable.update { it.copy(selectedDeviceId = id, protectionHealth = JSONObject(), serverLocations = emptyList(), localLocation = null, location = null, passport = emptyMap()) }
        api.passport(id).let { passport ->
            mutable.update { it.copy(passport = passport.keys().asSequence().associateWith { key -> passport.optString(key) }) }
        }
        val install = secure.deviceInstallationId(id)
        val epoch = mutable.value.devices.firstOrNull { it.id == id }?.epoch ?: secure.deviceOwnershipEpoch(id) ?: 1
        secure.saveDeviceOwnershipEpoch(id, epoch)
        mutable.update { it.copy(selectedInstallationId = install, selectedOwnershipEpoch = epoch, locationConsent = secure.hasLocationConsent(id)) }
        syncLocationPermissionState(id)
        refreshQueue()
    }

    fun loadDevicePassport() = runRequest {
        val deviceId = mutable.value.selectedDeviceId ?: error("Select a device you own first.")
        val passport = api.passport(deviceId)
        mutable.update {
            it.copy(passport = passport.keys().asSequence().associateWith { key -> passport.optString(key) }, error = null)
        }
    }

    fun registerDevice(onSuccess: () -> Unit) = runRequest {
        val existingId = secure.activeDeviceId()
        val existing = existingId?.let { id -> mutable.value.devices.firstOrNull { it.id == id } }
        val existingInstallation = existing?.let { secure.deviceInstallationId(it.id) }
        val existingKeyAlias = existing?.let { secure.deviceKeyAlias(it.id) }
        if (existing != null && existingInstallation != null && existingKeyAlias != null) {
            val passport = api.passport(existing.id)
            mutable.update { old -> old.copy(
                selectedDeviceId = existing.id,
                selectedInstallationId = existingInstallation,
                selectedOwnershipEpoch = existing.epoch,
                passport = passport.keys().asSequence().associateWith { key -> passport.optString(key) },
                result = "This phone is already registered. No duplicate device was created.",
                error = null
            ) }
            onSuccess()
            return@runRequest
        }
        val label = mutable.value.deviceLabel.trim().ifBlank { "My phone" }
        val alias = keys.createInstallationKey()
        var completed = false
        try {
            val hardware = HardwareInfoCollector.collect(getApplication())
            val pending = api.register(label, "android", keys.publicKeyBase64(alias), hardware)
            api.prove(pending.challengeId, keys.signChallenge(alias, pending.challenge))
            keys.completeEnrollment(pending.deviceId, pending.installationId, alias)
            secure.saveDeviceOwnershipEpoch(pending.deviceId, 1)
            completed = true
            mutable.update { it.copy(selectedDeviceId = pending.deviceId, selectedInstallationId = pending.installationId, result = "Device protection activated on this installation.", error = null) }
            loadDevices(); api.passport(pending.deviceId).let { p -> mutable.update { it.copy(passport = p.keys().asSequence().associateWith { key -> p.optString(key) }) } }
            onSuccess()
        } finally { if (!completed) keys.discard(alias) }
    }

    fun restoreDevice(deviceId: String, onSuccess: () -> Unit) = runRequest {
        val oldDevice = deviceId
        require(mutable.value.phoneVerified == true) { "Verify phone ownership before restoring this device." }
        require(mutable.value.devices.any { it.id == oldDevice }) { "Select a device returned by your signed-in account before restoring it." }
        val alias = keys.createInstallationKey()
        var completed = false
        try {
            val pending = api.restore(oldDevice, mutable.value.deviceLabel, "android", keys.publicKeyBase64(alias), HardwareInfoCollector.collect(getApplication()))
            api.prove(pending.challengeId, keys.signChallenge(alias, pending.challenge))
            keys.completeRotation(pending.deviceId, pending.installationId, alias)
            val epoch = mutable.value.devices.firstOrNull { it.id == oldDevice }?.epoch ?: secure.deviceOwnershipEpoch(oldDevice) ?: 1
            secure.saveDeviceOwnershipEpoch(pending.deviceId, epoch)
            completed = true
            val passport = runCatching { api.passport(pending.deviceId) }.getOrNull()
            mutable.update { old -> old.copy(
                selectedDeviceId = pending.deviceId,
                selectedInstallationId = pending.installationId,
                selectedOwnershipEpoch = epoch,
                passport = passport?.keys()?.asSequence()?.associateWith { key -> passport.optString(key) } ?: old.passport,
                result = "New installation key verified for the selected owner-held device.",
                error = null
            ) }
            loadDevices()
            onSuccess()
        } finally { if (!completed) keys.discard(alias) }
    }

    fun registerImei() = runRequest {
        val device = mutable.value.selectedDeviceId ?: error("Select an owned device first.")
        val imei = mutable.value.imei
        require(imei.matches(Regex("^\\d{15}$"))) { "Enter a 15-digit IMEI." }
        val response = api.registerImei(device, imei)
        mutable.update { it.copy(result = "Registered ${response.getString("masked_value")}; checksum checked only.", imei = "", error = null) }
    }

    fun setConsent(purpose: String, granted: Boolean) = runRequest {
        val requested = mutable.value
        val installation = requested.selectedInstallationId ?: error("Register this installation first.")
        api.consent(installation, purpose, granted)
        if (purpose == "location") {
            locationAuthorizationGeneration++
            requested.selectedDeviceId?.let { deviceId -> secure.setLocationConsent(deviceId, granted) }
            if (!granted) {
                app.eventQueue.purgeLocations()
                if (LocationSessionState.state.value.mode == LocationSessionMode.CLOUD) stopLocationSession()
            }
        }
        mutable.update { current ->
            if (current.userId != requested.userId) return@update current
            current.copy(
                locationConsent = if (purpose == "location" && current.selectedDeviceId == requested.selectedDeviceId) granted else current.locationConsent,
                serverLocations = if (purpose == "location" && !granted) emptyList() else current.serverLocations,
                localLocation = if (purpose == "location" && !granted) null else current.localLocation,
                location = if (purpose == "location" && !granted) null else current.location,
                result = if (granted) "Permission consent recorded." else "Consent withdrawn; queued location evidence was removed.",
                error = null
            )
        }
        refreshQueue()
    }

    fun previewPermissionDenied() {
        mutable.update { it.copy(phonePreview = null, previewError = "Location permission was denied. Allow location in Android app settings, then try again.") }
    }

    fun showMyLocation() {
        if (mutable.value.previewBusy) return
        viewModelScope.launch {
            mutable.update { it.copy(previewBusy = true, previewError = null, phonePreview = null) }
            try {
                val context = getApplication<Application>()
                val allowed = ContextCompat.checkSelfPermission(context, Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED ||
                    ContextCompat.checkSelfPermission(context, Manifest.permission.ACCESS_COARSE_LOCATION) == PackageManager.PERMISSION_GRANTED
                require(allowed) { "Allow location permission to show this phone on the map." }
                val manager = context.getSystemService(android.content.Context.LOCATION_SERVICE) as android.location.LocationManager
                require(androidx.core.location.LocationManagerCompat.isLocationEnabled(manager)) { "Phone Location is switched off. Open Location settings and turn it on." }
                val fix = kotlinx.coroutines.withTimeoutOrNull(25_000) { LocationCapture(context).current() }
                    ?: error("No location fix yet. Move near a window or outdoors and try again.")
                if (LocationSessionState.state.value.mode == LocationSessionMode.LOCAL && LocationSessionState.state.value.running) {
                    LocationSessionState.observe(fix)
                } else {
                    mutable.update { it.copy(phonePreview = LocationObservation(fix.latitude, fix.longitude, fix.accuracyM.toDouble(), SignedLocationReport.serverTimestamp(fix.observedAt), null, false, true)) }
                }
            } catch (cancelled: kotlinx.coroutines.CancellationException) {
                throw cancelled
            } catch (failure: Exception) {
                mutable.update { it.copy(previewError = failure.message ?: "Unable to get this phone's location. Try again.") }
            } finally {
                mutable.update { it.copy(previewBusy = false) }
            }
        }
    }

    /** Starts an explicit foreground location session from a visible user action. */
    fun startLocalLocationSession() {
        val context = getApplication<Application>()
        val locationEnabled = runCatching {
            androidx.core.location.LocationManagerCompat.isLocationEnabled(context.getSystemService(android.content.Context.LOCATION_SERVICE) as android.location.LocationManager)
        }.getOrDefault(false)
        if (!locationEnabled) {
            mutable.update { it.copy(locationSessionError = "Turn on Location in Android settings, then start updates again.") }
            return
        }
        val allowed = ContextCompat.checkSelfPermission(context, Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED ||
            ContextCompat.checkSelfPermission(context, Manifest.permission.ACCESS_COARSE_LOCATION) == PackageManager.PERMISSION_GRANTED
        if (!allowed) {
            mutable.update { it.copy(locationSessionError = "Allow location access, then start updates again.") }
            return
        }
        LocationSessionState.starting(LocationSessionMode.LOCAL)
        val intent = android.content.Intent(context, ai.traceback.android.core.location.LocationCaptureService::class.java)
            .setAction(ai.traceback.android.core.location.LocationCaptureService.ACTION_START_LOCAL)
        runCatching { androidx.core.content.ContextCompat.startForegroundService(context, intent) }
            .onFailure { LocationSessionState.startFailed("Android could not start location updates. Check the permissions and notification, then try again.") }
    }

    fun refreshAutomaticLocationUpdatesPreference(): Boolean {
        val context = getApplication<Application>()
        val enabled = automaticLocationUpdatesEnabled(
            LocationAutoPreferences.isEnabled(context),
            LocationSessionPreferences.isCloudReportingEnabled(context)
        )
        mutable.update { it.copy(automaticLocationUpdatesEnabled = enabled) }
        return enabled
    }

    fun setAutomaticLocationUpdatesEnabled(enabled: Boolean) {
        val context = getApplication<Application>()
        LocationAutoPreferences.setEnabled(context, enabled)
        if (!enabled) LocationSessionPreferences.setCloudReportingEnabled(context, false)
        mutable.update { it.copy(automaticLocationUpdatesEnabled = enabled, locationSessionError = null) }
        val session = LocationSessionState.state.value
        if (shouldStopLocationSessionAfterPreferenceChange(enabled, session.running, session.starting)) {
            stopLocationSession()
        }
    }

    fun resumeAutomaticLocationUpdatesIfAllowed() {
        val context = getApplication<Application>()
        val session = LocationSessionState.state.value
        if (session.running || session.starting || (session.mode == LocationSessionMode.CLOUD && session.running)) return
        val mode = LocationSessionPreferences.resumeMode(
            LocationSessionPreferences.isCloudReportingEnabled(context),
            refreshAutomaticLocationUpdatesPreference()
        ) ?: return
        if (mode == LocationSessionMode.LOCAL) {
            startLocalLocationSession()
            return
        }

        val locationAllowed = ContextCompat.checkSelfPermission(context, Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED ||
            ContextCompat.checkSelfPermission(context, Manifest.permission.ACCESS_COARSE_LOCATION) == PackageManager.PERMISSION_GRANTED
        val backgroundAllowed = android.os.Build.VERSION.SDK_INT < 29 ||
            ContextCompat.checkSelfPermission(context, Manifest.permission.ACCESS_BACKGROUND_LOCATION) == PackageManager.PERMISSION_GRANTED
        val notificationsAllowed = (android.os.Build.VERSION.SDK_INT < 33 ||
            ContextCompat.checkSelfPermission(context, Manifest.permission.POST_NOTIFICATIONS) == PackageManager.PERMISSION_GRANTED) &&
            androidx.core.app.NotificationManagerCompat.from(context).areNotificationsEnabled()
        val device = secure.activeDeviceId()
        val authorized = secure.accessToken() != null && secure.activeInstallationId() != null &&
            device != null && secure.hasLocationConsent(device)
        if (!locationAllowed || !backgroundAllowed || !notificationsAllowed || !authorized) {
            mutable.update { it.copy(locationSessionError = "Cloud reporting is paused. Recheck location permission, notifications, device enrollment and location consent in Recovery.") }
            return
        }
        LocationSessionState.starting(LocationSessionMode.CLOUD)
        val intent = android.content.Intent(context, ai.traceback.android.core.location.LocationCaptureService::class.java)
            .setAction(ai.traceback.android.core.location.LocationCaptureService.ACTION_START)
        runCatching { androidx.core.content.ContextCompat.startForegroundService(context, intent) }
            .onFailure { LocationSessionState.startFailed("Android could not resume cloud reporting. Open Recovery, check permissions and retry.") }
    }

    fun markLocationPermissionPromptedIfFirst(): Boolean = LocationAutoPreferences.markLocationPromptedIfFirst(getApplication())
    fun markNotificationPermissionPromptedIfFirst(): Boolean = LocationAutoPreferences.markNotificationPromptedIfFirst(getApplication())

    fun showLocationSessionError(message: String) {
        mutable.update { it.copy(locationSessionError = message) }
    }

    fun stopLocationSession() {
        val context = getApplication<Application>()
        val intent = android.content.Intent(context, ai.traceback.android.core.location.LocationCaptureService::class.java)
            .setAction(ai.traceback.android.core.location.LocationCaptureService.ACTION_STOP)
        context.startService(intent)
    }

    fun captureLocation() = runRequest {
        val context = getApplication<Application>()
        val granted = ContextCompat.checkSelfPermission(context, Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED ||
            ContextCompat.checkSelfPermission(context, Manifest.permission.ACCESS_COARSE_LOCATION) == PackageManager.PERMISSION_GRANTED
        require(granted) { "Allow location access from Permission Settings before requesting a location." }
        val device = mutable.value.selectedDeviceId ?: error("Register and select a device first.")
        require(mutable.value.locationConsent && secure.hasLocationConsent(device)) { "Enable and record location consent before collecting a location." }
        syncLocationPermissionState(device)
        val fix = LocationCapture(context).current() ?: error("Location is unavailable right now.")
        val epoch = mutable.value.selectedOwnershipEpoch ?: secure.deviceOwnershipEpoch(device) ?: error("Refresh this device's ownership before reporting location.")
        val report = SignedLocationReport.create(context, secure, keys, device, epoch, fix)
        val id = app.eventQueue.enqueueLocation(device, report, fix.observedAt)
        val observed = android.text.format.DateFormat.format("yyyy-MM-dd HH:mm:ss", java.util.Date(fix.observedAt))
        mutable.update { it.copy(location = "${fix.latitude}, ${fix.longitude} | +/-${fix.accuracyM.toInt()} m | $observed", localLocation = LocationObservation(fix.latitude, fix.longitude, fix.accuracyM.toDouble(), SignedLocationReport.serverTimestamp(fix.observedAt), null, false, true), result = "Location report queued securely as $id.", error = null) }
        refreshQueue()
        try {
            api.uploadLocation(device, report)
            app.eventQueue.remove(id)
            mutable.update { it.copy(result = "The server accepted this location report. Refresh to load its saved timestamp and status.") }
            loadLocationsForSelectedDevice()
        } catch (failure: Throwable) {
            if (failure is ApiFailure && failure.status in 400..499 && failure.status != 408 && failure.status != 429) {
                app.eventQueue.mark(id, "rejected_server")
                val message = reconcileLocationAuthorizationDenied(device, failure)
                if (message != null) throw ApiFailure(failure.status, message, failure.code)
                throw failure
            }
            enqueueLocationSync(context)
            mutable.update { it.copy(result = "Saved on this phone; server upload is waiting for connectivity.") }
        }
        refreshQueue()
    }

    fun loadLocations() = runRequest {
        mutable.update { it.copy(serverLocations = emptyList()) }
        mutable.value.selectedDeviceId?.let { syncLocationPermissionState(it) }
        loadLocationsForSelectedDevice()
    }

    fun syncLocationPermission() = runRequest {
        mutable.value.selectedDeviceId?.let { syncLocationPermissionState(it) }
    }

    private suspend fun syncLocationPermissionState(deviceId: String) {
        val installationId = secure.deviceInstallationId(deviceId) ?: return
        val context = getApplication<Application>()
        val granted = ContextCompat.checkSelfPermission(context, Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED ||
            ContextCompat.checkSelfPermission(context, Manifest.permission.ACCESS_COARSE_LOCATION) == PackageManager.PERMISSION_GRANTED
        api.reportLocationPermission(installationId, granted)
        mutable.update { current ->
            if (current.selectedDeviceId == deviceId) current.copy(locationPermissionGranted = granted) else current
        }
    }

    private fun reconcileLocationAuthorizationDenied(deviceId: String, failure: ApiFailure): String? {
        val message = locationAuthorizationRecoveryMessage(failure.code) ?: return null
        val context = getApplication<Application>()
        val consentDenied = failure.code == "location_consent_required"
        if (mutable.value.selectedDeviceId == deviceId) locationAuthorizationGeneration++
        if (consentDenied) secure.setLocationConsent(deviceId, false)
        LocationSessionPreferences.setCloudReportingEnabled(context, false)
        app.eventQueue.purgeLocations()
        val cloudSession = LocationSessionState.state.value.mode == LocationSessionMode.CLOUD
        if (cloudSession) {
            LocationSessionState.authorizationRevoked(message)
            stopLocationSession()
        }
        mutable.update { current ->
            if (current.selectedDeviceId != deviceId) current
            else current.copy(
                locationConsent = if (consentDenied) false else current.locationConsent,
                locationPermissionGranted = if (failure.code == "location_permission_required") false else current.locationPermissionGranted,
                serverLocations = emptyList(),
                localLocation = null,
                location = null,
                automaticLocationUpdatesEnabled = automaticLocationUpdatesEnabled(
                    LocationAutoPreferences.isEnabled(context), false
                ),
                locationSessionError = if (cloudSession) message else current.locationSessionError
            )
        }
        refreshQueue()
        return message
    }

    private suspend fun loadLocationsForSelectedDevice() {
        val device = mutable.value.selectedDeviceId ?: run {
            mutable.update { it.copy(serverLocations = emptyList()) }
            return
        }
        val requested = mutable.value
        val requestGeneration = locationAuthorizationGeneration
        val response = try {
            api.locations(device)
        } catch (failure: ApiFailure) {
            if (requestGeneration != locationAuthorizationGeneration) return
            val message = reconcileLocationAuthorizationDenied(device, failure)
            if (message != null) throw ApiFailure(failure.status, message, failure.code)
            throw failure
        }
        val rows = response.optJSONArray("items")
        val locations = (0 until (rows?.length() ?: 0)).mapNotNull { index ->
            val row = rows?.optJSONObject(index) ?: return@mapNotNull null
            runCatching {
                LocationObservation(
                    row.getDouble("latitude"), row.getDouble("longitude"), row.optDouble("accuracy_m", 0.0),
                    row.getString("observed_at"), row.optString("received_at").takeIf(String::isNotBlank),
                    row.optBoolean("fresh", false), false
                )
            }.getOrNull()
        }
        val current = mutable.value
        if (requestGeneration != locationAuthorizationGeneration || !current.signedIn || current.userId != requested.userId ||
            current.selectedDeviceId != device || current.selectedOwnershipEpoch != requested.selectedOwnershipEpoch) return
        // This successful read is the server's consent decision; it only repairs the
        // on-device cache and never creates a consent or OS permission grant.
        secure.setLocationConsent(device, true)
        mutable.update { latest ->
            if (requestGeneration != locationAuthorizationGeneration || !latest.signedIn || latest.userId != requested.userId ||
                latest.selectedDeviceId != device || latest.selectedOwnershipEpoch != requested.selectedOwnershipEpoch) return@update latest
            val local = latest.localLocation?.takeUnless { pending -> locations.any { it.observedAt == pending.observedAt } }
            latest.copy(serverLocations = locations, localLocation = local, locationConsent = true)
        }
    }

    fun refreshQueue() {
        val counts = runCatching { app.eventQueue.counts() }.getOrDefault(emptyMap())
        mutable.update { it.copy(queuePending = counts["pending"] ?: 0, queueBlocked = (counts["authorization_required"] ?: 0) + (counts["rejected_server"] ?: 0)) }
    }
    fun refreshHardware() { mutable.update { it.copy(hardware = HardwareInfoCollector.collect(getApplication())) } }
    fun loadProtection() = runRequest {
        val accountSecurity = try { api.accountSecurityStatus() } catch (failure: ApiFailure) {
            if (failure.status == 404) null else throw failure
        }
        accountSecurity?.let { account ->
            mutable.update { old -> old.copy(accountSecurityStatusAvailable = true, protectionHealth = JSONObject(old.protectionHealth.toString()).apply {
                put("is_admin", account.optBoolean("is_admin"))
                put("mfa_enabled", account.optBoolean("mfa_enabled"))
                put("unused_recovery_codes", account.optInt("unused_recovery_codes"))
                put("backup_recovery_ready", account.optBoolean("backup_recovery_ready"))
            }) }
        }
        val contacts = api.trustedContacts()
        val invitations = api.contactInvitations()
        val device = mutable.value.selectedDeviceId
        val health = device?.let { api.protectionHealth(it) }
        val preferences = device?.let { api.protectionPreferences(it) }
        mutable.update { old ->
            val mergedHealth = health?.let { JSONObject(it.toString()) } ?: JSONObject(old.protectionHealth.toString())
            if (accountSecurity != null) {
                mergedHealth.put("is_admin", accountSecurity.optBoolean("is_admin"))
                mergedHealth.put("mfa_enabled", accountSecurity.optBoolean("mfa_enabled"))
                    .put("unused_recovery_codes", accountSecurity.optInt("unused_recovery_codes"))
                    .put("backup_recovery_ready", accountSecurity.optBoolean("backup_recovery_ready"))
            }
            old.copy(
                protectionHealth = mergedHealth,
                accountSecurityStatusAvailable = accountSecurity != null || health?.has("mfa_enabled") == true,
                trustedContactRows = (0 until contacts.length()).map { contacts.getJSONObject(it).let { row -> "${row.optString("contact_id")} · ${row.optString("status")} · expires ${row.optString("expires_at")}" } },
                pendingContactRows = (0 until invitations.length()).map { invitations.getJSONObject(it).let { row -> "${row.optString("contact_id")} · inviter ${row.optString("inviter_user_id")} · expires ${row.optString("expires_at")}" } },
                travelGuardEnabled = preferences?.optBoolean("travel_guard_enabled") ?: old.travelGuardEnabled,
                separationGuardEnabled = preferences?.optBoolean("separation_enabled") ?: old.separationGuardEnabled,
                batteryAlertThreshold = preferences?.optInt("battery_alert_threshold", 15) ?: old.batteryAlertThreshold
            )
        }
    }
    fun inviteTrustedContact() = runRequest {
        verifyMfaStepUpIfConfigured()
        val userId = mutable.value.contactUserIdInput.trim()
        require(userId.matches(Regex("^[0-9a-fA-F-]{36}$"))) { "Enter the trusted contact's TraceBack user UUID." }
        api.inviteContact(userId);mutable.update { it.copy(contactUserIdInput = "", result = "Invitation sent. The contact must sign in and accept it.") };loadProtection()
    }
    fun acceptTrustedContactInvitation() = runRequest {
        val id = mutable.value.contactInvitationIdInput.trim()
        require(id.matches(Regex("^[0-9a-fA-F-]{36}$"))) { "Enter a pending invitation ID." }
        api.acceptContact(id);mutable.update { it.copy(contactInvitationIdInput = "", result = "Rescue contact invitation accepted.") };loadProtection()
    }
    fun revokeTrustedContact(contactId: String) = runRequest {
        verifyMfaStepUpIfConfigured();api.revokeContact(contactId);mutable.update { it.copy(result = "Contact grant and related shares revoked.") };loadProtection()
    }
    fun createEmergencyRescue() = runRequest {
        verifyMfaStepUpIfConfigured()
        val device = mutable.value.selectedDeviceId ?: error("Select a device first.")
        val ids = mutable.value.rescueContactIdInput.split(",").map(String::trim).filter(String::isNotEmpty)
        require(ids.isNotEmpty() && ids.all { it.matches(Regex("^[0-9a-fA-F-]{36}$")) }) { "Enter one or more accepted contact grant IDs, separated by commas." }
        val result = api.createEmergencyRescue(device, JSONArray(ids), mutable.value.includeRescueLocation, mutable.value.activateRescueLostMode)
        val rescueIds=result.optJSONArray("rescue_ids")?.let { rows -> (0 until rows.length()).map(rows::getString) }.orEmpty()
        mutable.update { it.copy(lastRescueIds = rescueIds, result = "Rescue queued for ${rescueIds.size} contact(s). No dispatch service was contacted.") }
    }
    fun revokeEmergencyRescue(rescueId: String) = runRequest {
        api.revokeEmergencyRescue(rescueId);mutable.update { it.copy(lastRescueIds=it.lastRescueIds.filterNot { id -> id==rescueId },result="Rescue snapshot revoked.") }
    }
    fun requestLostMode() = runRequest {
        verifyMfaStepUpIfConfigured()
        val device=mutable.value.selectedDeviceId ?: error("Select an owned device first.")
        val result=api.setLostMode(device,true)
        val commandStatus=result.optString("status","pending")
        runCatching { syncCommandsForLocalInstallation(device) }
        mutable.update { it.copy(result = "Lost Mode command status: $commandStatus. A signed phone acknowledgement is required before it is shown as executed.") }
    }

    fun syncRemoteCommandsNow() = runRequest {
        val device=mutable.value.selectedDeviceId ?: error("Select a device first.")
        syncCommandsForLocalInstallation(device)
        mutable.update { it.copy(result = "Checked this enrolled phone for pending owner commands. Offline phones and OS-delayed work may remain pending until the app connects.") }
    }

    private suspend fun syncCommandsForLocalInstallation(deviceId: String) {
        val installation=secure.deviceInstallationId(deviceId) ?: return
        if (secure.activeDeviceId()!=deviceId || secure.activeInstallationId()!=installation) return
        val alias=secure.deviceKeyAlias(deviceId) ?: return
        val epoch=secure.deviceOwnershipEpoch(deviceId) ?: mutable.value.devices.firstOrNull { it.id==deviceId }?.epoch ?: return
        val proof=RemoteCommandProof.create(keys,alias,"commands-pull",installation,epoch)
        val commands=api.pullRemoteCommands(installation,proof)
        for (index in 0 until commands.length()) {
            val command=commands.optJSONObject(index) ?: continue
            val commandId=command.optString("command_id")
            if (!commandId.matches(Regex("^[0-9a-fA-F-]{36}$"))) continue
            val action=command.optString("action")
            val message=command.optString("message").takeUnless { it=="null" }
            val execution: Pair<String,String?>?=runCatching {
                when(action) {
                    "ring" -> if (RemoteCommandNotifications.ring(getApplication(),secure,deviceId,commandId)) "executed" to null else "failed" to "notifications_permission_denied"
                    "stop_ringing" -> if (RemoteCommandNotifications.stopRing(getApplication(),secure,deviceId)) "executed" to null else "failed" to "notifications_permission_denied"
                    "lost_mode_enable" -> { secure.setRemoteLostMode(deviceId,true); "executed" to null }
                    "lost_mode_disable" -> { secure.setRemoteLostMode(deviceId,false); "executed" to null }
                    "lost_contact_message" -> if (!message.isNullOrBlank() && RemoteCommandNotifications.showContactMessage(getApplication(),commandId,message)) "executed" to null else "failed" to "notifications_permission_denied"
                    "complete_recovery" -> { secure.setRemoteLostMode(deviceId,false); "executed" to null }
                    "request_location" -> if (LocationSessionState.state.value.running && LocationSessionState.state.value.mode==LocationSessionMode.CLOUD && secure.hasLocationConsent(deviceId)) null else "failed" to "location_session_not_active"
                    else -> "failed" to "unsupported_action"
                }
            }.getOrElse { "failed" to "execution_failed" }
            // For a location request, the next real signed report from this
            // consented cloud session is the acknowledgement; do not claim
            // execution merely because the app received the command.
            if (execution==null) continue
            val (status,failure)=execution
            val ack=RemoteCommandProof.create(keys,alias,"command-ack",installation,epoch,commandId,status,failure.orEmpty())
            api.acknowledgeRemoteCommand(commandId,installation,ack,status,failure)
        }
    }
    fun saveProtectionPreferences() = runRequest {
        val device = mutable.value.selectedDeviceId ?: error("Select a device first.")
        val old = mutable.value
        api.setProtectionPreferences(device, old.travelGuardEnabled, old.separationGuardEnabled, old.batteryAlertThreshold)
        mutable.update { it.copy(result = "Protection preferences saved. BLE discovery remains disabled until platform safety validation.") }
    }
    fun signOut() {
        LocationSessionPreferences.setCloudReportingEnabled(getApplication(), false)
        LocationAutoPreferences.setEnabled(getApplication(), false)
        if (LocationSessionState.state.value.running || LocationSessionState.state.value.starting) stopLocationSession()
        app.eventQueue.purgeLocations()
        viewModelScope.launch {
            val serverRevoked = if (secure.accessToken() != null) runCatching { api.logout(); true }.getOrDefault(false) else true
            val old = mutable.value
            secure.clearSession()
            mutable.value = AppUiState(
                // Phone numbers are account identifiers. Do not carry one across sign-out.
                phone = "",
                hardware = old.hardware,
                appPinConfigured = secure.appPinConfigured(),
                phoneVerified = null,
                automaticLocationUpdatesEnabled = false,
                result = if (serverRevoked) "Signed out on this phone and the server session was revoked." else "Signed out on this phone. The server could not confirm session revocation; the old session expires according to its policy."
            )
        }
    }

    private fun runRequest(block: suspend () -> Unit) {
        viewModelScope.launch {
            mutable.update { it.copy(busy = true, error = null) }
            try { block() }
            catch (failure: Throwable) {
                val message = when {
                    failure is ApiFailure -> failure.message
                    generateSequence(failure as Throwable?) { it.cause }.any { it is java.io.IOException } && ai.traceback.android.BuildConfig.APP_ENVIRONMENT == "development" ->
                        "Can't connect to the local API. Check that it is running, then reconnect USB debugging and try again."
                    generateSequence(failure as Throwable?) { it.cause }.any { it is java.io.IOException } ->
                        "Can't reach TraceBack. Check this phone's Wi-Fi or mobile data, then try again."
                    else -> failure.message ?: "Request failed. Check your connection and try again."
                }
                if (requiresSignInAfterFailure(failure)) expireLocalSession(message)
                else mutable.update { it.copy(error = message) }
            } finally { mutable.update { it.copy(busy = false) } }
        }
    }

    private fun expireLocalSession(message: String) {
        val context = getApplication<Application>()
        LocationSessionPreferences.setCloudReportingEnabled(context, false)
        LocationAutoPreferences.setEnabled(context, false)
        if (LocationSessionState.state.value.running || LocationSessionState.state.value.starting) {
            runCatching { stopLocationSession() }
        }
        app.eventQueue.purgeLocations()
        val old = mutable.value
        secure.clearSession()
        mutable.value = AppUiState(
            phone = "",
            hardware = old.hardware,
            appPinConfigured = secure.appPinConfigured(),
            batteryGuardianEnabled = old.batteryGuardianEnabled,
            batteryGuardianThreshold = old.batteryGuardianThreshold,
            error = message
        )
    }
    private suspend fun verifyMfaStepUpIfConfigured() {
        if (mutable.value.protectionHealth.optBoolean("mfa_enabled", false)) {
            val code=mutable.value.mfaCode
            require(code.matches(Regex("^\\d{6}$"))) { "Enter the current six-digit authenticator code." }
            try { api.verifyMfa(code) } finally { mutable.update { it.copy(mfaCode = "") } }
        }
    }

    private suspend fun verifyFreshMfaForTransfer() {
        require(mutable.value.protectionHealth.optBoolean("mfa_enabled", false)) { "Authenticator MFA must be enabled before this ownership operation." }
        val code = mutable.value.mfaCode
        require(code.matches(Regex("^\\d{6}$"))) { "Enter the current six-digit authenticator code." }
        try { api.verifyMfa(code) } finally { mutable.update { it.copy(mfaCode = "") } }
    }
}

internal fun requiresSignInAfterFailure(failure: Throwable): Boolean =
    failure is ApiFailure && failure.code == "session_expired"
