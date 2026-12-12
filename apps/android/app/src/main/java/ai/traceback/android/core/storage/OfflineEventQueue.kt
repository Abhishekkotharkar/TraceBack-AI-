package ai.traceback.android.core.storage

import android.content.ContentValues
import android.content.Context
import android.database.sqlite.SQLiteDatabase
import android.database.sqlite.SQLiteOpenHelper
import ai.traceback.android.core.security.SecureStore
import org.json.JSONObject
import java.util.UUID

data class QueuedLocation(val eventId: String, val payload: JSONObject, val state: String, val createdAt: Long)

/** SQLite stores only opaque IDs and authenticated ciphertext; coordinates never enter plaintext columns. */
class OfflineEventQueue(context: Context, private val secureStore: SecureStore) : SQLiteOpenHelper(context, "traceback_offline.db", null, 1) {
    override fun onCreate(db: SQLiteDatabase) {
        db.execSQL("CREATE TABLE location_events(event_id TEXT PRIMARY KEY NOT NULL, ciphertext TEXT NOT NULL, state TEXT NOT NULL, created_at INTEGER NOT NULL)")
        db.execSQL("CREATE INDEX location_events_state_created ON location_events(state, created_at)")
    }
    override fun onUpgrade(db: SQLiteDatabase, oldVersion: Int, newVersion: Int) = Unit

    @Synchronized fun enqueueLocation(deviceId: String, report: JSONObject, observedAt: Long): String {
        val id = report.optString("event_id").takeIf(String::isNotBlank) ?: UUID.randomUUID().toString()
        val payload = JSONObject(report.toString()).put("device_id", deviceId)
        val encrypted = secureStore.encryptPayload(payload.toString())
        writableDatabase.insertOrThrow("location_events", null, ContentValues().apply {
            put("event_id", id); put("ciphertext", encrypted); put("state", "pending"); put("created_at", observedAt)
        })
        return id
    }

    @Synchronized fun pending(limit: Int = 100): List<QueuedLocation> {
        val result = mutableListOf<QueuedLocation>()
        readableDatabase.rawQuery("SELECT event_id,ciphertext,state,created_at FROM location_events WHERE state='pending' ORDER BY created_at LIMIT ?", arrayOf(limit.toString())).use { c ->
            while (c.moveToNext()) {
                val clear = secureStore.decryptPayload(c.getString(1))
                result += QueuedLocation(c.getString(0), JSONObject(clear), c.getString(2), c.getLong(3))
            }
        }
        return result
    }
    @Synchronized fun mark(eventId: String, state: String) { writableDatabase.update("location_events", ContentValues().apply { put("state", state) }, "event_id=?", arrayOf(eventId)) }
    @Synchronized fun remove(eventId: String) { writableDatabase.delete("location_events", "event_id=?", arrayOf(eventId)) }
    @Synchronized fun purgeLocations() { writableDatabase.delete("location_events", null, null) }
    fun counts(): Map<String, Int> {
        val counts = mutableMapOf<String, Int>()
        readableDatabase.rawQuery("SELECT state,COUNT(*) FROM location_events GROUP BY state", null).use { c -> while (c.moveToNext()) counts[c.getString(0)] = c.getInt(1) }
        return counts
    }
}
