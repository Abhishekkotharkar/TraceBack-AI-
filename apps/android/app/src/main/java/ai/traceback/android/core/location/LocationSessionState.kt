package ai.traceback.android.core.location

import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update

enum class LocationSessionMode { LOCAL, CLOUD }

data class LocationSessionSnapshot(
    val starting: Boolean = false,
    val running: Boolean = false,
    val mode: LocationSessionMode? = null,
    val observation: LocationEvidence? = null,
    val recentObservations: List<LocationEvidence> = emptyList(),
    val error: String? = null,
    val requestedIntervalMillis: Long = 60_000L,
    /** Queue insertion time is not a server acknowledgement. */
    val queuedAt: Long? = null
)

/** Process-memory state only. Local observations never enter preferences, SQLite, or the API. */
object LocationSessionState {
    private const val MAX_RECENT_OBSERVATIONS = 100
    private val mutable = MutableStateFlow(LocationSessionSnapshot())
    val state: StateFlow<LocationSessionSnapshot> = mutable.asStateFlow()

    fun starting(mode: LocationSessionMode) {
        val current = mutable.value
        if ((current.starting || current.running) && current.mode == mode) return
        val sameMode = current.mode == mode
        mutable.value = current.copy(
            starting = true, running = false, mode = mode, error = null, queuedAt = null,
            observation = if (sameMode) current.observation else null,
            recentObservations = if (sameMode) current.recentObservations else emptyList()
        )
    }
    /** Used when Android rejects startForegroundService before this service can receive the intent. */
    fun startFailed(message: String) { stopped(message) }
    internal fun running(intervalMillis: Long) {
        mutable.update { it.copy(starting = false, running = true, error = null, requestedIntervalMillis = intervalMillis) }
    }
    internal fun observe(fix: LocationEvidence) {
        mutable.update { current ->
            val nextHistory = if (current.recentObservations.lastOrNull()?.observedAt == fix.observedAt) current.recentObservations
            else (current.recentObservations + fix).takeLast(MAX_RECENT_OBSERVATIONS)
            current.copy(observation = fix, recentObservations = nextHistory, error = null)
        }
    }
    internal fun queued(at: Long) { mutable.update { it.copy(queuedAt = at) } }
    internal fun warning(message: String?) { mutable.update { it.copy(error = message) } }
    fun authorizationRevoked(message: String) {
        mutable.update { current ->
            if (current.mode != LocationSessionMode.CLOUD) current
            else current.copy(
                starting = false, running = false, mode = null,
                observation = null, recentObservations = emptyList(), queuedAt = null, error = message
            )
        }
    }
    internal fun stopped(error: String? = null) {
        mutable.update { it.copy(starting = false, running = false, error = error ?: it.error) }
    }
}
