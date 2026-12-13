package org.luna.installer

import android.content.ContentProvider
import android.content.ContentValues
import android.content.Context
import android.database.Cursor
import android.database.MatrixCursor
import android.database.sqlite.SQLiteException
import android.net.Uri
import android.os.Binder
import android.os.Bundle
import android.os.CancellationSignal

/** Signature-pinned bridge for the standalone Control app; never a general history API. */
class ControlHistoryProvider : ContentProvider() {
    private companion object {
        const val EVENTS_URI = "content://org.luna.installer.controlhistory/events"
        val COLUMNS = arrayOf("id", "occurred_at", "kind", "title", "detail")
    }

    override fun onCreate(): Boolean = true

    private fun authorize(uri: Uri): Context {
        val own = context ?: throw SecurityException("Proveedor no disponible.")
        if (uri.toString() != EVENTS_URI || callingPackage != CONTROL_PACKAGE)
            throw SecurityException("Acceso al historial no autorizado.")
        val caller = ReleaseFiles.installed(own, CONTROL_PACKAGE)
            ?: throw SecurityException("Acceso al historial no autorizado.")
        val uid = Binder.getCallingUid()
        if (caller.applicationInfo?.uid != uid || ReleaseFiles.cert(caller) != CONTROL_CERT)
            throw SecurityException("Acceso al historial no autorizado.")
        return own
    }

    override fun getType(uri: Uri): String {
        authorize(uri)
        return "vnd.android.cursor.dir/vnd.org.luna.installer.control-event"
    }

    override fun query(uri: Uri, projection: Array<out String>?, selection: String?,
                       selectionArgs: Array<out String>?, sortOrder: String?): Cursor =
        query(uri, projection, selection, selectionArgs, sortOrder, null)

    override fun query(uri: Uri, projection: Array<out String>?, selection: String?,
                       selectionArgs: Array<out String>?, sortOrder: String?,
                       cancellationSignal: CancellationSignal?): Cursor {
        val own = authorize(uri)
        if (projection != null || selection != null || selectionArgs != null || sortOrder != null)
            throw IllegalArgumentException("La consulta del historial no admite parámetros.")
        cancellationSignal?.throwIfCanceled()
        // Restore identity even on failure. The caller has already been checked
        // using Binder UID, Android package identity and the pinned certificate.
        val identity = Binder.clearCallingIdentity()
        val rows = try {
            if (own.getDatabasePath("installer_history.sqlite").isFile) History(own).controlEvents() else emptyList()
        } catch (_: SQLiteException) {
            throw IllegalStateException("El historial local no está disponible.")
        } finally {
            Binder.restoreCallingIdentity(identity)
        }
        cancellationSignal?.throwIfCanceled()
        return MatrixCursor(COLUMNS, rows.size).apply {
            rows.forEach { row -> addRow(arrayOf(row.id, row.at, row.kind, row.title, row.detail)) }
        }
    }

    override fun query(uri: Uri, projection: Array<out String>?, queryArgs: Bundle?,
                       cancellationSignal: CancellationSignal?): Cursor {
        authorize(uri)
        if (queryArgs != null && !queryArgs.isEmpty)
            throw IllegalArgumentException("La consulta del historial no admite parámetros.")
        return query(uri, projection, null, null, null, cancellationSignal)
    }

    override fun insert(uri: Uri, values: ContentValues?): Uri? = readOnly()
    override fun update(uri: Uri, values: ContentValues?, selection: String?, selectionArgs: Array<out String>?): Int = readOnly()
    override fun delete(uri: Uri, selection: String?, selectionArgs: Array<out String>?): Int = readOnly()
    override fun call(method: String, arg: String?, extras: Bundle?): Bundle? = readOnly()
    private fun readOnly(): Nothing = throw SecurityException("Proveedor de solo lectura.")
}
