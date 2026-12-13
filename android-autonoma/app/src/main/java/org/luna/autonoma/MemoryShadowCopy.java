package org.luna.autonoma;

import android.content.ContentValues;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import java.io.File;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.security.GeneralSecurityException;
import java.util.Arrays;
import java.util.UUID;
import java.util.concurrent.CancellationException;
import java.util.function.BooleanSupplier;
import javax.crypto.SecretKey;

/**
 * Stages a copy of the complete v1 turns table into a separate private SQLite file.
 * The caller must stop all legacy writes during this rehearsal. Run off the UI thread.
 * This class does not activate the copy, delete anything, or manage production keys.
 */
final class MemoryShadowCopy {
    static final String TABLE = "shadow_turns";
    private MemoryShadowCopy() {}

    static long stage(SQLiteDatabase legacy, SQLiteDatabase destination, UUID store, SecretKey key,
                      BooleanSupplier cancelled) throws IOException, GeneralSecurityException {
        if (legacy == null || destination == null || store == null || key == null || cancelled == null
                || !legacy.isOpen() || !destination.isOpen() || !legacy.isReadOnly()
                || destination.isReadOnly() || destination.inTransaction()) {
            throw new IOException("La copia requiere dos bases privadas distintas");
        }
        File from = new File(legacy.getPath()), to = new File(destination.getPath());
        if (!from.isAbsolute() || !to.isAbsolute() || !from.isFile() || !to.isFile()
                || Files.isSameFile(from.toPath(), to.toPath()))
            throw new IOException("La copia requiere dos archivos privados distintos");
        if (legacy.getVersion() != 1) throw new IOException("Versión de historial no reconocida");
        requireNotCancelled(cancelled);
        destination.beginTransaction();
        try {
            // Refuse to stage over any existing user table; do not make room by deleting one.
            try (Cursor tables = destination.rawQuery("SELECT name FROM sqlite_master WHERE "
                    + "type IN ('table','view','trigger','index') AND name NOT GLOB 'sqlite_*' "
                    + "AND name <> 'android_metadata'", null)) {
                if (tables.moveToFirst()) throw new IOException("El destino no está vacío");
            }
            destination.execSQL("CREATE TABLE " + TABLE + " (id INTEGER PRIMARY KEY, "
                    + "uid TEXT NOT NULL UNIQUE, prompt BLOB NOT NULL, reply BLOB NOT NULL)");
            long count = 0;
            try (Cursor turns = legacy.rawQuery("SELECT id, uid, prompt, reply FROM turns ORDER BY id", null)) {
                while (turns.moveToNext()) {
                    requireNotCancelled(cancelled);
                    if (turns.getType(0) != Cursor.FIELD_TYPE_INTEGER)
                        throw new IOException("Orden del historial inválido");
                    long id = turns.getLong(0);
                    String rawId = turns.getString(1);
                    UUID uid = checkedUuid(rawId);
                    byte[] prompt = null, reply = null;
                    try {
                        prompt = checkedText(turns, 2);
                        reply = checkedText(turns, 3);
                        ContentValues row = new ContentValues(4);
                        row.put("id", id);
                        row.put("uid", rawId);
                        row.put("prompt", MemoryEnvelope.seal(key, store, uid, MemoryEnvelope.Field.PROMPT, prompt));
                        row.put("reply", MemoryEnvelope.seal(key, store, uid, MemoryEnvelope.Field.REPLY, reply));
                        destination.insertOrThrow(TABLE, null, row);
                        verifyInserted(destination, store, key, id, uid, prompt, reply);
                        count++;
                    } finally {
                        if (prompt != null) Arrays.fill(prompt, (byte) 0);
                        if (reply != null) Arrays.fill(reply, (byte) 0);
                    }
                }
            }
            requireNotCancelled(cancelled);
            MemorySnapshotIntegrity.seal(destination, store, key, count, cancelled);
            requireNotCancelled(cancelled);
            destination.setTransactionSuccessful();
            return count;
        } finally {
            destination.endTransaction();
        }
    }

    private static UUID checkedUuid(String text) throws IOException {
        try {
            if (text == null || text.length() != 36) throw new IllegalArgumentException();
            UUID uid = UUID.fromString(text);
            if (!uid.toString().equals(text)) throw new IllegalArgumentException();
            return uid;
        } catch (IllegalArgumentException ex) {
            throw new IOException("Identidad de turno inválida");
        }
    }

    private static byte[] checkedText(Cursor row, int col) throws IOException {
        if (row.getType(col) != Cursor.FIELD_TYPE_STRING) throw new IOException("Turno no textual");
        String text = row.getString(col);
        if (text.trim().isEmpty() || text.length() > MemoryEnvelope.MAX_BYTES)
            throw new IOException("Turno fuera del límite local");
        byte[] bytes = text.getBytes(StandardCharsets.UTF_8);
        if (bytes.length > MemoryEnvelope.MAX_BYTES || !text.equals(new String(bytes, StandardCharsets.UTF_8))) {
            Arrays.fill(bytes, (byte) 0);
            throw new IOException("Turno fuera del límite de bytes o con texto no válido");
        }
        return bytes;
    }

    private static void verifyInserted(SQLiteDatabase db, UUID store, SecretKey key, long id,
                                       UUID uid, byte[] prompt, byte[] reply)
            throws IOException, GeneralSecurityException {
        try (Cursor row = db.rawQuery("SELECT uid,prompt,reply FROM " + TABLE + " WHERE id=?",
                new String[]{Long.toString(id)})) {
            if (!row.moveToFirst() || !uid.toString().equals(row.getString(0))
                    || row.getType(1) != Cursor.FIELD_TYPE_BLOB || row.getType(2) != Cursor.FIELD_TYPE_BLOB)
                throw new IOException("No se pudo verificar el turno cifrado");
            byte[] p = null, r = null;
            try {
                p = MemoryEnvelope.open(key, store, uid, MemoryEnvelope.Field.PROMPT, row.getBlob(1));
                r = MemoryEnvelope.open(key, store, uid, MemoryEnvelope.Field.REPLY, row.getBlob(2));
                if (!Arrays.equals(prompt, p) || !Arrays.equals(reply, r))
                    throw new IOException("El turno cifrado no coincide con el original");
            } finally {
                if (p != null) Arrays.fill(p, (byte) 0);
                if (r != null) Arrays.fill(r, (byte) 0);
            }
        }
    }

    private static void requireNotCancelled(BooleanSupplier cancelled) {
        if (cancelled.getAsBoolean()) throw new CancellationException("Se canceló la copia cifrada");
    }
}
