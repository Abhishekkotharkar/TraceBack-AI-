package ai.traceback.android

import android.os.Bundle
import android.os.Build
import android.os.PowerManager
import android.location.LocationManager
import androidx.activity.ComponentActivity
import androidx.fragment.app.FragmentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyListState
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.AccountCircle
import androidx.compose.material.icons.filled.Devices
import androidx.compose.material.icons.filled.Home
import androidx.compose.material.icons.filled.Shield
import androidx.compose.material.icons.filled.Search
import androidx.compose.material.icons.filled.MyLocation
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.CheckCircle
import androidx.compose.material.icons.filled.PhoneAndroid
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material.icons.automirrored.filled.KeyboardArrowRight
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.ui.unit.dp
import androidx.core.content.ContextCompat
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewmodel.compose.viewModel
import androidx.navigation.NavHostController
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.currentBackStackEntryAsState
import androidx.navigation.compose.rememberNavController
import android.content.Intent
import android.Manifest
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.compose.LocalActivity
import androidx.activity.result.contract.ActivityResultContracts
import ai.traceback.android.core.location.LocationCaptureService
import ai.traceback.android.domain.ImeiValidator
import ai.traceback.android.features.AppScreen
import ai.traceback.android.features.AppScreens
import ai.traceback.android.features.MainViewModel
import ai.traceback.android.features.SettingsDestinationCatalog
import ai.traceback.android.features.locationSettingsStatus
import androidx.core.app.NotificationManagerCompat
import androidx.core.net.toUri
import ai.traceback.android.ui.TraceBackTheme
import ai.traceback.android.ui.LocationMap
import ai.traceback.android.ui.FinderHome
import ai.traceback.android.ui.SettingsLink
import androidx.compose.material.icons.filled.Settings
import ai.traceback.android.core.security.confirmWithDeviceAuthentication
import kotlinx.coroutines.delay

class MainActivity : FragmentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent { TraceBackTheme { TraceBackApp() } }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun TraceBackApp(vm: MainViewModel = viewModel()) {
    val nav = rememberNavController()
    val state by vm.state.collectAsStateWithLifecycle()
    val backEntry by nav.currentBackStackEntryAsState()
    val route = backEntry?.destination?.route ?: "splash"
    val screen = AppScreens.byRoute(route)
    val topRoutes = setOf("home", "devices", "protect", "recover", "settings")
    val publicRoutes = setOf("splash", "onboarding", "login", "otp", "phone_verification", "registration", "google", "offline_recovery")
    LaunchedEffect(state.signedIn, route) {
        if (!state.signedIn && route !in publicRoutes) {
            nav.navigate("login") { popUpTo(0) }
        }
    }
    Scaffold(
        topBar = {
            if (route !in setOf("splash", "onboarding", "home")) {
                TopAppBar(
                    title = { Text(stringResource(screen.titleRes), fontWeight = FontWeight.SemiBold) },
                    navigationIcon = { if (route !in topRoutes) IconButton(onClick = { nav.popBackStack() }) { Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "Back") } },
                    colors = TopAppBarDefaults.topAppBarColors(containerColor = MaterialTheme.colorScheme.surface)
                )
            }
        },
        bottomBar = {
            if (state.signedIn && route in topRoutes) {
                NavigationBar {
                    val items = listOf(Triple("home", R.string.nav_home, Icons.Default.Home), Triple("devices", R.string.nav_devices, Icons.Default.Devices), Triple("protect", R.string.screen_protect, Icons.Default.Shield), Triple("recover", R.string.nav_recovery, Icons.Default.Search), Triple("settings", R.string.nav_account, Icons.Default.Settings))
                    items.forEach { (target, label, icon) ->
                        NavigationBarItem(selected = route == target, onClick = { nav.navigate(target) { launchSingleTop = true } }, icon = { Icon(icon, contentDescription = null) }, label = { Text(stringResource(label)) })
                    }
                }
            }
        }
    ) { padding ->
        NavHost(navController = nav, startDestination = if (state.signedIn) "home" else "splash", modifier = Modifier.padding(padding)) {
            AppScreens.all.forEach { item -> composable(item.route) {
                ScreenBody(item, vm, nav)
            } }
        }
    }
}

@Composable
private fun ScreenBody(screen: AppScreen, vm: MainViewModel, nav: NavHostController) {
    val state by vm.state.collectAsStateWithLifecycle()
    val context = LocalContext.current
    val hostActivity = LocalActivity.current as? FragmentActivity
    fun confirmSensitiveAction(title: String, callback: (Boolean, String?) -> Unit) {
        val activity = hostActivity
        if (activity == null) {
            vm.showSecurityError("Device authentication is unavailable in this screen. Reopen TraceBack and try again.")
            return
        }
        confirmWithDeviceAuthentication(activity, title, callback)
    }
    val locationPermission = rememberLauncherForActivityResult(ActivityResultContracts.RequestMultiplePermissions()) { grants ->
        if (grants.values.any { it }) vm.clearMessage()
    }
    val notificationPermission = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { }
    val goto: (String) -> Unit = { target -> nav.navigate(target) }
    LaunchedEffect(screen.route, state.selectedDeviceId, state.selectedOwnershipEpoch) {
        if (screen.route != "security") vm.lockSecuritySettings()
        if (screen.route == "settings") vm.refreshAutomaticLocationUpdatesPreference()
        if (state.signedIn && screen.route == "passport" && state.selectedDeviceId != null) vm.loadDevicePassport()
        if (state.signedIn && screen.route in setOf("security", "emergency_rescue", "trusted_contacts", "separation_guard", "battery_guardian", "travel_guard", "ownership_transfer")) vm.loadProtection()
        if (state.signedIn && screen.route in setOf("home", "live_location", "location_history")) { vm.refreshQueue(); vm.loadLocations() }
    }
    LaunchedEffect(screen.route, state.signedIn) {
        if (state.signedIn && screen.route == "devices") vm.loadDevices()
    }

    when (screen.route) {
        "splash" -> {
            LaunchedEffect(Unit) { delay(550); nav.navigate("onboarding") { popUpTo("splash") { inclusive = true } } }
            Column(Modifier.fillMaxSize().padding(32.dp), horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.Center) {
                Text("TraceBack AI", style = MaterialTheme.typography.headlineLarge, fontWeight = FontWeight.Bold, color = MaterialTheme.colorScheme.primary)
                Spacer(Modifier.height(12.dp)); Text("Phone recovery and ownership protection", style = MaterialTheme.typography.bodyLarge)
            }
        }
        "onboarding" -> FeatureLayout(screen) {
            Text("Set up recovery for devices you own. Location reports need permission and may be delayed or unavailable when Android restricts background work.")
            PrimaryAction("Continue", "continue_onboarding") { goto("login") }
            SecondaryAction("Explore recovery limits") { goto("offline_recovery") }
        }
        "login" -> FeatureLayout(screen) {
            Text("Sign in with the email and password for your TraceBack account.")
            OutlinedTextField(state.registrationEmail, vm::updateRegistrationEmail, Modifier.fillMaxWidth(), label = { Text("Email address") }, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Email), singleLine = true)
            OutlinedTextField(state.registrationPassword, vm::updateRegistrationPassword, Modifier.fillMaxWidth(), label = { Text("Password") }, visualTransformation = PasswordVisualTransformation(), keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password), singleLine = true)
            state.error?.let { StatusCard("Login failed", it) }
            PrimaryAction(if (state.busy) "Logging in..." else "Log in", enabled = !state.busy) { vm.passwordLogin { goto("home") } }
            SecondaryAction("Create a new account") { vm.clearMessage(); goto("registration") }
        }
        "otp" -> FeatureLayout(screen) {
            Text("Enter the one-time code for ${state.phone.ifBlank { "your verified number" }}. Delivery depends on the configured authentication provider.")
            state.devOtp?.let { StatusCard("Development OTP: $it", "This code is provided by the development API only.") }
            OutlinedTextField(state.otp, vm::updateOtp, Modifier.fillMaxWidth().testTag("otp_input"), label = { Text("Six-digit code") }, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.NumberPassword), singleLine = true)
            PrimaryAction("Verify and continue", "verify_otp") {
                vm.verifyOtp {
                    val current = vm.state.value
                    goto(if (!current.profileComplete) "registration" else if (current.registrationName.isNotBlank()) "permissions" else "home")
                }
            }
            state.error?.let { StatusCard("Code verification failed", it) }
            SecondaryAction("Resend code") { vm.sendOtp { } }
        }
        "phone_verification" -> FeatureLayout(screen) {
            Text("Email and password registration stays OTP-free. Verify this phone separately before registering a recovery device. Phone verification codes are available only from a configured provider; development test codes are shown only by a private development API.", color = MaterialTheme.colorScheme.onSurfaceVariant)
            if (state.phoneVerified == true) StatusCard("Phone ownership verified", "This phone is linked to your signed-in account.") else {
                OutlinedTextField(state.phone, vm::updatePhone, Modifier.fillMaxWidth().testTag("phone_link_number"), label = { Text("Phone number") }, placeholder = { Text("+91 98765 43210") }, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Phone), singleLine = true)
                state.phoneLinkDevCode?.let { StatusCard("Development test code", "$it · shown only by the development API") }
                PrimaryAction(if (state.busy) "Requesting code…" else "Request verification code", enabled = !state.busy) { vm.requestPhoneLinkCode() }
                if (state.phoneLinkChallengeId != null) {
                    OutlinedTextField(state.phoneLinkCode, vm::updatePhoneLinkCode, Modifier.fillMaxWidth().testTag("phone_link_code"), label = { Text("Six-digit verification code") }, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.NumberPassword), singleLine = true)
                    PrimaryAction(if (state.busy) "Verifying…" else "Verify phone", enabled = !state.busy) { vm.verifyPhoneLink { goto("add_device") } }
                }
            }
            state.error?.let { StatusCard("Phone verification unavailable", it) }
            state.result?.let { StatusCard("Verification status", it) }
        }
        "registration" -> FeatureLayout(screen) {
            Text("Create an email and password account. The phone number is stored as unverified contact information; device enrollment may require separate phone verification.")
            OutlinedTextField(state.registrationName, vm::updateRegistrationName, Modifier.fillMaxWidth().testTag("registration_name"), label = { Text("Full name") }, singleLine = true, enabled = !state.profileComplete)
            OutlinedTextField(state.phone, vm::updatePhone, Modifier.fillMaxWidth().testTag("registration_phone"), label = { Text("Mobile number") }, placeholder = { Text("+91 98765 43210") }, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Phone), singleLine = true, enabled = !state.signedIn)
            OutlinedTextField(state.registrationEmail, vm::updateRegistrationEmail, Modifier.fillMaxWidth().testTag("registration_email"), label = { Text("Email address") }, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Email), singleLine = true, enabled = !state.profileComplete)
            OutlinedTextField(state.registrationPassword, vm::updateRegistrationPassword, Modifier.fillMaxWidth().testTag("registration_password"), label = { Text("Password (12 characters minimum)") }, visualTransformation = PasswordVisualTransformation(), keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password), singleLine = true, enabled = !state.profileComplete)
            OutlinedTextField(state.confirmRegistrationPassword, vm::updateConfirmRegistrationPassword, Modifier.fillMaxWidth().testTag("registration_confirm_password"), label = { Text("Confirm password") }, visualTransformation = PasswordVisualTransformation(), keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password), singleLine = true, enabled = !state.profileComplete)
            state.error?.let { StatusCard("Registration could not continue", it) }
            PrimaryAction(if (state.busy) "Creating account..." else "Register", enabled = !state.busy) { vm.registerAccount { goto("home") } }
            SecondaryAction("Already have an account? Sign in") { vm.clearMessage(); goto("login") }
        }

        "google" -> FeatureLayout(screen) {
            StatusCard("Google sign-in unavailable", "OIDC linking is not configured in this build. Phone OTP works only when an SMS provider or explicit development test provider is configured.")
            SecondaryAction("Back to phone sign-in") { goto("login") }
        }
        "permissions" -> PermissionScreen(screen, locationPermission, notificationPermission) { goto("hardware") }
        "hardware", "add_device" -> HardwareScreen(screen, state, vm, goto)
        "home" -> HomeScreen(screen, state, vm, goto)
        "protect" -> FeatureLayout(screen) {
            Text("Protection health is based on checks reported by this phone and your account. Unknown means no current evidence.", color = MaterialTheme.colorScheme.onSurfaceVariant)
            SettingsLink("Protection health") { goto("security") }
            SettingsLink("Location permissions") { goto("permissions") }
            SettingsLink("Battery Guardian") { goto("battery_guardian") }
            SettingsLink("Separation Guard") { goto("separation_guard") }
            SettingsLink("Travel Guard") { goto("travel_guard") }
            SettingsLink("App lock and account security") { goto("security") }
        }
        "recover" -> FeatureLayout(screen) {
            Text("Choose an owner-authorized recovery action. Device location and remote commands depend on enrollment, consent, connectivity and platform support.", color = MaterialTheme.colorScheme.onSurfaceVariant)
            SettingsLink("Locate a device") { goto("live_location") }
            SettingsLink("Location history") { goto("location_history") }
            SettingsLink("Lost Mode") { goto("lost_mode") }
            SettingsLink("Offline recovery") { goto("offline_recovery") }
            SettingsLink("Emergency Rescue") { goto("emergency_rescue") }
        }
        "settings" -> SettingsScreen(screen, state, vm, goto)
        "devices" -> FeatureLayout(screen, showTitle = false) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) {
                    Text("Your devices", style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.SemiBold)
                    Text("Devices registered to your account", style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
                }
                IconButton(onClick = { vm.clearMessage(); vm.loadDevices() }, enabled = !state.busy, modifier = Modifier.semantics { contentDescription = "Refresh devices" }) {
                    if (state.busy) CircularProgressIndicator(Modifier.size(20.dp), strokeWidth = 2.dp)
                    else Icon(Icons.Default.Refresh, contentDescription = null)
                }
            }
            state.error?.let { error ->
                StatusCard("Couldn't load devices", error)
                SecondaryAction("Try again") { vm.clearMessage(); vm.loadDevices() }
            }
            if (state.devices.isEmpty() && state.error == null) {
                ElevatedCard(shape = RoundedCornerShape(22.dp), colors = CardDefaults.elevatedCardColors(containerColor = MaterialTheme.colorScheme.surfaceContainerLow), modifier = Modifier.fillMaxWidth()) {
                    Column(Modifier.fillMaxWidth().padding(24.dp), horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.spacedBy(12.dp)) {
                        Icon(Icons.Default.Devices, contentDescription = null, tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(44.dp))
                        Text(if (state.busy) "Loading your devices…" else "No devices registered", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.SemiBold)
                        Text("Register this phone or add another device you own to manage its device passport and recovery setup.", style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
                        if (state.busy) CircularProgressIndicator(Modifier.size(24.dp), strokeWidth = 2.dp)
                        else Button(onClick = { goto("add_device") }, shape = RoundedCornerShape(14.dp)) {
                            Icon(Icons.Default.Add, contentDescription = null); Spacer(Modifier.width(8.dp)); Text("Register this phone")
                        }
                    }
                }
            } else if (state.devices.isNotEmpty()) {
                Surface(color = MaterialTheme.colorScheme.primaryContainer, shape = RoundedCornerShape(16.dp)) {
                    Row(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 14.dp), verticalAlignment = Alignment.CenterVertically) {
                        Icon(Icons.Default.CheckCircle, contentDescription = null, tint = MaterialTheme.colorScheme.onPrimaryContainer, modifier = Modifier.size(22.dp))
                        Spacer(Modifier.width(12.dp))
                        Text("${state.devices.size} ${if (state.devices.size == 1) "device" else "devices"} registered", style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.SemiBold, color = MaterialTheme.colorScheme.onPrimaryContainer)
                    }
                }
                state.devices.forEach { device ->
                    DeviceRow(device, selected = device.id == state.selectedDeviceId, onClick = { vm.selectDevice(device.id); goto("device_details") })
                }
                if (state.error != null) Text("Showing the device list loaded earlier.", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                OutlinedButton(onClick = { goto("add_device") }, modifier = Modifier.fillMaxWidth(), shape = RoundedCornerShape(14.dp), contentPadding = PaddingValues(vertical = 14.dp)) {
                    Icon(Icons.Default.Add, contentDescription = null); Spacer(Modifier.width(8.dp)); Text("Register a phone")
                }
                Text("This action registers the phone currently running the app. To enroll another phone, install TraceBack on that phone and sign in to this account.", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
        }
        "passport" -> PassportScreen(screen, state, vm)
        "device_details" -> FeatureLayout(screen) {
            val d = state.devices.firstOrNull { it.id == state.selectedDeviceId }
            if (d == null) EmptyState("Select a device", "Refresh your device list to continue.") else {
                DeviceRow(d, selected = true) {}
                StatusCard("Device registry", "This device is listed in your account. This does not indicate whether it is online or currently reporting location.")
                PrimaryAction("View Device Passport") { goto("passport") }
                if (state.selectedInstallationId == null) {
                    StatusCard("This phone is not enrolled for this device", "If you are the verified current owner, enroll this phone to create a fresh installation key. The app does not identify hardware automatically across reinstall or reset.")
                    PrimaryAction("Enroll this phone for the selected device", enabled = state.phoneVerified == true && !state.busy) {
                        if (state.appPinConfigured) {
                            if (vm.verifyAppPin()) confirmSensitiveAction("Enroll this phone for the selected device") { ok, reason ->
                                if (ok) vm.restoreDevice(d.id) { goto("passport") } else vm.showSecurityError(reason ?: "Device authentication was cancelled.")
                            }
                        } else vm.restoreDevice(d.id) { goto("passport") }
                    }
                }
                StatusCard("Device management", "Renaming and removing devices are not available in this Android build.")
            }
        }
        "live_location" -> LocationScreen(screen, state, vm, goto)
        "location_history" -> FeatureLayout(screen) {
            Text("Owner-authorized location reports saved for the selected device. A local Home position is not automatically uploaded.", color = MaterialTheme.colorScheme.onSurfaceVariant)
            state.error?.let { StatusCard("Location history unavailable", it) }
            if (state.serverLocations.isEmpty()) {
                EmptyState("No saved location reports", "Request an authorized location report from the Recovery screen. Local-only Home updates are not included here.")
            } else {
                LocationMap(state.serverLocations, height = 320.dp)
                state.serverLocations.forEach { point ->
                    StatusCard(
                        if (point.fresh) "Recent server report" else "Last-known report",
                        "Observed ${point.observedAt} · accuracy ±${point.accuracyM.toInt()} m" + (point.receivedAt?.let { " · received $it" } ?: "")
                    )
                }
            }
            StatusCard("Offline queue", "${state.queuePending} waiting to sync; ${state.queueBlocked} blocked by authorization or server validation.")
            PrimaryAction("Refresh saved locations", enabled = !state.busy) { vm.clearMessage(); vm.refreshQueue(); vm.loadLocations() }
            SecondaryAction("Open recovery map") { goto("live_location") }
        }
        "imei" -> FeatureLayout(screen) {
            Text("Enter the IMEI from the device label or purchase record. TraceBack AI checks its format and checksum; this does not establish ownership.")
            OutlinedTextField(state.imei, vm::updateImei, Modifier.fillMaxWidth(), label = { Text("15-digit IMEI") }, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.NumberPassword), singleLine = true)
            StatusCard("Validation", if (state.imei.isEmpty()) "Manual entry only. Camera scanning is not included in this build." else if (ImeiValidator.isValid(state.imei)) "Checksum valid. Ownership is not verified." else "The IMEI format or check digit is invalid.")
            PrimaryAction("Submit encrypted and masked value", enabled = ImeiValidator.isValid(state.imei)) { vm.registerImei() }
        }
        "privacy" -> FeatureLayout(screen) {
            Text("Product consent and Android permission are separate. Revoking location permission stops new collection; withdrawing server consent also clears queued location events.")
            PrimaryAction("Withdraw location consent", "withdraw_location") { vm.setConsent("location", false) }
            SecondaryAction("Request location permission") { locationPermission.launch(arrayOf(Manifest.permission.ACCESS_COARSE_LOCATION, Manifest.permission.ACCESS_FINE_LOCATION)) }
            SecondaryAction("Open Android permission settings") {
                context.startActivity(Intent(android.provider.Settings.ACTION_APPLICATION_DETAILS_SETTINGS, "package:${context.packageName}".toUri()))
            }
        }
        "security" -> FeatureLayout(screen) {
            if (state.appPinConfigured && !state.securitySettingsUnlocked) {
                StatusCard("Protected settings", "Unlock with your local app PIN and Android device authentication.")
                OutlinedTextField(state.appPinInput, vm::updateAppPin, Modifier.fillMaxWidth(), label = { Text("App PIN") }, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.NumberPassword), singleLine = true)
                PrimaryAction("Unlock with PIN and device authentication", enabled = state.appPinInput.length >= 6) {
                    if (vm.verifyAppPin()) confirmSensitiveAction("Unlock TraceBack security settings") { ok, reason -> if (ok) vm.unlockSecuritySettings() else vm.showSecurityError(reason ?: "Device authentication was cancelled.") }
                }
            } else {
            StatusCard("Secure storage", "Session tokens and queued location payloads are encrypted with an Android Keystore AES-GCM key. Installation signing keys use P-256 in Android Keystore.")
            state.selectedDeviceId?.let { StatusCard("Selected device", it) }
            if (!state.appPinConfigured) {
                OutlinedTextField(state.appPinInput, vm::updateAppPin, Modifier.fillMaxWidth(), label = { Text("6 to 12 digit app PIN") }, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.NumberPassword), singleLine = true)
                PrimaryAction("Set app PIN", enabled = state.appPinInput.length >= 6) { vm.configureAppPin() }
            } else StatusCard("App PIN", "Configured. It is required before sensitive recovery actions.")
            StatusCard("Biometric confirmation", "Sensitive actions ask Android for device biometric or screen-lock confirmation. This protects the app flow only; it does not lock Android or prevent shutdown/reset.")
            if (state.accountSecurityStatusAvailable != true) {
                StatusCard("Account security status unavailable", "TraceBack could not confirm authenticator or recovery-code status from the backend. Sensitive account-security setup is disabled until that status endpoint is available.")
            } else {
                StatusCard("Recovery readiness", "Backup recovery codes unused: ${state.protectionHealth.optInt("unused_recovery_codes", 0)}. MFA enabled: ${state.protectionHealth.optBoolean("mfa_enabled", false)}.")
                if (!state.protectionHealth.optBoolean("mfa_enabled", false)) {
                    StatusCard("Authenticator MFA", "Not enabled. The server requires a recently authenticated account to begin setup. An enrolled authenticator is required for ownership transfer.")
                    val secret = state.mfaEnrollmentSecret
                    if (secret == null) {
                        PrimaryAction("Set up authenticator MFA", enabled = state.appPinConfigured && !state.busy) {
                            if (vm.verifyAppPin()) confirmSensitiveAction("Set up authenticator MFA") { ok, reason -> if (ok) vm.beginMfaEnrollment() else vm.showSecurityError(reason ?: "Device authentication was cancelled.") }
                        }
                        if (!state.appPinConfigured) Text("Set an app PIN above before setting up MFA.", color = MaterialTheme.colorScheme.onSurfaceVariant)
                    } else {
                        StatusCard("Authenticator secret (shown once)", "$secret\nAdd this time-based secret to your authenticator app. Do not share it. The secret is cleared when you leave Security.")
                        OutlinedTextField(state.mfaCode, vm::updateMfaCode, Modifier.fillMaxWidth(), label = { Text("Current six-digit authenticator code") }, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.NumberPassword), singleLine = true)
                        PrimaryAction("Confirm authenticator setup", enabled = state.mfaCode.length == 6 && !state.busy) {
                            if (vm.verifyAppPin()) confirmSensitiveAction("Enable authenticator MFA") { ok, reason -> if (ok) vm.confirmMfaEnrollment() else vm.showSecurityError(reason ?: "Device authentication was cancelled.") }
                        }
                        Text("Setup expires after five minutes. If your authenticator cannot produce a valid code, leave Security and restart setup.", color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                } else StatusCard("Authenticator MFA", "Enabled. Use a fresh six-digit code when a sensitive operation asks for it.")
                if (state.protectionHealth.optBoolean("mfa_enabled", false)) {
                    OutlinedTextField(state.mfaCode, vm::updateMfaCode, Modifier.fillMaxWidth(), label = { Text("Current six-digit MFA code (when requested)") }, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.NumberPassword), singleLine = true)
                }
            }
            state.recoveryCodeOnce?.let { code ->
                StatusCard("Single-use recovery code (shown once)", "$code\nStore it somewhere private now. It is cleared when you leave Security and cannot be displayed again.")
            }
            state.error?.let { StatusCard("Security action unavailable", it) }
            PrimaryAction("Generate a single-use recovery code", enabled = state.appPinConfigured && state.accountSecurityStatusAvailable == true && !state.busy) {
                if (vm.verifyAppPin()) confirmSensitiveAction("Generate recovery code") { ok, reason -> if (ok) vm.issueRecoveryCode() else vm.showSecurityError(reason ?: "Device authentication was cancelled.") }
            }
            val preciseLocation = ContextCompat.checkSelfPermission(context, Manifest.permission.ACCESS_FINE_LOCATION) == android.content.pm.PackageManager.PERMISSION_GRANTED
            val approximateLocation = ContextCompat.checkSelfPermission(context, Manifest.permission.ACCESS_COARSE_LOCATION) == android.content.pm.PackageManager.PERMISSION_GRANTED
            val locationEnabled = runCatching { androidx.core.location.LocationManagerCompat.isLocationEnabled(context.getSystemService(LocationManager::class.java)) }.getOrDefault(false)
            val backgroundLocation = Build.VERSION.SDK_INT < 29 || ContextCompat.checkSelfPermission(context, Manifest.permission.ACCESS_BACKGROUND_LOCATION) == android.content.pm.PackageManager.PERMISSION_GRANTED
            val notificationsEnabled = NotificationManagerCompat.from(context).areNotificationsEnabled()
            val powerManager = context.getSystemService(PowerManager::class.java)
            val batteryExempt = powerManager.isIgnoringBatteryOptimizations(context.packageName)
            StatusCard("Location permission", when { preciseLocation -> "Precise location allowed"; approximateLocation -> "Approximate location allowed"; else -> "Not allowed" })
            StatusCard("Android Location switch", if (locationEnabled) "On" else "Off")
            StatusCard("Background location", if (Build.VERSION.SDK_INT < 29) "Not required by this Android version for the supported foreground session" else if (backgroundLocation) "Allow all the time granted" else "Not granted; local foreground updates may still work")
            StatusCard("Notifications", if (notificationsEnabled) "Allowed" else "Blocked; foreground-service and battery alerts may be hidden")
            StatusCard("Battery optimization", if (batteryExempt) "App exempt from Android optimization" else "Optimization active; Android may delay background work")
            StatusCard("Location service", locationSettingsStatus(state.automaticLocationUpdatesEnabled, state.locationSessionStarting, state.locationSessionRunning, state.locationSessionMode, state.locationSessionError))
            if (state.accountSecurityStatusAvailable == true && state.protectionHealth.optBoolean("is_admin")) {
                val portal = BuildConfig.API_BASE_URL.toUri()
                if (portal.scheme == "https") {
                    SecondaryAction("Open administrator portal") {
                        val address = portal.buildUpon().path("/admin").clearQuery().fragment(null).build()
                        runCatching { context.startActivity(Intent(Intent.ACTION_VIEW, address)) }
                            .onFailure { vm.showSecurityError("Open the TraceBack website in a browser to manage the service.") }
                    }
                }
            }
            PrimaryAction("Sign out on this device") { vm.signOut(); nav.navigate("login") { popUpTo(0) } }
            }
        }
        "profile" -> FeatureLayout(screen) {
            StatusCard("TraceBack account", state.userId ?: "Sign in to view your account.")
            StatusCard("Phone verification", when {
                !state.signedIn -> "Not signed in"
                state.phoneVerified == true -> "Verified"
                state.phoneVerified == false -> "Not verified. Device enrollment is blocked until phone ownership is verified."
                else -> "Unknown. The current session does not include phone verification status."
            })
            SecondaryAction("Security settings") { goto("security") }
            SecondaryAction("Privacy settings") { goto("privacy") }
            SecondaryAction("Help and support") { goto("help") }
        }
        else -> CapabilityScreen(screen, state, goto, vm)
    }
}

@Composable
private fun FeatureLayout(screen: AppScreen, showTitle: Boolean = true, content: @Composable ColumnScope.() -> Unit) {
    val listState = remember(screen.route) { LazyListState() }
    LazyColumn(state = listState, modifier = Modifier.fillMaxSize().padding(horizontal = 20.dp), contentPadding = PaddingValues(top = 16.dp, bottom = 28.dp), verticalArrangement = Arrangement.spacedBy(14.dp)) {
        if (showTitle) item { Text(stringResource(screen.titleRes), style = MaterialTheme.typography.headlineMedium, fontWeight = FontWeight.Bold, color = MaterialTheme.colorScheme.onSurface) }
        item { Column(verticalArrangement = Arrangement.spacedBy(14.dp), content = content) }
    }
}

@Composable
private fun HomeScreen(screen: AppScreen, state: ai.traceback.android.features.AppUiState, vm: MainViewModel, goto: (String) -> Unit) {
    FinderHome(state, vm, onDevices = { goto("devices") }, onSettings = { goto("settings") })
}

@Composable
private fun CurrentPhoneLocationPanel(state: ai.traceback.android.features.AppUiState, vm: MainViewModel) {
    val context = LocalContext.current
    val permission = rememberLauncherForActivityResult(ActivityResultContracts.RequestMultiplePermissions()) { grants ->
        if (grants.values.any { it }) vm.showMyLocation() else vm.previewPermissionDenied()
    }
    Text("This phone", style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.SemiBold)
    Text("Show your current position on this screen. This action does not upload or save your location and does not need phone verification.")
    PrimaryAction(if (state.previewBusy) "Finding your location..." else "Show my location", "show_my_location", enabled = !state.previewBusy) {
        permission.launch(arrayOf(Manifest.permission.ACCESS_COARSE_LOCATION, Manifest.permission.ACCESS_FINE_LOCATION))
    }
    state.previewError?.let {
        StatusCard("Location unavailable", it)
        SecondaryAction("Open Location settings") { context.startActivity(Intent(android.provider.Settings.ACTION_LOCATION_SOURCE_SETTINGS)) }
        SecondaryAction("Open app permission settings") { context.startActivity(Intent(android.provider.Settings.ACTION_APPLICATION_DETAILS_SETTINGS, "package:${context.packageName}".toUri())) }
    }
    // The Home auto-update session is on-device only, but its latest real fix
    // should still be visible on this map instead of leaving the world map centered.
    val sessionPosition = state.sessionLocation?.takeIf {
        state.locationSessionRunning && state.locationSessionMode == ai.traceback.android.core.location.LocationSessionMode.LOCAL
    }
    val preview = sessionPosition ?: state.phonePreview
    if (preview != null) {
        StatusCard(
            if (sessionPosition != null) "Latest on-device position" else "This phone's position",
            "Observed ${preview.observedAt}. Accuracy +/-${preview.accuracyM.toInt()} m." +
                if (sessionPosition != null) " Automatic updates are on this phone only; they are not uploaded." else " Refresh with Show my location; this is a one-time observation."
        )
    } else if (!state.previewBusy) {
        Text("Tap Show my location and allow location access. The map will center on this phone once a position is available.")
    }
    LocationMap(listOfNotNull(preview), height = 300.dp)
    Text("Basemap tiles require internet and reveal the viewed map area to the tile provider. Your TraceBack account details are not sent with tiles.", style = MaterialTheme.typography.bodySmall)
}

@Composable
private fun SettingsScreen(screen: AppScreen, state: ai.traceback.android.features.AppUiState, vm: MainViewModel, goto: (String) -> Unit) = FeatureLayout(screen, showTitle = false) {
    Text("Your account, protection and recovery preferences.", color = MaterialTheme.colorScheme.onSurfaceVariant)
    Surface(color = MaterialTheme.colorScheme.surfaceContainer, shape = RoundedCornerShape(16.dp)) {
        Row(Modifier.fillMaxWidth().padding(start = 16.dp, end = 8.dp, top = 8.dp, bottom = 8.dp), verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {
                Text("Automatic location updates", style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.SemiBold)
                Text("On enables Home updates; cloud reporting needs separate opt-in in Recover. Off pauses either session.", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
            Switch(checked = state.automaticLocationUpdatesEnabled, onCheckedChange = { enabled ->
                vm.setAutomaticLocationUpdatesEnabled(enabled)
                if (enabled) goto("home")
            })
        }
    }
    StatusCard("Location service", locationSettingsStatus(
        state.automaticLocationUpdatesEnabled,
        state.locationSessionStarting,
        state.locationSessionRunning,
        state.locationSessionMode,
        state.locationSessionError
    ))
    if (state.locationSessionMode == ai.traceback.android.core.location.LocationSessionMode.LOCAL) {
        state.sessionLocation?.let { observation ->
            StatusCard("Last on-device update", "Observed ${observation.observedAt} · accuracy ±${observation.accuracyM.toInt()} m")
        }
    }
    Text("Devices", style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.SemiBold)
    SettingsDestinationCatalog.devices.forEach { entry ->
        val item = AppScreens.byRoute(entry.route)
        SettingsLink(stringResource(item.titleRes), entry.status) { goto(entry.route) }
    }
    Text("Recovery", style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.SemiBold)
    SettingsDestinationCatalog.recovery.forEach { entry ->
        val item = AppScreens.byRoute(entry.route)
        SettingsLink(stringResource(item.titleRes), entry.status) { goto(entry.route) }
    }
    Text("Account and privacy", style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.SemiBold)
    StatusCard("Phone ownership", if (state.phoneVerified == true) "Verified for this account" else "Unverified · device enrollment requires phone ownership verification")
    if (state.phoneVerified != true) SettingsLink("Verify phone for this account", SettingsDestinationCatalog.phoneVerification.status) { goto("phone_verification") }
    SettingsDestinationCatalog.account.forEach { entry ->
        val item = AppScreens.byRoute(entry.route)
        SettingsLink(stringResource(item.titleRes), entry.status) { goto(entry.route) }
    }
}

@Composable
private fun HardwareScreen(screen: AppScreen, state: ai.traceback.android.features.AppUiState, vm: MainViewModel, goto: (String) -> Unit) = FeatureLayout(screen) {
    Text("This enrolls the Android phone currently running TraceBack. Hardware details describe the device but do not uniquely identify it. No IMEI is read automatically. The server may require a verified phone account.", color = MaterialTheme.colorScheme.onSurfaceVariant)
    if (state.phoneVerified == false) {
        StatusCard("Phone verification required", "Verify phone ownership for this signed-in account before device enrollment. Email/password registration remains OTP-free.")
        PrimaryAction("Verify phone for this account") { goto("phone_verification") }
    }
    val h = state.hardware
    listOf("manufacturer", "model", "brand", "os_version", "architecture", "ram_bytes", "storage_bytes", "battery_percent", "network_type").forEach { key ->
        val value = h.opt(key)?.toString()?.takeIf { it != "null" }?.let { formatHardwareValue(key, it) } ?: "Unavailable"
        StatusCard(key.replace('_', ' ').replaceFirstChar(Char::uppercase), value)
    }
    OutlinedTextField(state.deviceLabel, vm::updateLabel, Modifier.fillMaxWidth(), label = { Text("Friendly device name") }, singleLine = true)
    state.error?.let { StatusCard("Device registration failed", it) }
    state.result?.let { StatusCard("Device registration", it) }
    if (state.phoneVerified != false) PrimaryAction(if (state.busy) "Registering this phone…" else "Register this phone", enabled = !state.busy) { vm.registerDevice { goto("passport") } }
}

private fun formatHardwareValue(key: String, value: String): String = when (key) {
    "ram_bytes", "storage_bytes" -> value.toLongOrNull()?.let { bytes -> "%.1f GB".format(bytes / 1_073_741_824.0) } ?: value
    "battery_percent" -> "$value%"
    else -> value
}

@Composable
private fun PassportScreen(screen: AppScreen, state: ai.traceback.android.features.AppUiState, vm: MainViewModel) = FeatureLayout(screen) {
    PrimaryAction("Refresh Device Passport", enabled = !state.busy) { if (state.selectedDeviceId != null) vm.loadDevicePassport() else vm.loadDevices() }
    if (state.busy && state.passport.isEmpty()) StatusCard("Loading Device Passport", "Fetching owner-authorized information from the API.")
    else if (state.passport.isEmpty()) {
        state.error?.let { StatusCard("Passport unavailable", it) }
        if (state.error == null) EmptyState("Passport not loaded", "Select a device you own and refresh to load its owner-authorized passport.")
    }
    state.passport.forEach { (key, value) -> StatusCard(key.replace('_', ' ').replaceFirstChar(Char::uppercase), value.ifBlank { "Not provided" }) }
    StatusCard("Evidence level", "Self-declared. It does not establish legal title or prove the physical phone is present.")
}

@Composable
private fun LocationScreen(screen: AppScreen, state: ai.traceback.android.features.AppUiState, vm: MainViewModel, goto: (String) -> Unit) = FeatureLayout(screen) {
    val context = LocalContext.current
    var backgroundGranted by remember { mutableStateOf(false) }
    var foregroundLocationGranted by remember { mutableStateOf(false) }
    val lifecycleOwner = androidx.lifecycle.compose.LocalLifecycleOwner.current
    fun refreshBackgroundPermission() {
        foregroundLocationGranted = ContextCompat.checkSelfPermission(context, Manifest.permission.ACCESS_FINE_LOCATION) == android.content.pm.PackageManager.PERMISSION_GRANTED ||
            ContextCompat.checkSelfPermission(context, Manifest.permission.ACCESS_COARSE_LOCATION) == android.content.pm.PackageManager.PERMISSION_GRANTED
        backgroundGranted = Build.VERSION.SDK_INT < 29 || ContextCompat.checkSelfPermission(context, Manifest.permission.ACCESS_BACKGROUND_LOCATION) == android.content.pm.PackageManager.PERMISSION_GRANTED
    }
    androidx.compose.runtime.DisposableEffect(context) {
        val observer = androidx.lifecycle.LifecycleEventObserver { _, event ->
            if (event == androidx.lifecycle.Lifecycle.Event.ON_RESUME) {
                refreshBackgroundPermission()
                vm.syncLocationPermission()
            }
        }
        lifecycleOwner.lifecycle.addObserver(observer)
        refreshBackgroundPermission()
        onDispose { lifecycleOwner.lifecycle.removeObserver(observer) }
    }
    val notificationPermission = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { granted ->
        if (granted) startCloudSession(context, state, vm, backgroundGranted)
        else vm.showLocationSessionError("Allow notifications so Android can show the active reporting session and its Stop control.")
    }
    val oneShotPermission = rememberLauncherForActivityResult(ActivityResultContracts.RequestMultiplePermissions()) { result ->
        if (result.values.any { it }) vm.captureLocation() else vm.syncLocationPermission()
    }
    val sessionPermission = rememberLauncherForActivityResult(ActivityResultContracts.RequestMultiplePermissions()) { result ->
        if (result.values.any { it } && state.locationConsent) {
            if (Build.VERSION.SDK_INT >= 33 && ContextCompat.checkSelfPermission(context, Manifest.permission.POST_NOTIFICATIONS) != android.content.pm.PackageManager.PERMISSION_GRANTED)
                notificationPermission.launch(Manifest.permission.POST_NOTIFICATIONS)
            else startCloudSession(context, state, vm, backgroundGranted)
        } else if (!state.locationConsent) vm.showLocationSessionError("Record location consent for this registered device before cloud reporting.")
        else vm.showLocationSessionError("Allow location access, then start cloud reporting again.")
    }
    Text("Find your phone", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.SemiBold)
    val selectedDevice = state.devices.firstOrNull { it.id == state.selectedDeviceId }
    if (selectedDevice == null) {
        EmptyState("No enrolled devices", "Signing in does not register a phone. Only server-saved reports from an enrolled device appear here; local-only location stays on that phone.")
        if (state.signedIn && state.phoneVerified == false) {
            StatusCard("Enrollment needs verified phone ownership", "Verify the phone number on this account, then register this phone. Local-only location is never shown as remotely available.")
            PrimaryAction("Verify phone to continue") { goto("phone_verification") }
        } else if (state.signedIn && state.phoneVerified == true) {
            PrimaryAction("Register this phone") { goto("add_device") }
        }
    } else {
        StatusCard("Selected device", "${selectedDevice.label} · ${selectedDevice.platform}")
        val latestSynced = state.serverLocations.maxByOrNull { it.observedAt }
        if (latestSynced == null) {
            StatusCard("Not synced", "${selectedDevice.label} has no location report saved on the server yet. A location seen only on that phone is not available here.")
        } else {
            LocationMap(listOf(latestSynced), height = 250.dp)
            val freshLabel = if (latestSynced.fresh) "Last synced" else "Last seen"
            StatusCard(freshLabel, "${latestSynced.observedAt} · accuracy ±${latestSynced.accuracyM.toInt()} m")
            latestSynced.receivedAt?.let { StatusCard("Server received", it) }
        }
        PrimaryAction("Find my phone", enabled = state.locationConsent && !state.busy) {
            if (state.locationConsent) oneShotPermission.launch(arrayOf(Manifest.permission.ACCESS_COARSE_LOCATION, Manifest.permission.ACCESS_FINE_LOCATION))
        }
        Text("On this phone, this captures and uploads a location with your consent. On another phone, you can view only reports this device synced earlier.", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
    }
    Text("Location sync", style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.SemiBold)
    Text("Consent and device enrollment are required. The retry queue uploads authorized reports when connectivity returns.")
    val hasInstallation = state.selectedDeviceId != null && state.selectedInstallationId != null
    StatusCard("Selected installation", if (hasInstallation) "Registered installation selected." else "Register and verify this phone before cloud reporting.")
    StatusCard("Product consent", if (state.locationConsent) "Granted for the selected device." else "Not granted for the selected device.")
    if (hasInstallation && !state.locationConsent) SecondaryAction("Record location consent") { vm.setConsent("location", true) }
    StatusCard("Android location permission", if (foregroundLocationGranted) "Allowed for this app. A report is sent only after you request one or start cloud reporting." else "Not allowed. Grant foreground location access before a phone report can sync.")
    if (hasInstallation && !foregroundLocationGranted) SecondaryAction("Open location permission settings") { context.startActivity(Intent(android.provider.Settings.ACTION_APPLICATION_DETAILS_SETTINGS, "package:${context.packageName}".toUri())) }
    if (Build.VERSION.SDK_INT >= 29) {
        StatusCard("Background access", if (backgroundGranted) "Allowed. Android battery controls can still pause updates." else "Cloud reporting in the background requires Allow all the time. Grant it in Android settings.")
        if (!backgroundGranted) SecondaryAction("Open location permission settings") { context.startActivity(Intent(android.provider.Settings.ACTION_APPLICATION_DETAILS_SETTINGS, "package:${context.packageName}".toUri())) }
    }
    if (state.locationSessionRunning) {
        StatusCard(if (state.locationSessionMode == ai.traceback.android.core.location.LocationSessionMode.CLOUD) "Cloud reporting active" else "On-device updates active", "Requested interval about ${state.requestedLocationIntervalMs / 1000} seconds. Android may delay or pause location updates.")
        state.locationSessionError?.let { StatusCard("Session status", it) }
        SecondaryAction("Stop location session") { vm.stopLocationSession() }
    } else if (state.locationSessionStarting) StatusCard("Location session", "Starting. Waiting for Android to confirm location updates…")
    else state.locationSessionError?.let { StatusCard("Location session", it) }
    val latest = state.serverLocations.maxByOrNull { it.observedAt }
    if (latest != null) LocationMap(listOf(latest), height = 320.dp)
    val localOnly = state.localLocation?.takeIf { point -> state.serverLocations.none { it.observedAt == point.observedAt } }
    localOnly?.let { StatusCard("Not synced · this phone only", "Observed ${it.observedAt} · accuracy ±${it.accuracyM.toInt()} m. It is not visible to another device until the server confirms upload.") }
    if (latest == null) EmptyState("No location synced", "Request a location from this phone after setup. A map base layer alone cannot locate a device.") else {
        StatusCard(if (latest.fresh) "Last synced" else "Last seen", "Observed ${latest.observedAt} · accuracy ±${latest.accuracyM.toInt()} m")
        latest.receivedAt?.let { StatusCard("Server received", it) }
    }
    StatusCard("Pending reports", "${state.queuePending} waiting to sync; ${state.queueBlocked} rejected or waiting for authorization.")
    SecondaryAction("Refresh saved locations") { vm.loadLocations() }
    PrimaryAction("Request one location", "request_location", enabled = state.locationConsent) { oneShotPermission.launch(arrayOf(Manifest.permission.ACCESS_COARSE_LOCATION, Manifest.permission.ACCESS_FINE_LOCATION)) }
    PrimaryAction("Start cloud location reporting", enabled = hasInstallation && state.locationConsent && backgroundGranted && !state.locationSessionRunning) {
        sessionPermission.launch(arrayOf(Manifest.permission.ACCESS_COARSE_LOCATION, Manifest.permission.ACCESS_FINE_LOCATION))
    }
    if (!state.locationConsent) Text("A new staging account may not have verified ownership yet. Cloud registration and sharing stay unavailable until verification succeeds.", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
    SecondaryAction("View local queue") { vm.refreshQueue() }
    StatusCard("Background limits", "Android may delay work due to Doze, vendor battery controls, force-stop, missing permissions or network loss. This app cannot guarantee uninterrupted collection.")
}

private fun startCloudSession(
    context: android.content.Context,
    state: ai.traceback.android.features.AppUiState,
    vm: MainViewModel,
    backgroundGranted: Boolean
) {
    if (state.selectedDeviceId == null || state.selectedInstallationId == null) {
        vm.showLocationSessionError("Register and verify this phone before cloud reporting.")
        return
    }
    if (!state.locationConsent) {
        vm.showLocationSessionError("Record location consent for the selected device first.")
        return
    }
    if (!backgroundGranted) {
        vm.showLocationSessionError("Allow all the time in Android settings before starting cloud reports in the background.")
        return
    }
    if (Build.VERSION.SDK_INT >= 33 && ContextCompat.checkSelfPermission(context, Manifest.permission.POST_NOTIFICATIONS) != android.content.pm.PackageManager.PERMISSION_GRANTED) {
        vm.showLocationSessionError("Allow notifications so the active session and Stop control stay visible.")
        return
    }
    ai.traceback.android.core.location.LocationSessionState.starting(ai.traceback.android.core.location.LocationSessionMode.CLOUD)
    val intent = Intent(context, LocationCaptureService::class.java).setAction(LocationCaptureService.ACTION_START)
    runCatching { ContextCompat.startForegroundService(context, intent) }
        .onFailure { ai.traceback.android.core.location.LocationSessionState.startFailed("Android could not start cloud reporting. Check permissions and notifications, then retry.") }
}

@Composable
private fun PermissionScreen(screen: AppScreen, locationLauncher: androidx.activity.compose.ManagedActivityResultLauncher<Array<String>, Map<String, Boolean>>, notificationLauncher: androidx.activity.compose.ManagedActivityResultLauncher<String, Boolean>, onContinue: () -> Unit) = FeatureLayout(screen) {
    StatusCard("Location", "Used for a location view you start on this phone. Cloud recovery reporting is separate and needs verified device ownership and consent. Allow all the time is requested only for that cloud background mode.")
    PrimaryAction("Allow location while using the app") { locationLauncher.launch(arrayOf(Manifest.permission.ACCESS_COARSE_LOCATION, Manifest.permission.ACCESS_FINE_LOCATION)) }
    StatusCard("Notifications", "Used for visible recovery-session status and future security alerts. Remote push delivery is not configured.")
    SecondaryAction(if (Build.VERSION.SDK_INT >= 33) "Allow notifications" else "Notifications are controlled by Android settings") {
        if (Build.VERSION.SDK_INT >= 33) notificationLauncher.launch(Manifest.permission.POST_NOTIFICATIONS)
    }
    StatusCard("Bluetooth and accessibility", "BLE recovery is disabled. The app does not request Accessibility Service access.")
    PrimaryAction("Continue to device setup") { onContinue() }
}

@Composable
private fun CapabilityScreen(screen: AppScreen, state: ai.traceback.android.features.AppUiState, goto: (String) -> Unit, vm: MainViewModel) = FeatureLayout(screen) {
    val hostActivity = LocalActivity.current as? FragmentActivity
    if (hostActivity == null) {
        StatusCard("Action unavailable", "Sensitive confirmation requires the active TraceBack screen.")
        return@FeatureLayout
    }
    when (screen.route) {
        "lost_mode" -> {
            StatusCard("App-level Lost Mode", "The owner request stays pending until this enrolled app fetches it and returns a signed acknowledgement. It cannot lock the Android operating system or control power/reset.")
            SecondaryAction("Check this phone for pending recovery commands") { vm.syncRemoteCommandsNow() }
            if (state.protectionHealth.optBoolean("mfa_enabled", false)) OutlinedTextField(state.mfaCode, vm::updateMfaCode, Modifier.fillMaxWidth(), label = { Text("Current six-digit MFA code") }, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.NumberPassword), singleLine = true)
            OutlinedTextField(state.appPinInput, vm::updateAppPin, Modifier.fillMaxWidth(), label = { Text("App PIN confirmation") }, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.NumberPassword), singleLine = true)
            PrimaryAction("Confirm and request Lost Mode", enabled = state.appPinInput.length >= 6) {
                if (vm.verifyAppPin()) confirmWithDeviceAuthentication(hostActivity, "Request Lost Mode") { ok, reason -> if (ok) vm.requestLostMode() else vm.showSecurityError(reason ?: "Device authentication was cancelled.") }
            }
            Text("Lost Mode cannot lock the operating system or make a phone report while powered off.")
        }
        "offline_recovery" -> StatusCard("Research only", "Bluetooth participant finding is inactive until the rotating-identifier protocol and anti-stalking review pass physical-device tests.")
        "reset_recovery" -> StatusCard("Reset limitation", "The cloud registry record remains. A factory-reset app cannot send a new location or prove a deleted installation key. Restore requires account and ownership verification.")
        "emergency_rescue" -> {
            Text("Send a one-hour recovery snapshot to an accepted contact. TraceBack does not contact emergency services.")
            OutlinedTextField(state.rescueContactIdInput, vm::updateRescueContactId, Modifier.fillMaxWidth(), label = { Text("Accepted contact grant IDs (comma separated)") }, minLines = 2)
            Row(verticalAlignment = Alignment.CenterVertically) { Checkbox(state.includeRescueLocation, vm::setRescueLocation); Text("Include my last permitted location (requires active consent)") }
            Row(verticalAlignment = Alignment.CenterVertically) { Checkbox(state.activateRescueLostMode, vm::setRescueLostMode); Text("Request Lost Mode; the device may not acknowledge") }
            if (state.protectionHealth.optBoolean("mfa_enabled", false)) OutlinedTextField(state.mfaCode, vm::updateMfaCode, Modifier.fillMaxWidth(), label = { Text("Current six-digit MFA code") }, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.NumberPassword), singleLine = true)
            OutlinedTextField(state.appPinInput, vm::updateAppPin, Modifier.fillMaxWidth(), label = { Text("App PIN confirmation") }, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.NumberPassword), singleLine = true)
            PrimaryAction("Confirm with app PIN and device authentication", enabled = state.appPinInput.length >= 6) {
                if (vm.verifyAppPin()) confirmWithDeviceAuthentication(hostActivity, "Share emergency recovery snapshot") { ok, reason -> if (ok) vm.createEmergencyRescue() else vm.showSecurityError(reason ?: "Device authentication was cancelled.") }
            }
            state.lastRescueIds.forEach { id -> SecondaryAction("Revoke rescue share $id") {
                if (vm.verifyAppPin()) confirmWithDeviceAuthentication(hostActivity, "Revoke rescue snapshot") { ok, reason -> if (ok) vm.revokeEmergencyRescue(id) else vm.showSecurityError(reason ?: "Device authentication was cancelled.") }
            } }
            StatusCard("Protection health", "Last successful sync: ${state.protectionHealth.optString("last_successful_sync", "Unknown")}; client permission state: ${state.protectionHealth.optString("os_permission_status", "Unknown")}.")
            StatusCard("Dispatch", "No emergency service or push provider is connected. Contact a trusted person or local emergency services directly if you need urgent help.")
        }
        "trusted_contacts" -> {
            OutlinedTextField(state.contactUserIdInput, vm::updateContactUserId, Modifier.fillMaxWidth(), label = { Text("Trusted contact TraceBack user UUID") }, singleLine = true)
            if (state.protectionHealth.optBoolean("mfa_enabled", false)) OutlinedTextField(state.mfaCode, vm::updateMfaCode, Modifier.fillMaxWidth(), label = { Text("Current six-digit MFA code") }, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.NumberPassword), singleLine = true)
            OutlinedTextField(state.appPinInput, vm::updateAppPin, Modifier.fillMaxWidth(), label = { Text("App PIN confirmation") }, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.NumberPassword), singleLine = true)
            PrimaryAction("Invite for rescue-only sharing", enabled = state.appPinInput.length >= 6) {
                if (vm.verifyAppPin()) confirmWithDeviceAuthentication(hostActivity, "Invite trusted rescue contact") { ok, reason -> if (ok) vm.inviteTrustedContact() else vm.showSecurityError(reason ?: "Device authentication was cancelled.") }
            }
            state.trustedContactRows.forEach { row ->
                StatusCard("Your contacts", row)
                SecondaryAction("Revoke contact grant") {
                    if (vm.verifyAppPin()) confirmWithDeviceAuthentication(hostActivity, "Revoke trusted contact") { ok, reason -> if (ok) vm.revokeTrustedContact(row.substringBefore(" · ")) else vm.showSecurityError(reason ?: "Device authentication was cancelled.") }
                }
            }
            OutlinedTextField(state.contactInvitationIdInput, vm::updateContactInvitationId, Modifier.fillMaxWidth(), label = { Text("Invitation ID to accept") }, singleLine = true)
            PrimaryAction("Accept invitation") { vm.acceptTrustedContactInvitation() }
            state.pendingContactRows.forEach { StatusCard("Incoming invitation", it) }
            StatusCard("Privacy", "Only selected accepted contacts receive a time-limited snapshot. You can revoke access. Address-book contacts are not uploaded.")
        }
        "separation_guard" -> {
            Row(verticalAlignment = Alignment.CenterVertically) { Switch(state.separationGuardEnabled, vm::setSeparationGuard); Text("Enable separation alert preference") }
            PrimaryAction("Save preference") { vm.saveProtectionPreferences() }
            StatusCard("Bluetooth companion", "Background BLE discovery remains disabled pending physical-device and anti-stalking validation. No proximity alert is active.")
            StatusCard("Safe zones", "Safe-zone coordinates stay on this phone. Local geofence setup is not available in this build.")
        }
        "travel_guard" -> {
            Row(verticalAlignment = Alignment.CenterVertically) { Switch(state.travelGuardEnabled, vm::setTravelGuard); Text("Travel Guard") }
            PrimaryAction("Save travel preference") { vm.saveProtectionPreferences() }
            StatusCard("Mode behavior", "This preference is stored with the device record. Automatic travel detection, background check scheduling and alerts are best-effort and not active in this build.")
            SecondaryAction("Review recovery readiness") { goto("security") }
        }
        "battery_guardian" -> {
            LaunchedEffect(Unit) { vm.refreshHardware() }
            StatusCard("Current battery", state.hardware.opt("battery_percent")?.toString()?.takeIf { it != "null" }?.let { "$it%" } ?: "Unavailable")
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text("Local low-battery alert", modifier = Modifier.weight(1f))
                Switch(state.batteryGuardianEnabled, vm::setBatteryGuardianEnabled)
            }
            Text("Alert this phone at or below ${state.batteryGuardianThreshold}%. Android schedules checks no more often than about every 15 minutes and may delay or skip them.")
            Slider(value = state.batteryGuardianThreshold.toFloat(), onValueChange = { vm.setBatteryGuardianThreshold(it.toInt()) }, valueRange = 5f..50f, steps = 8, enabled = !state.busy)
            StatusCard("Local alert", if (state.batteryGuardianEnabled) "Enabled on this phone. Alerts are best-effort and notification permission is required." else "Paused. Enable the switch to schedule local checks.")
            Text("Selected device's cloud recovery threshold: ${state.batteryAlertThreshold}%")
            Slider(value = state.batteryAlertThreshold.toFloat(), onValueChange = { vm.setBatteryThreshold(it.toInt()) }, valueRange = 5f..50f, steps = 8, enabled = !state.busy && state.selectedDeviceId != null)
            PrimaryAction("Save selected device protection settings", enabled = state.selectedDeviceId != null && !state.busy) { vm.saveProtectionPreferences() }
            if (!NotificationManagerCompat.from(hostActivity).areNotificationsEnabled()) {
                SecondaryAction("Open notification settings") {
                    val settingsIntent = if (Build.VERSION.SDK_INT >= 26) {
                        Intent(android.provider.Settings.ACTION_APP_NOTIFICATION_SETTINGS)
                            .putExtra(android.provider.Settings.EXTRA_APP_PACKAGE, hostActivity.packageName)
                    } else {
                        Intent(android.provider.Settings.ACTION_APPLICATION_DETAILS_SETTINGS, "package:${hostActivity.packageName}".toUri())
                    }
                    hostActivity.startActivity(settingsIntent)
                }
            }
            StatusCard("Last permitted observation", state.location ?: "No local observation is available in this session.")
            StatusCard("Delivery limits", "The alert only reminds about this phone's battery; it does not transmit location. WorkManager, Android battery restrictions, force-stop and notification settings can delay or prevent alerts. No final location report before power loss is guaranteed.")
        }
        "ownership_transfer" -> {
            fun confirmTransferAction(title: String, action: () -> Unit) {
                if (!state.appPinConfigured) { vm.showSecurityError("Set an app PIN in Security before transferring ownership."); return }
                if (vm.verifyAppPin()) confirmWithDeviceAuthentication(hostActivity, title) { ok, reason ->
                    if (ok) action() else vm.showSecurityError(reason ?: "Device authentication was cancelled.")
                }
            }
            StatusCard("Secure ownership transfer", "The buyer must accept with the verified phone named by the seller. The seller's enrolled phone signs the possession proof. Completing transfer revokes the old owner's device access; the buyer must enroll again.")
            StatusCard("Requirements", when {
                state.phoneVerified != true -> "This account's phone is not verified. Verified seller and buyer phone ownership is required."
                !state.protectionHealth.optBoolean("mfa_enabled", false) -> "Enable authenticator MFA in Settings → App lock and account security first."
                state.selectedDeviceId == null -> "Select an owned device first."
                state.selectedInstallationId == null -> "Use the Android phone with the active enrolled installation key to complete the seller proof."
                else -> "Verified phone, MFA and the enrolled device key are available in this session. The backend checks ownership, loss/dispute status, invitation expiry and replay."
            })
            if (state.appPinConfigured) OutlinedTextField(state.appPinInput, vm::updateAppPin, Modifier.fillMaxWidth(), label = { Text("App PIN for transfer confirmation") }, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.NumberPassword), singleLine = true)
            else SecondaryAction("Set app PIN in Security") { goto("security") }

            Text("Seller: create an invitation", style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.SemiBold)
            OutlinedTextField(state.transferBuyerPhone, vm::updateTransferBuyerPhone, Modifier.fillMaxWidth(), label = { Text("Buyer's verified phone with country code") }, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Phone), singleLine = true)
            Text("Transfer type")
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                listOf("sale" to "Sale", "gift" to "Gift", "second_hand" to "Second hand").forEach { (value, label) ->
                    FilterChip(selected = state.transferMethod == value, onClick = { vm.setTransferMethod(value) }, label = { Text(label) })
                }
            }
            if (state.protectionHealth.optBoolean("mfa_enabled", false)) {
                OutlinedTextField(state.mfaCode, vm::updateMfaCode, Modifier.fillMaxWidth(), label = { Text("Current six-digit authenticator code") }, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.NumberPassword), singleLine = true)
            }
            PrimaryAction("Create expiring invitation", enabled = state.phoneVerified == true && state.protectionHealth.optBoolean("mfa_enabled", false) && state.selectedInstallationId != null && state.transferBuyerPhone.startsWith("+") && !state.busy) {
                confirmTransferAction("Create ownership transfer invitation", vm::createOwnershipTransferInvitation)
            }
            state.transferInvitationToken?.let { token ->
                StatusCard("One-time invitation token", "$token\nExpires: ${state.transferInvitationExpires ?: "server expiry not returned"}. Treat this token like a password and share it only with the intended buyer.")
                SecondaryAction("Share invitation link") {
                    val share = Intent(Intent.ACTION_SEND).setType("text/plain")
                        .putExtra(Intent.EXTRA_TEXT, "TraceBack device transfer invitation (expires ${state.transferInvitationExpires ?: "as shown in app"}): traceback://transfer/$token")
                    hostActivity.startActivity(Intent.createChooser(share, "Share transfer invitation"))
                }
            }

            Text("Buyer: accept an invitation", style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.SemiBold)
            OutlinedTextField(state.transferTokenInput, vm::updateTransferToken, Modifier.fillMaxWidth(), label = { Text("Invitation token or TraceBack link") }, singleLine = true)
            PrimaryAction("Accept with this verified account", enabled = state.phoneVerified == true && state.transferTokenInput.isNotBlank() && !state.busy) {
                confirmTransferAction("Accept device ownership invitation", vm::acceptOwnershipTransferInvitation)
            }
            state.transferPossessionChallenge?.let { challenge ->
                StatusCard("Send these proof details to the seller", "Transfer ID: ${state.transferIdInput}\nYour TraceBack user ID: ${state.userId ?: "unavailable"}\nDevice possession challenge: $challenge")
                SecondaryAction("Share possession proof request with seller") {
                    val share = Intent(Intent.ACTION_SEND).setType("text/plain")
                        .putExtra(Intent.EXTRA_TEXT, "TraceBack transfer proof request\nTransfer ID: ${state.transferIdInput}\nBuyer account ID: ${state.userId.orEmpty()}\nDevice possession challenge: $challenge")
                    hostActivity.startActivity(Intent.createChooser(share, "Share proof request"))
                }
            }

            Text("Seller: confirm device possession", style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.SemiBold)
            OutlinedTextField(state.transferIdInput, vm::updateTransferId, Modifier.fillMaxWidth(), label = { Text("Transfer ID") }, singleLine = true)
            OutlinedTextField(state.transferBuyerUserId, vm::updateTransferBuyerUserId, Modifier.fillMaxWidth(), label = { Text("Buyer's TraceBack user ID") }, singleLine = true)
            OutlinedTextField(state.transferChallengeInput, vm::updateTransferChallenge, Modifier.fillMaxWidth(), label = { Text("Challenge from buyer") }, singleLine = true)
            PrimaryAction("Sign proof and complete transfer", enabled = state.phoneVerified == true && state.protectionHealth.optBoolean("mfa_enabled", false) && state.selectedInstallationId != null && !state.busy) {
                confirmTransferAction("Sign device possession proof and transfer ownership", vm::completeOwnershipTransfer)
            }
            SecondaryAction("Cancel pending transfer") {
                confirmTransferAction("Cancel ownership transfer", vm::cancelOwnershipTransfer)
            }
            state.transferReceipt?.let { receipt ->
                StatusCard("Redacted transfer receipt", "Receipt ID: ${receipt.optString("receipt_id")} · ownership epoch ${receipt.optInt("target_epoch")} · legal title verified: ${receipt.optBoolean("legal_title_verified", false)}")
            }
            Text("This screen does not verify legal title or send data to an authority. A transfer does not expose the buyer's location to the seller.", color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
        "buy_used_phone" -> StatusCard("Unknown status", "Used-device verification is not connected. This app cannot declare a device free of ownership disputes or theft reports.")
        "notifications" -> StatusCard("Remote push unavailable", "There is no notification API or push-provider configuration in this environment. Security alerts are not fabricated.")
        "help" -> StatusCard("Support", "If you believe your device is stolen, preserve purchase records and contact local authorities and your carrier through their official channels.")
        else -> StatusCard("Capability status", "This screen is available. Live data appears only when an authorized backend endpoint is connected.")
    }
    if (screen.route == "notifications") SecondaryAction("Permission settings") { goto("permissions") }
}

@Composable
private fun DeviceRow(device: ai.traceback.android.features.DeviceCard, selected: Boolean = false, onClick: () -> Unit) {
    ElevatedCard(onClick = onClick, shape = RoundedCornerShape(20.dp), colors = CardDefaults.elevatedCardColors(containerColor = MaterialTheme.colorScheme.surfaceContainerLow), modifier = Modifier.fillMaxWidth()) {
        Row(Modifier.fillMaxWidth().padding(16.dp), verticalAlignment = Alignment.CenterVertically) {
            Surface(color = MaterialTheme.colorScheme.secondaryContainer, shape = RoundedCornerShape(16.dp)) {
                Icon(Icons.Default.PhoneAndroid, contentDescription = null, tint = MaterialTheme.colorScheme.onSecondaryContainer, modifier = Modifier.padding(14.dp).size(28.dp))
            }
            Spacer(Modifier.width(14.dp))
            Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(3.dp)) {
                Text(device.label, style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.SemiBold)
                Text("${device.platform.replaceFirstChar(Char::uppercase)} · Registered", style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
            if (selected) Icon(Icons.Default.CheckCircle, contentDescription = "Selected device", tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(22.dp))
            else Icon(Icons.AutoMirrored.Filled.KeyboardArrowRight, contentDescription = "Open device", tint = MaterialTheme.colorScheme.onSurfaceVariant, modifier = Modifier.size(22.dp))
        }
    }
}

@Composable
private fun StatusCard(title: String, body: String) {
    ElevatedCard(shape = RoundedCornerShape(18.dp), colors = CardDefaults.elevatedCardColors(containerColor = MaterialTheme.colorScheme.surfaceContainerLow), modifier = Modifier.fillMaxWidth()) {
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            Text(title, style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.SemiBold)
            Text(body, style = MaterialTheme.typography.bodyMedium)
        }
    }
}

@Composable
private fun MetricCard(label: String, value: String, modifier: Modifier = Modifier) {
    ElevatedCard(modifier, shape = RoundedCornerShape(18.dp)) { Column(Modifier.padding(16.dp)) { Text(value, style = MaterialTheme.typography.headlineMedium, fontWeight = FontWeight.Bold); Text(label, style = MaterialTheme.typography.bodySmall) } }
}

@Composable
private fun EmptyState(title: String, body: String) { StatusCard(title, body) }

@Composable
private fun PrimaryAction(label: String, tag: String? = null, enabled: Boolean = true, onClick: () -> Unit) {
    Button(onClick, Modifier.fillMaxWidth().then(if (tag != null) Modifier.testTag(tag) else Modifier), enabled = enabled, shape = RoundedCornerShape(14.dp), contentPadding = PaddingValues(vertical = 14.dp)) { Text(label) }
}
@Composable
private fun SecondaryAction(label: String, onClick: () -> Unit) {
    OutlinedButton(onClick, Modifier.fillMaxWidth(), shape = RoundedCornerShape(14.dp), contentPadding = PaddingValues(vertical = 13.dp)) { Text(label) }
}
