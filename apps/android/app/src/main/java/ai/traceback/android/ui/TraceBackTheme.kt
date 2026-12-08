package ai.traceback.android.ui

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.SideEffect
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalView
import androidx.core.view.WindowCompat
import android.app.Activity

private val Navy = Color(0xFF102A43)
private val Blue = Color(0xFF1769AA)
private val Teal = Color(0xFF0F8B8D)
private val Mist = Color(0xFFF4F7FA)
private val Dark = darkColorScheme(primary = Color(0xFF70D5D2), secondary = Color(0xFF8CC7F0), onPrimary = Color(0xFF062D32), primaryContainer = Color(0xFF163F45), onPrimaryContainer = Color(0xFFB3EFED), secondaryContainer = Color(0xFF203642), onSecondaryContainer = Color(0xFFBBDCEC), surface = Color(0xFF111C28), onSurface = Color(0xFFE8EEF4), surfaceVariant = Color(0xFF253341), onSurfaceVariant = Color(0xFFBAC8D4), surfaceContainer = Color(0xFF1B2936), surfaceContainerHigh = Color(0xFF253341), background = Color(0xFF0B121A))
private val Light = lightColorScheme(primary = Teal, secondary = Blue, background = Mist, surface = Color.White, onPrimary = Color.White, onSurface = Navy, primaryContainer = Color(0xFFD6F1EE), onPrimaryContainer = Color(0xFF123D40), secondaryContainer = Color(0xFFE2EEF8), onSecondaryContainer = Navy, surfaceContainer = Color(0xFFEDF3F8), onSurfaceVariant = Color(0xFF526778))

@Composable
fun TraceBackTheme(content: @Composable () -> Unit) {
    val darkTheme = isSystemInDarkTheme()
    val view = LocalView.current
    if (!view.isInEditMode) {
        SideEffect {
            (view.context as? Activity)?.window?.let { window ->
                WindowCompat.getInsetsController(window, view).apply {
                    isAppearanceLightStatusBars = !darkTheme
                    isAppearanceLightNavigationBars = !darkTheme
                }
            }
        }
    }
    MaterialTheme(colorScheme = if (darkTheme) Dark else Light, content = content)
}
