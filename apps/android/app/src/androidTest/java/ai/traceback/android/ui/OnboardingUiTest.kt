package ai.traceback.android.ui

import android.content.Intent
import androidx.test.core.app.ActivityScenario
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import androidx.test.uiautomator.By
import androidx.test.uiautomator.Direction
import androidx.test.uiautomator.UiDevice
import androidx.test.uiautomator.Until
import ai.traceback.android.MainActivity
import ai.traceback.android.TraceBackApplication
import org.junit.Test
import org.junit.runner.RunWith
import org.junit.Assert.assertTrue
import java.util.UUID

@RunWith(AndroidJUnit4::class)
class OnboardingUiTest {
    @Test fun registerAndLoginWithoutOtpAgainstDevelopmentApi() {
        val context = InstrumentationRegistry.getInstrumentation().targetContext
        val app = context.applicationContext as TraceBackApplication
        val savedAccess = app.secureStore.accessToken()
        val savedRefresh = app.secureStore.refreshToken()
        val savedUserId = app.secureStore.userId()
        app.secureStore.clearSession()
        val device = UiDevice.getInstance(InstrumentationRegistry.getInstrumentation())
        val email = "android-registration-${UUID.randomUUID()}@example.invalid"
        val password = UUID.randomUUID().toString()
        val intent = Intent(context, MainActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TASK)
        fun loginScreen() {
            assertTrue(device.wait(Until.hasObject(By.text("Continue")), 10_000))
            device.findObject(By.text("Continue")).click()
            assertTrue(device.wait(Until.hasObject(By.text("Log in")), 5_000))
        }
        fun clickAction(label: String) {
            repeat(5) {
                if (device.hasObject(By.text(label))) { device.findObject(By.text(label)).click(); return }
                device.findObject(By.scrollable(true))?.scroll(Direction.DOWN, 0.7f)
            }
            throw AssertionError("Missing action: $label")
        }
        try {
            ActivityScenario.launch<MainActivity>(intent).use {
                loginScreen()
                clickAction("Create a new account")
                assertTrue(device.wait(Until.hasObject(By.text("Full name")), 5_000))
                val fields = device.findObjects(By.clazz("android.widget.EditText"))
                assertTrue("Expected five registration fields", fields.size == 5)
                fields[0].text = "Android UI Test"
                fields[1].text = "+15555550124"
                fields[2].text = email
                fields[3].text = password
                fields[4].text = password
                clickAction("Register")
                assertTrue("Real registration did not reach dashboard", device.wait(Until.hasObject(By.text("Protection status")), 25_000))
                assertTrue("Server session was not saved", app.secureStore.accessToken() != null)
            }
            app.secureStore.clearSession()
            ActivityScenario.launch<MainActivity>(intent).use {
                loginScreen()
                val fields = device.findObjects(By.clazz("android.widget.EditText"))
                assertTrue(fields.size == 2)
                fields[0].text = email
                fields[1].text = password
                clickAction("Log in")
                assertTrue("Password login did not reach dashboard", device.wait(Until.hasObject(By.text("Protection status")), 25_000))
            }
        } finally {
            app.secureStore.clearSession()
            if (savedAccess != null && savedRefresh != null && savedUserId != null) {
                app.secureStore.saveSession(savedAccess, savedRefresh, savedUserId)
            }
        }
    }
}
