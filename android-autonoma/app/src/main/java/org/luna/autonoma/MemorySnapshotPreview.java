package org.luna.autonoma;

import android.content.Context;
import android.content.SharedPreferences;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import java.io.File;
import java.io.IOException;
import java.security.GeneralSecurityException;
import java.util.Arrays;
import java.util.UUID;
import javax.crypto.SecretKey;

/**
 * An explicitly requested, device-only rehearsal snapshot. It never replaces the live history.
 * Call on the same worker that serializes LocalStore writes.
 */
final class MemorySnapshotPreview {
    private static final String STORE_ID = "reserved_store_uuid";
    private MemorySnapshotPreview() {}

    static synchronized long prepare(Context app) throws IOException, GeneralSecurityException {
        File legacy = app.getDatabasePath("luna-local.db");
        File dir = new File(app.getNoBackupFilesDir(), "memory-snapshot-v1");
        File copy = new File(dir, "snapshot.db");
        SharedPreferences state = app.getSharedPreferences("memory_snapshot_preview_v1", Context.MODE_PRIVATE);
        String rawId = state.getString(STORE_ID, null);
        UUID id = rawId == null ? null : checkedId(rawId);
        boolean committed = state.getBoolean("snapshot_committed", false);

        if (copy.exists()) {
            if (id == null) throw new IOException("Ya existe una copia sin identificador");
            // A completed copy must be verifiable without even opening the live history.
            SecretKey key = MemoryDeviceKey.openExisting(id);
            try (SQLiteDatabase existing = SQLitePreservation.openReadOnly(copy)) {
                if (hasSnapshot(existing)) {
                    long count = verifyFields(existing, id, key);
                    if (!committed) commitMarker(state);
                    return count;
                }
            }
            if (committed) throw new IOException("La copia terminada ya no contiene su tabla");
        } else {
            if (committed) throw new IOException("No está disponible la copia terminada");
            if (dir.exists()) {
                String[] entries = dir.list();
                if (entries == null || entries.length != 0)
                    throw new IOException("La carpeta contiene archivos de una copia anterior");
            }
        }

        // Open and touch the source schema before allocating a key or a destination.
        if (!legacy.isFile()) throw new IOException("No hay historial local");
        try (SQLiteDatabase source = SQLitePreservation.openReadOnly(legacy)) {
            if (source.getVersion() != 1) throw new IOException("Versión de historial no reconocida");
            try (Cursor schema = source.rawQuery("SELECT 1 FROM sqlite_master WHERE type='table' AND name='turns'", null)) {
                if (!schema.moveToFirst()) throw new IOException("El historial no contiene su tabla");
            }
            if (!dir.isDirectory() && !dir.mkdir()) throw new IOException("No se pudo abrir la carpeta privada");
            if (id == null) {
                id = UUID.randomUUID();
                if (!state.edit().putString(STORE_ID, id.toString()).commit())
                    throw new IOException("No se guardó el identificador de la copia");
            }
            // Never regenerate the key of a file that already exists.
            SecretKey key = copy.exists() ? MemoryDeviceKey.openExisting(id)
                : MemoryDeviceKey.forPendingEmptyStore(id);
            try (SQLiteDatabase dest = SQLitePreservation.openForWriters(copy)) {
                long count = MemoryShadowCopy.stage(source, dest, id, key,
                    () -> Thread.currentThread().isInterrupted());
                commitMarker(state);
                return count;
            }
        }
    }

    private static UUID checkedId(String raw) throws IOException {
        try {
            UUID id = UUID.fromString(raw);
            if (!id.toString().equals(raw)) throw new IllegalArgumentException();
            return id;
        } catch (IllegalArgumentException ex) { throw new IOException("Identificador de copia no válido"); }
    }

    private static void commitMarker(SharedPreferences state) throws IOException {
        if (!state.edit().putBoolean("snapshot_committed", true).commit())
            throw new IOException("No se guardó el estado de la copia");
    }

    private static boolean hasSnapshot(SQLiteDatabase db) {
        try (Cursor r = db.rawQuery("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
                new String[]{MemoryShadowCopy.TABLE})) {
            return r.moveToFirst();
        }
    }

    /** Verify authenticated fields when revisiting an existing snapshot; never refresh or overwrite it. */
    private static long verifyFields(SQLiteDatabase db, UUID store, SecretKey key)
            throws GeneralSecurityException, IOException {
        long count = 0;
        try (Cursor r = db.rawQuery("SELECT uid,prompt,reply FROM " + MemoryShadowCopy.TABLE + " ORDER BY id", null)) {
            while (r.moveToNext()) {
                String raw = r.getString(0);
                UUID uid = UUID.fromString(raw);
                if (!uid.toString().equals(raw) || r.getType(1) != Cursor.FIELD_TYPE_BLOB
                        || r.getType(2) != Cursor.FIELD_TYPE_BLOB)
                    throw new IOException("Formato de copia no válido");
                byte[] p = null, reply = null;
                try {
                    p = MemoryEnvelope.open(key, store, uid, MemoryEnvelope.Field.PROMPT, r.getBlob(1));
                    reply = MemoryEnvelope.open(key, store, uid, MemoryEnvelope.Field.REPLY, r.getBlob(2));
                } finally {
                    if (p != null) Arrays.fill(p, (byte) 0);
                    if (reply != null) Arrays.fill(reply, (byte) 0);
                }
                count++;
            }
        }
        return count;
    }
}
