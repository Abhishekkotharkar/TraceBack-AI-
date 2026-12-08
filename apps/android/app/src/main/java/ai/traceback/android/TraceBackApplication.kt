package ai.traceback.android

import android.app.Application
import ai.traceback.android.core.network.ApiClient
import ai.traceback.android.core.security.SecureStore
import ai.traceback.android.core.storage.OfflineEventQueue

class TraceBackApplication : Application() {
    lateinit var secureStore: SecureStore; private set
    lateinit var api: ApiClient; private set
    lateinit var eventQueue: OfflineEventQueue; private set
    override fun onCreate() {
        super.onCreate()
        secureStore = SecureStore(this)
        api = ApiClient(secureStore)
        eventQueue = OfflineEventQueue(this, secureStore)
    }
}
