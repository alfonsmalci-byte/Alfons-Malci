package org.luna.control
import android.content.ContentValues
import android.content.Context
import android.database.DatabaseErrorHandler
import android.database.sqlite.SQLiteDatabase
import android.database.sqlite.SQLiteException
import android.database.sqlite.SQLiteOpenHelper
import kotlinx.coroutines.flow.MutableStateFlow

internal class Store(context: Context) {
    companion object {
        val changed = MutableStateFlow(0L)
        @Volatile private var instance: Helper? = null
        private fun db(ctx: Context): Helper = instance ?: synchronized(this) {
            instance ?: Helper(ctx.applicationContext).also { instance = it }
        }
        private fun bump() { changed.value = changed.value + 1L }
    }
    private val db = db(context)
    private class Helper(ctx: Context) : SQLiteOpenHelper(ctx,"control_evidence.sqlite",null,1,
        DatabaseErrorHandler { throw SQLiteException("Los datos locales se conservaron.") }) {
        override fun onCreate(db: SQLiteDatabase) {
            db.execSQL("CREATE TABLE events(id TEXT PRIMARY KEY, source TEXT NOT NULL, moment INTEGER NOT NULL, kind TEXT NOT NULL, title TEXT NOT NULL, detail TEXT NOT NULL)")
            db.execSQL("CREATE INDEX moments ON events(moment DESC)")
            db.execSQL("CREATE TABLE sources(name TEXT PRIMARY KEY, checked INTEGER NOT NULL, success INTEGER NOT NULL, status TEXT NOT NULL, detail TEXT NOT NULL)")
            db.execSQL("CREATE TABLE tasks(id TEXT PRIMARY KEY, title TEXT NOT NULL, state TEXT NOT NULL)")
        }
        override fun onUpgrade(db: SQLiteDatabase, oldVersion: Int, newVersion: Int) { error("Migración no disponible.") }
    }
    fun states(): List<SourceState> = db.readableDatabase.rawQuery("SELECT * FROM sources ORDER BY name", null).use { rows ->
        buildList { while (rows.moveToNext()) add(SourceState(rows.getString(0), rows.getLong(1), rows.getLong(2),
            rows.getString(3), rows.getString(4))) }
    }
    private fun previousKind(id: String): String? =
        db.readableDatabase.rawQuery("SELECT kind FROM events WHERE id=?",arrayOf(id))
            .use { if (it.moveToFirst()) it.getString(0) else null }
    fun events(limit: Int, kind: String = ""): List<Event> {
        val n = limit.coerceIn(100, 10_000).toString()
        val qry = if (kind == "alerts") "SELECT * FROM events WHERE kind IN ('error','release','notification','update') ORDER BY moment DESC,id DESC LIMIT ?"
            else "SELECT * FROM events ORDER BY moment DESC,id DESC LIMIT ?"
        return db.readableDatabase.rawQuery(qry,arrayOf(n)).use { rows ->
            buildList { while (rows.moveToNext()) add(Event(rows.getString(0), rows.getString(1),
                rows.getLong(2), rows.getString(3), rows.getString(4), rows.getString(5))) }
        }
    }
    fun tasks(): List<Task> = db.readableDatabase.rawQuery("SELECT * FROM tasks ORDER BY id='issue-3' DESC,title",null).use { rows ->
        buildList { while (rows.moveToNext()) add(Task(rows.getString(0),rows.getString(1),rows.getString(2))) }
    }
    private fun state(name: String, checked: Long, success: Long, status: String, detail: String) {
        val values = ContentValues().apply {
            put("name",name);put("checked",checked);put("success",success);put("status",status);put("detail",clean(detail,240))
        }
        check(db.writableDatabase.insertWithOnConflict("sources", null, values, SQLiteDatabase.CONFLICT_REPLACE) != -1L)
    }
    fun save(name: String, evidence: Evidence): List<Event> {
        val driver = db.writableDatabase
        val now = System.currentTimeMillis()
        val initial = (states().firstOrNull { it.name == name }?.success ?: 0L) == 0L
        val added = arrayListOf<Event>()
        driver.beginTransaction()
        try {
            evidence.events.forEach { e ->
                val key = e.source + ":" + e.key
                val isNew = previousKind(key) != e.kind
                val values = ContentValues().apply {
                    put("id",key);put("source",e.source);put("moment",e.at);put("kind",e.kind)
                    put("title",clean(e.title,180));put("detail",clean(e.detail,300))
                }
                check(driver.insertWithOnConflict("events",null,values,SQLiteDatabase.CONFLICT_REPLACE) != -1L)
                if (isNew && !initial) added.add(e)
            }
            evidence.tasks?.let { tasks ->
                driver.delete("tasks", null, null)
                tasks.forEach { t ->
                    val values = ContentValues().apply { put("id",t.key);put("title",t.title);put("state",t.state) }
                    driver.insertOrThrow("tasks",null,values)
                }
            }
            state(name,now,now,"Consultado",evidence.events.size.toString() + " registros en esta consulta.")
            driver.setTransactionSuccessful()
        } finally { driver.endTransaction() }
        bump()
        return added
    }
    fun fail(name: String, detail: String): Boolean {
        val previous = states().firstOrNull { it.name == name }
        state(name,System.currentTimeMillis(),previous?.success ?: 0L,"No disponible",detail)
        bump()
        return previous?.status != "No disponible" || previous?.detail != detail
    }
}
