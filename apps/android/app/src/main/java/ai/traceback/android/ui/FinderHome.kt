package ai.traceback.android.ui

import android.Manifest
import android.content.Intent
import android.provider.Settings
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.core.content.ContextCompat
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.KeyboardArrowRight
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.core.net.toUri
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.compose.LocalLifecycleOwner
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import ai.traceback.android.features.AppUiState
import ai.traceback.android.features.MainViewModel
import java.text.SimpleDateFormat
import java.util.Locale
import java.util.TimeZone

@Composable
fun FinderHome(state: AppUiState, vm: MainViewModel, onDevices: () -> Unit, onSettings: () -> Unit) {
    val context = LocalContext.current
    val lifecycleOwner = LocalLifecycleOwner.current
    var showInfo by remember { mutableStateOf(false) }
    val startAfterNotice = remember { mutableStateOf(false) }
    var appResumed by remember { mutableStateOf(lifecycleOwner.lifecycle.currentState.isAtLeast(Lifecycle.State.STARTED)) }
    var hasLocationPermission by remember { mutableStateOf(false) }
    val notificationPermission = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { granted ->
        if (granted && startAfterNotice.value) vm.resumeAutomaticLocationUpdatesIfAllowed()
        else if (startAfterNotice.value) vm.showLocationSessionError("Allow notifications so Android can show the active location session and its Stop control.")
        startAfterNotice.value = false
    }
    val locationPermission = rememberLauncherForActivityResult(ActivityResultContracts.RequestMultiplePermissions()) { grants ->
        hasLocationPermission = grants.values.any { it }
        if (hasLocationPermission) requestSessionNotification(context, startAfterNotice, notificationPermission, vm)
        else vm.showLocationSessionError("Location permission is needed for automatic updates. Allow it to continue.")
    }
    fun requestLocationPermissionIfNeeded(force: Boolean = false) {
        hasLocationPermission = hasGrantedLocationPermission(context)
        if (hasLocationPermission) {
            requestSessionNotification(context, startAfterNotice, notificationPermission, vm, userInitiated = force)
        } else if (force || vm.markLocationPermissionPromptedIfFirst()) {
            if (force) vm.markLocationPermissionPromptedIfFirst()
            locationPermission.launch(arrayOf(Manifest.permission.ACCESS_COARSE_LOCATION, Manifest.permission.ACCESS_FINE_LOCATION))
        } else {
            vm.showLocationSessionError("Location permission is off. Allow it to resume automatic updates.")
        }
    }
    DisposableEffect(lifecycleOwner) {
        val observer = LifecycleEventObserver { _, event ->
            when (event) {
                Lifecycle.Event.ON_RESUME -> {
                    appResumed = true
                    hasLocationPermission = hasGrantedLocationPermission(context)
                }
                Lifecycle.Event.ON_PAUSE -> appResumed = false
                else -> Unit
            }
        }
        lifecycleOwner.lifecycle.addObserver(observer)
        onDispose { lifecycleOwner.lifecycle.removeObserver(observer) }
    }
    LaunchedEffect(appResumed, state.automaticLocationUpdatesEnabled, state.locationSessionRunning, state.locationSessionStarting) {
        if (appResumed) {
            val autoEnabled = vm.refreshAutomaticLocationUpdatesPreference()
            val session = ai.traceback.android.core.location.LocationSessionState.state.value
            if (autoEnabled && !session.running && !session.starting) requestLocationPermissionIfNeeded()
        }
    }
    val fix = state.sessionLocation ?: state.phonePreview ?: state.localLocation
    val locating = state.previewBusy || state.locationSessionStarting
    val colors = MaterialTheme.colorScheme
    Column(Modifier.fillMaxSize().testTag("finder_home")) {
        Box(Modifier.weight(1f).fillMaxWidth()) {
            LocationMap(listOfNotNull(fix), modifier = Modifier.fillMaxSize(), height = null)
            Surface(
                modifier = Modifier.align(Alignment.TopCenter).padding(16.dp).fillMaxWidth(),
                shape = RoundedCornerShape(24.dp), shadowElevation = 4.dp
            ) {
                Row(Modifier.padding(start = 18.dp, top = 8.dp, bottom = 8.dp, end = 6.dp), verticalAlignment = Alignment.CenterVertically) {
                    Icon(Icons.Default.MyLocation, null, tint = colors.primary, modifier = Modifier.size(24.dp))
                    Spacer(Modifier.width(12.dp))
                    Column(Modifier.weight(1f)) {
                        Text("TraceBack", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                        Text("Find your phone", style = MaterialTheme.typography.bodySmall, color = colors.onSurfaceVariant)
                    }
                    IconButton(onClick = onSettings) { Icon(Icons.Default.Settings, contentDescription = "Open settings") }
                }
            }
            FloatingActionButton(
                onClick = {
                    if (hasGrantedLocationPermission(context)) vm.showMyLocation()
                    else requestLocationPermissionIfNeeded(force = true)
                },
                modifier = Modifier.align(Alignment.BottomEnd).padding(18.dp).testTag("recenter_map")
                    .semantics { contentDescription = "Show current location" },
                containerColor = colors.surface,
                contentColor = colors.primary
            ) { Icon(Icons.Default.MyLocation, contentDescription = "Show current location") }
        }
        Surface(shape = RoundedCornerShape(topStart = 28.dp, topEnd = 28.dp), tonalElevation = 2.dp) {
            Column(
                Modifier.fillMaxWidth().heightIn(max = 330.dp).verticalScroll(rememberScrollState()).padding(horizontal = 20.dp, vertical = 16.dp),
                verticalArrangement = Arrangement.spacedBy(12.dp)
            ) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text("This phone", Modifier.weight(1f), style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.SemiBold)
                    Surface(shape = RoundedCornerShape(50), color = colors.surfaceContainer) {
                        Text("On this phone", Modifier.padding(horizontal = 12.dp, vertical = 7.dp), style = MaterialTheme.typography.labelMedium, color = colors.onSurfaceVariant)
                    }
                }
                val locationError = state.locationSessionError ?: state.previewError
                if (locationError != null) {
                    Text(locationError, color = colors.error, style = MaterialTheme.typography.bodyMedium)
                    Row {
                        TextButton(onClick = { context.startActivity(Intent(Settings.ACTION_LOCATION_SOURCE_SETTINGS)) }) { Text("Location settings") }
                        if (!hasLocationPermission) TextButton(onClick = { requestLocationPermissionIfNeeded(force = true) }) { Text("Allow location") }
                        else TextButton(onClick = { context.startActivity(Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, "package:${context.packageName}".toUri())) }) { Text("App permissions") }
                    }
                }
                if (state.locationSessionRunning) {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Icon(Icons.Default.Circle, contentDescription = null, tint = colors.primary, modifier = Modifier.size(10.dp))
                        Spacer(Modifier.width(8.dp))
                        Text(if (state.locationSessionMode == ai.traceback.android.core.location.LocationSessionMode.LOCAL) "This phone is updating location" else "Cloud reporting active", style = MaterialTheme.typography.bodySmall, color = colors.onSurfaceVariant)
                    }
                } else if (locating) {
                    Text("Getting this phone's location…", style = MaterialTheme.typography.bodySmall, color = colors.onSurfaceVariant)
                } else {
                    Text(
                        if (fix == null) "Location hasn't been captured yet" else "Last position · ${displayTime(fix.observedAt)} · accuracy ±${fix.accuracyM.toInt()} m",
                        style = MaterialTheme.typography.bodyMedium, color = colors.onSurfaceVariant
                    )
                }
                if (state.devices.isEmpty()) {
                    Surface(color = colors.surfaceContainer, shape = RoundedCornerShape(16.dp)) {
                        Row(Modifier.fillMaxWidth().padding(14.dp), verticalAlignment = Alignment.CenterVertically) {
                            Icon(Icons.Default.Add, null, tint = colors.primary, modifier = Modifier.size(24.dp))
                            Spacer(Modifier.width(12.dp))
                            Column(Modifier.weight(1f)) {
                                Text("No registered devices", style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.SemiBold)
                                Text("Register a phone to enable owner recovery.", style = MaterialTheme.typography.bodySmall, color = colors.onSurfaceVariant)
                            }
                            TextButton(onClick = onDevices) { Text("Add") }
                        }
                    }
                } else {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Text("Your registered devices", Modifier.weight(1f), style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.SemiBold)
                        IconButton(onClick = vm::loadDevices, modifier = Modifier.size(40.dp)) {
                            Icon(Icons.Default.Refresh, contentDescription = "Refresh devices", tint = colors.onSurfaceVariant)
                        }
                    }
                    state.devices.take(4).forEach { device ->
                        Surface(onClick = onDevices, shape = RoundedCornerShape(16.dp), color = colors.surfaceContainer) {
                            Row(Modifier.fillMaxWidth().padding(14.dp), verticalAlignment = Alignment.CenterVertically) {
                                Icon(Icons.Default.PhoneAndroid, null, tint = colors.primary, modifier = Modifier.size(28.dp))
                                Spacer(Modifier.width(12.dp))
                                Column(Modifier.weight(1f)) {
                                    Text(device.label, style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.SemiBold)
                                    Text(device.platform, style = MaterialTheme.typography.bodySmall, color = colors.onSurfaceVariant)
                                }
                                if (device.id == state.selectedDeviceId) Icon(Icons.Default.Check, contentDescription = "Selected device", tint = colors.primary)
                            }
                        }
                    }
                }
                if (state.locationSessionRunning && state.locationSessionMode == ai.traceback.android.core.location.LocationSessionMode.LOCAL) {
                    Text("On-device location only; it stays in app memory and is not uploaded.", style = MaterialTheme.typography.bodySmall, color = colors.onSurfaceVariant)
                }
                TextButton(onClick = { showInfo = true }, modifier = Modifier.align(Alignment.End)) { Text("About location") }
            }
        }
    }
    if (showInfo) AlertDialog(
        onDismissRequest = { showInfo = false }, title = { Text("About your location") },
        text = { Text("When Home opens and location permission is allowed, TraceBack starts a visible Android location service automatically. It can continue to collect while you switch apps or lock the screen, with an ongoing notification and Stop action. Android and phone battery controls may delay or pause updates. On-device mode keeps up to 100 recent fixes in app memory for this session only; it does not write them to disk, queue them, or upload them. Cloud recovery is separate and requires a registered installation, verified owner, consent and supported background access. The blue dot is the observed position and the circle shows its accuracy. Map tiles need internet and reveal the viewed area to the tile provider.") },
        confirmButton = { TextButton(onClick = { showInfo = false }) { Text("Got it") } }
    )
}

private fun requestSessionNotification(
    context: android.content.Context,
    pending: androidx.compose.runtime.MutableState<Boolean>,
    launcher: androidx.activity.compose.ManagedActivityResultLauncher<String, Boolean>,
    vm: MainViewModel,
    userInitiated: Boolean = false
) {
    if (android.os.Build.VERSION.SDK_INT >= 33 && ContextCompat.checkSelfPermission(context, Manifest.permission.POST_NOTIFICATIONS) != android.content.pm.PackageManager.PERMISSION_GRANTED) {
        val firstAutomaticPrompt = vm.markNotificationPermissionPromptedIfFirst()
        if (userInitiated || firstAutomaticPrompt) {
            pending.value = true
            launcher.launch(Manifest.permission.POST_NOTIFICATIONS)
        } else vm.showLocationSessionError("Allow notifications in app settings so Android can show the active location session and its Stop control.")
    } else vm.resumeAutomaticLocationUpdatesIfAllowed()
}

private fun hasGrantedLocationPermission(context: android.content.Context): Boolean =
    ContextCompat.checkSelfPermission(context, Manifest.permission.ACCESS_FINE_LOCATION) == android.content.pm.PackageManager.PERMISSION_GRANTED ||
        ContextCompat.checkSelfPermission(context, Manifest.permission.ACCESS_COARSE_LOCATION) == android.content.pm.PackageManager.PERMISSION_GRANTED

private fun displayTime(timestamp: String): String = runCatching {
    val parser = SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss", Locale.US).apply { timeZone = TimeZone.getTimeZone("UTC") }
    val time = parser.parse(timestamp.take(19)) ?: return timestamp
    SimpleDateFormat("d MMM, HH:mm", Locale.getDefault()).format(time)
}.getOrDefault(timestamp)

@Composable
fun SettingsLink(label: String, supportingText: String? = null, onClick: () -> Unit) {
    Surface(onClick = onClick, shape = RoundedCornerShape(14.dp), color = MaterialTheme.colorScheme.surfaceContainer) {
        Row(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 12.dp), verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(3.dp)) {
                Text(label, style = MaterialTheme.typography.bodyLarge)
                supportingText?.let { Text(it, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant, maxLines = 2) }
            }
            Icon(Icons.AutoMirrored.Filled.KeyboardArrowRight, null, tint = MaterialTheme.colorScheme.onSurfaceVariant)
        }
    }
}
