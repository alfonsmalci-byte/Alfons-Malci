package org.luna.autonoma;

import android.content.ContentValues;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.security.MessageDigest;
import java.util.Arrays;
import java.util.UUID;
import java.util.concurrent.CancellationException;
import java.util.function.BooleanSupplier;
import javax.crypto.SecretKey;

/** Binds the complete, ordered contents of a staged copy to its Android Keystore key. */
final class MemorySnapshotIntegrity {
    private static final String MANIFEST = "shadow_integrity";
    private static final UUID SCOPE = new UUID(0, 0);
    private static final byte[] DOMAIN = "org.luna.autonoma.snapshot.ordered.v1".getBytes(StandardCharsets.US_ASCII);

    private MemorySnapshotIntegrity() {}

    static void seal(SQLiteDatabase db, UUID store, SecretKey key, long expectedRows, BooleanSupplier cancelled)
            throws IOException, GeneralSecurityException {
        if (!db.inTransaction()) throw new IOException("La copia requiere una transacción");
        // Each field was already decrypted and compared with its original by the stager.
        byte[] manifest = measure(db, store, key, false, cancelled);
        if (ByteBuffer.wrap(manifest).getLong() != expectedRows)
            throw new IOException("El número de turnos de la copia no coincide");
        db.execSQL("CREATE TABLE " + MANIFEST + " (id INTEGER PRIMARY KEY CHECK(id=1), seal BLOB NOT NULL)");
        ContentValues row = new ContentValues(2);
        row.put("id", 1);
        row.put("seal", MemoryEnvelope.seal(key, store, SCOPE, MemoryEnvelope.Field.SNAPSHOT_MANIFEST, manifest));
        db.insertOrThrow(MANIFEST, null, row);
    }

    static long verify(SQLiteDatabase db, UUID store, SecretKey key)
            throws IOException, GeneralSecurityException {
        try (Cursor schema = db.rawQuery("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
                new String[]{MANIFEST})) {
            if (!schema.moveToFirst()) throw new IOException("La copia no tiene verificación de integridad");
        }
        byte[] seal;
        try (Cursor r = db.rawQuery("SELECT id,seal FROM " + MANIFEST, null)) {
            if (!r.moveToFirst() || r.getType(0) != Cursor.FIELD_TYPE_INTEGER || r.getLong(0) != 1
                    || r.getType(1) != Cursor.FIELD_TYPE_BLOB)
                throw new IOException("La verificación de la copia no es válida");
            seal = r.getBlob(1);
            if (r.moveToNext()) throw new IOException("La verificación de la copia no es única");
        }
        byte[] expected = MemoryEnvelope.open(key, store, SCOPE, MemoryEnvelope.Field.SNAPSHOT_MANIFEST, seal);
        byte[] actual = measure(db, store, key, true, () -> Thread.currentThread().isInterrupted());
        if (!MessageDigest.isEqual(expected, actual))
            throw new IOException("La copia no conserva todos los turnos en su orden");
        return ByteBuffer.wrap(actual).getLong();
    }

    private static byte[] measure(SQLiteDatabase db, UUID store, SecretKey key,
                                  boolean authenticateFields, BooleanSupplier cancelled)
            throws IOException, GeneralSecurityException {
        MessageDigest digest = MessageDigest.getInstance("SHA-256");
        digest.update(DOMAIN);
        ByteBuffer header = ByteBuffer.allocate(32);
        long count = 0;
        try (Cursor r = db.rawQuery("SELECT id,uid,prompt,reply FROM " + MemoryShadowCopy.TABLE + " ORDER BY id", null)) {
            while (r.moveToNext()) {
                if (cancelled.getAsBoolean())
                    throw new CancellationException("Se canceló la comprobación de la copia");
                if (r.getType(0) != Cursor.FIELD_TYPE_INTEGER || r.getType(1) != Cursor.FIELD_TYPE_STRING
                        || r.getType(2) != Cursor.FIELD_TYPE_BLOB || r.getType(3) != Cursor.FIELD_TYPE_BLOB)
                    throw new IOException("Formato de copia no válido");
                String raw = r.getString(1);
                UUID uid;
                try {
                    uid = UUID.fromString(raw);
                    if (!uid.toString().equals(raw)) throw new IllegalArgumentException();
                } catch (IllegalArgumentException ex) { throw new IOException("Identidad de turno inválida"); }
                byte[] p = r.getBlob(2), reply = r.getBlob(3);
                if (authenticateFields) {
                    authenticate(key, store, uid, MemoryEnvelope.Field.PROMPT, p);
                    authenticate(key, store, uid, MemoryEnvelope.Field.REPLY, reply);
                }
                header.clear();
                header.putLong(r.getLong(0)).putLong(uid.getMostSignificantBits())
                    .putLong(uid.getLeastSignificantBits()).putInt(p.length).putInt(reply.length);
                digest.update(header.array());
                digest.update(p);
                digest.update(reply);
                count++;
            }
        }
        return ByteBuffer.allocate(40).putLong(count).put(digest.digest()).array();
    }

    private static void authenticate(SecretKey key, UUID store, UUID uid, MemoryEnvelope.Field field, byte[] sealed)
            throws GeneralSecurityException {
        byte[] opened = MemoryEnvelope.open(key, store, uid, field, sealed);
        Arrays.fill(opened, (byte) 0);
    }
}
