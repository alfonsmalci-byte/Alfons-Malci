package org.luna.installer

import android.content.ContentValues
import android.content.Context
import android.database.DatabaseErrorHandler
import android.database.sqlite.SQLiteDatabase
import android.database.sqlite.SQLiteException
import android.database.sqlite.SQLiteOpenHelper
import kotlinx.coroutines.flow.MutableStateFlow

internal data class Entry(val id: Long, val time: Long, val pkg: String, val code: Long, val version: String,
                          val source: String, val status: String, val details: String, val session: Int,
                          val token: String, val signer: String, val update: Boolean)
internal class History(context: Context) {
    companion object {
        val changed = MutableStateFlow(0L)
        @Volatile private var dbHelper: Db? = null
        private fun db(ctx: Context): Db = dbHelper ?: synchronized(this) {
            dbHelper ?: Db(ctx.applicationContext).also { dbHelper = it }
        }
        private fun bump() { changed.value = changed.value + 1 }
    }
    private val db = db(context)
    private class Db(context: Context) : SQLiteOpenHelper(context, "installer_history.sqlite", null, 1,
        DatabaseErrorHandler { throw SQLiteException("Historia local dañada. Se conservó el archivo.") }) {
        override fun onCreate(db: SQLiteDatabase) {
            db.execSQL("CREATE TABLE events(_id INTEGER PRIMARY KEY, ts INTEGER NOT NULL, pkg TEXT NOT NULL, code INTEGER NOT NULL, ver TEXT NOT NULL, src TEXT NOT NULL, state TEXT NOT NULL, msg TEXT NOT NULL, sid INTEGER NOT NULL, token TEXT NOT NULL, cert TEXT NOT NULL, upd INTEGER NOT NULL)")
            db.execSQL("CREATE INDEX event_session ON events(sid, token)")
        }
        override fun onUpgrade(db: SQLiteDatabase, oldVersion: Int, newVersion: Int) {
            error("Se requiere una migración no destructiva.")
        }
    }
    fun add(pkg: String = "", code: Long = 0, version: String = "", source: String,
            status: String, details: String = "", session: Int = -1, token: String = "",
            signer: String = "", update: Boolean = false): Long {
        val values = ContentValues().apply {
            put("ts", System.currentTimeMillis()); put("pkg", pkg); put("code", code)
            put("ver", version); put("src", source); put("state", status); put("msg", details.take(240))
            put("sid", session); put("token", token); put("cert", signer); put("upd", if (update) 1 else 0)
        }
        return db.writableDatabase.insertOrThrow("events", null, values).also { bump() }
    }
    fun update(id: Long, status: String, details: String) {
        val values = ContentValues().apply { put("state", status); put("msg", details.take(240)) }
        db.writableDatabase.update("events", values, "_id=?", arrayOf(id.toString()))
        bump()
    }
    fun finalizeActive(id: Long, status: String, details: String): Boolean {
        val values = ContentValues().apply { put("state", status); put("msg", details.take(240)) }
        val changed = db.writableDatabase.update("events", values,
            "_id=? AND state IN ('Instalando','Confirmación pendiente')", arrayOf(id.toString())) == 1
        if (changed) bump()
        return changed
    }
    // Do not load details, sources, tokens or paths for a cross-app snapshot.
    fun controlEvents(): List<ControlEvent> = db.readableDatabase.rawQuery(
        "SELECT _id, ts, pkg, state FROM events ORDER BY _id DESC LIMIT 200", emptyArray<String>()
    ).use { cursor ->
        buildList {
            while (cursor.moveToNext()) add(ControlHistoryRedaction.event(
                cursor.getLong(0), cursor.getLong(1), cursor.getString(2), cursor.getString(3)
            ))
        }
    }
    fun all(): List<Entry> = read("SELECT * FROM events ORDER BY _id DESC", emptyArray())
    fun find(session: Int, token: String): Entry? = read(
        "SELECT * FROM events WHERE sid=? AND token=? ORDER BY _id DESC LIMIT 1", arrayOf(session.toString(), token)).firstOrNull()
    fun active(): List<Entry> = read("SELECT * FROM events WHERE state IN ('Instalando','Confirmación pendiente') AND sid>=0 ORDER BY _id DESC",
        emptyArray())
    fun highestSuccessful(pkg: String): Long = db.readableDatabase.rawQuery(
        "SELECT MAX(code) FROM events WHERE pkg=? AND state IN ('Instalado','Actualizado')", arrayOf(pkg)).use {
        if (it.moveToFirst()) it.getLong(0) else 0L
    }
    fun notified(pkg: String, code: Long): Boolean = db.readableDatabase.rawQuery(
        "SELECT 1 FROM events WHERE src='Canal oficial' AND state='Actualización disponible' AND pkg=? AND code=? LIMIT 1",
        arrayOf(pkg, code.toString())).use { it.moveToFirst() }
    fun interruptDownloads() {
        val fields = ContentValues().apply {
            put("state", "Descarga interrumpida")
            put("msg", "La aplicación se cerró durante la descarga. Vuelve a elegir el paquete.")
        }
        if (db.writableDatabase.update("events", fields, "src='Catálogo oficial' AND state='Descargando'", null) > 0) bump()
    }
    private fun read(sql: String, args: Array<String>): List<Entry> = db.readableDatabase.rawQuery(sql, args).use { c ->
        buildList {
            while (c.moveToNext()) add(Entry(c.getLong(0), c.getLong(1), c.getString(2), c.getLong(3),
                c.getString(4), c.getString(5), c.getString(6), c.getString(7), c.getInt(8),
                c.getString(9), c.getString(10), c.getInt(11) != 0))
        }
    }
}
