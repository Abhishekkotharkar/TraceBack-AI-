package ai.traceback.android

import android.app.Application
import ai.traceback.android.core.network.ApiClient
import ai.traceback.android.core.security.SecureStore
import ai.traceback.android.core.storage.OfflineEventQueue
import ai.traceback.android.core.network.RemoteCommandNotifications

class TraceBackApplication : Application() {
    lateinit var secureStore: SecureStore; private set
    lateinit var api: ApiClient; private set
    lateinit var eventQueue: OfflineEventQueue; private set
    override fun onCreate() {
        super.onCreate()
        secureStore = SecureStore(this)
        RemoteCommandNotifications.createChannel(this)
        api = ApiClient(secureStore)
        eventQueue = OfflineEventQueue(this, secureStore)
    }
}
