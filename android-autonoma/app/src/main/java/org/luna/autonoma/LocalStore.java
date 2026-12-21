package org.luna.autonoma;

import android.content.ContentValues;
import android.content.Context;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import android.database.sqlite.SQLiteOpenHelper;

import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.DataInputStream;
import java.io.DataOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.security.SecureRandom;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.HashSet;
import java.util.List;
import java.util.UUID;
import javax.crypto.Cipher;
import javax.crypto.SecretKeyFactory;
import javax.crypto.spec.GCMParameterSpec;
import javax.crypto.spec.PBEKeySpec;
import javax.crypto.spec.SecretKeySpec;

public final class LocalStore extends SQLiteOpenHelper {
    private static final String TABLE = "turns";
    private static final String DATABASE = "luna-local.db";
    private static final int CONTEXT_TURNS = 2;
    static final int VISIBLE_HISTORY_TURNS = 40;
    private static final String[] COLS = {"uid", "prompt", "reply"};
    private static final int TEXT_BYTES = 24 * 1024;
    private static final int MAX_BACKUP_BYTES = 8 * 1024 * 1024;
    private static final int MAX_TURNS = 3000;
    private static final int SALT_BYTES = 16, NONCE_BYTES = 12, TAG_BYTES = 16;
    private static final int ITERATIONS = 600_000;
    private static final byte[] MAGIC = {'L','U','N','A','A','U','T',1};
    private static final SecureRandom RNG = new SecureRandom();

    public static final class Turn {
        public final String prompt;
        public final String reply;
        public final String uid;

        Turn(String uid, String prompt, String reply) {
            this.uid = uid;
            this.prompt = prompt;
            this.reply = reply;
        }
    }

    public LocalStore(Context context) {
        this(context, DATABASE);
    }

    /** Test fixtures use a distinct name; the production name and version stay unchanged. */
    LocalStore(Context context, String database) {
        super(context.getApplicationContext(), database, null, 1, SQLitePreservation.FAIL);
    }

    @Override public void onCreate(SQLiteDatabase db) {
        db.execSQL("CREATE TABLE turns (id INTEGER PRIMARY KEY, uid TEXT NOT NULL UNIQUE, "
            + "prompt TEXT NOT NULL, reply TEXT NOT NULL)");
    }

    @Override public void onUpgrade(SQLiteDatabase db, int oldVersion, int newVersion) {
        throw new IllegalStateException("Migración de historial no disponible");
    }

    public List<Turn> recent(int limit) {
        if (limit <= 0) return Collections.emptyList();
        List<Turn> result = query("id DESC", Integer.toString(Math.min(limit, 500)));
        Collections.reverse(result);
        return result;
    }

    static final class HistoryPage {
        final List<Turn> turns;
        final Long olderThan;

        HistoryPage(List<Turn> turns, Long olderThan) {
            this.turns = Collections.unmodifiableList(turns);
            this.olderThan = olderThan;
        }
    }

    /** Read older rows without widening the model context or changing the transcript. */
    HistoryPage olderHistory(Long beforeId) {
        final int pageSize = 12;
        String where = beforeId == null ? "" : "WHERE id < ? ";
        String[] args = beforeId == null ? null : new String[]{Long.toString(beforeId)};
        String sql = "SELECT id, uid, prompt, reply FROM turns " + where
            + "ORDER BY id DESC LIMIT " + (pageSize + 1) + (beforeId == null ? " OFFSET " + VISIBLE_HISTORY_TURNS : "");
        List<Turn> items = new ArrayList<>();
        long oldest = 0;
        Long next = null;
        try (Cursor cursor = getReadableDatabase().rawQuery(sql, args)) {
            while (cursor.moveToNext()) {
                if (items.size() == pageSize) {
                    next = oldest;
                    break;
                }
                oldest = cursor.getLong(0);
                items.add(new Turn(cursor.getString(1), cursor.getString(2), cursor.getString(3)));
            }
        }
        Collections.reverse(items);
        return new HistoryPage(items, next);
    }

    /** Separate the local prompt window from the longer on-screen transcript. */
    List<String[]> recentContext() {
        List<Turn> turns = recent(CONTEXT_TURNS);
        List<String[]> window = new ArrayList<>(turns.size());
        for (Turn turn : turns) window.add(new String[] {turn.prompt, turn.reply});
        return window;
    }

    private List<Turn> query(String order, String limit) {
        List<Turn> result = new ArrayList<>();
        try (Cursor cursor = getReadableDatabase().query(TABLE, COLS, null, null, null, null, order, limit)) {
            while (cursor.moveToNext()) {
                result.add(new Turn(cursor.getString(0), cursor.getString(1), cursor.getString(2)));
            }
        }
        return result;
    }

    public void add(String prompt, String reply) {
        add(UUID.randomUUID(), prompt, reply);
    }

    void add(UUID id, String prompt, String reply) {
        if (!validText(prompt) || !validText(reply)) {
            throw new IllegalArgumentException("El turno está vacío o supera el límite local");
        }
        getWritableDatabase().insertOrThrow(TABLE, null,
            values(new Turn(id.toString(), prompt, reply)));
    }

    boolean containsTurn(String id) {
        try (Cursor cursor = getReadableDatabase().query(TABLE, new String[]{"uid"}, "uid=?",
                new String[]{id}, null, null, null, "1")) {
            return cursor.moveToFirst();
        }
    }

    private static boolean validText(String text) {
        return text != null && !text.trim().isEmpty() && text.length() <= TEXT_BYTES
            && text.getBytes(StandardCharsets.UTF_8).length <= TEXT_BYTES;
    }

    private static ContentValues values(Turn turn) {
        ContentValues vals = new ContentValues();
        vals.put("uid", turn.uid);
        vals.put("prompt", turn.prompt);
        vals.put("reply", turn.reply);
        return vals;
    }

    // Worker thread only. The caller owns the streams and password buffer.
    public void exportEncrypted(OutputStream output, char[] password)
            throws IOException, GeneralSecurityException {
        try (PreparedBackup backup = prepareEncryptedBackup(password)) {
            backup.writeTo(output);
        }
    }

    static final class BackupLimit extends IOException {
        BackupLimit() { super("El historial supera el límite de la copia"); }
    }

    // Only authenticated ciphertext is held while Android's document picker is open.
    static final class PreparedBackup implements AutoCloseable {
        private final byte[] salt, nonce, ciphertext;
        private boolean closed;
        private PreparedBackup(byte[] salt, byte[] nonce, byte[] ciphertext) {
            this.salt=salt; this.nonce=nonce; this.ciphertext=ciphertext;
        }
        void writeTo(OutputStream output) throws IOException {
            if (closed) throw new IOException("La copia preparada ya no está disponible");
            output.write(MAGIC);
            output.write(salt);
            output.write(nonce);
            output.write(ciphertext);
            output.flush();
        }
        @Override public void close() {
            closed=true;
            Arrays.fill(ciphertext, (byte) 0);
        }
    }

    PreparedBackup prepareEncryptedBackup(char[] password)
            throws IOException, GeneralSecurityException {
        checkPassword(password);
        byte[] plain = exportPayload();
        try {
            byte[] salt = random(SALT_BYTES);
            byte[] nonce = random(NONCE_BYTES);
            return new PreparedBackup(salt, nonce, cipher(Cipher.ENCRYPT_MODE, password, salt, nonce).doFinal(plain));
        } finally {
            Arrays.fill(plain, (byte) 0);
        }
    }

    private byte[] exportPayload() throws IOException {
        ByteArrayOutputStream bytes = new ByteArrayOutputStream();
        try (Cursor cursor = getReadableDatabase().query(TABLE, COLS, null, null, null, null, "id ASC");
             DataOutputStream payload = new DataOutputStream(bytes)) {
            int entries = 0;
            while (cursor.moveToNext()) {
                if (++entries > MAX_TURNS) throw new BackupLimit();
                byte[] uid = cursor.getString(0).getBytes(StandardCharsets.US_ASCII);
                byte[] prompt = cursor.getString(1).getBytes(StandardCharsets.UTF_8);
                byte[] reply = cursor.getString(2).getBytes(StandardCharsets.UTF_8);
                try {
                    if (uid.length != 36 || prompt.length == 0 || prompt.length > TEXT_BYTES
                            || reply.length == 0 || reply.length > TEXT_BYTES
                            || bytes.size() + 1 + 36 + 8 + prompt.length + reply.length + 1 > MAX_BACKUP_BYTES) {
                        throw new BackupLimit();
                    }
                    payload.writeByte(1);
                    payload.write(uid);
                    payload.writeInt(prompt.length);
                    payload.write(prompt);
                    payload.writeInt(reply.length);
                    payload.write(reply);
                } finally {
                    Arrays.fill(prompt, (byte) 0);
                    Arrays.fill(reply, (byte) 0);
                }
            }
            payload.writeByte(0);
        }
        return bytes.toByteArray();
    }

    public static final class RestoreResult {
        public final int added;
        public final int existing;

        private RestoreResult(int added, int existing) {
            this.added = added;
            this.existing = existing;
        }
    }

    // Decrypt and validate the entire backup before modifying SQLite. Merge only.
    public RestoreResult restoreEncrypted(InputStream input, char[] password)
            throws IOException, GeneralSecurityException {
        checkPassword(password);
        DataInputStream source = new DataInputStream(input);
        byte[] magic = new byte[MAGIC.length];
        byte[] salt = new byte[SALT_BYTES];
        byte[] nonce = new byte[NONCE_BYTES];
        source.readFully(magic);
        if (!Arrays.equals(MAGIC, magic)) throw new IOException("Formato de copia no admitido");
        source.readFully(salt);
        source.readFully(nonce);
        byte[] encrypted = readBounded(source, MAX_BACKUP_BYTES + TAG_BYTES);
        if (encrypted.length <= TAG_BYTES) throw new IOException("Copia incompleta");
        byte[] plain = cipher(Cipher.DECRYPT_MODE, password, salt, nonce).doFinal(encrypted);
        List<Turn> recovered;
        try {
            recovered = parsePayload(plain);
        } finally {
            Arrays.fill(plain, (byte) 0);
        }
        return merge(recovered);
    }

    private RestoreResult merge(List<Turn> recovered) throws IOException {
        SQLiteDatabase db = getWritableDatabase();
        int added = 0;
        db.beginTransaction();
        try {
            // Legacy backups have no clock or sequence shared with this database.
            // Keep the existing timeline authoritative; insert unknown turns before it.
            long archiveId = 0;
            try (Cursor oldest = db.rawQuery("SELECT MIN(id) FROM turns", null)) {
                if (oldest.moveToFirst() && !oldest.isNull(0)) {
                    long floor = Math.min(0L, oldest.getLong(0));
                    if (floor < Long.MIN_VALUE + recovered.size()) {
                        throw new IOException("No hay espacio de orden para recuperar la copia");
                    }
                    archiveId = floor - recovered.size();
                }
            }
            for (Turn turn : recovered) {
                try (Cursor current = db.query(TABLE, COLS, "uid=?", new String[]{turn.uid},
                        null, null, null, "1")) {
                    if (current.moveToFirst()) {
                        if (!turn.prompt.equals(current.getString(1)) || !turn.reply.equals(current.getString(2))) {
                            throw new IOException("La copia contradice un turno existente");
                        }
                        continue;
                    }
                }
                ContentValues entry = values(turn);
                if (archiveId < 0) entry.put("id", archiveId++);
                db.insertOrThrow(TABLE, null, entry);
                added++;
            }
            db.setTransactionSuccessful();
        } finally {
            db.endTransaction();
        }
        return new RestoreResult(added, recovered.size() - added);
    }

    private static List<Turn> parsePayload(byte[] plain) throws IOException {
        DataInputStream payload = new DataInputStream(new ByteArrayInputStream(plain));
        List<Turn> turns = new ArrayList<>();
        HashSet<String> ids = new HashSet<>();
        for (;;) {
            int record = payload.readUnsignedByte();
            if (record == 0) break;
            if (record != 1 || turns.size() == MAX_TURNS) throw new IOException("Copia inválida o demasiado grande");
            byte[] token = new byte[36];
            payload.readFully(token);
            String uid = new String(token, StandardCharsets.US_ASCII);
            try {
                if (!UUID.fromString(uid).toString().equals(uid) || !ids.add(uid)) {
                    throw new IOException("Identidad de turno inválida o duplicada");
                }
            } catch (IllegalArgumentException ex) {
                throw new IOException("Identidad de turno inválida", ex);
            }
            turns.add(new Turn(uid, readText(payload), readText(payload)));
        }
        if (payload.read() != -1) throw new IOException("Datos extra en la copia");
        return turns;
    }

    private static String readText(DataInputStream input) throws IOException {
        int size = input.readInt();
        if (size <= 0 || size > TEXT_BYTES) throw new IOException("Turno fuera del límite");
        byte[] bytes = new byte[size];
        try {
            input.readFully(bytes);
            String text = StandardCharsets.UTF_8.newDecoder().decode(ByteBuffer.wrap(bytes)).toString();
            if (text.trim().isEmpty()) throw new IOException("Turno vacío");
            return text;
        } finally {
            Arrays.fill(bytes, (byte) 0);
        }
    }

    private static byte[] readBounded(InputStream input, int maxBytes) throws IOException {
        ByteArrayOutputStream bytes = new ByteArrayOutputStream();
        byte[] chunk = new byte[8192];
        for (;;) {
            int read = input.read(chunk, 0, Math.min(chunk.length, maxBytes + 1 - bytes.size()));
            if (read == -1) return bytes.toByteArray();
            if (read == 0 || bytes.size() + read > maxBytes) throw new IOException("Copia fuera del límite");
            bytes.write(chunk, 0, read);
        }
    }

    private static void checkPassword(char[] password) throws IOException {
        if (password == null || password.length < 10 || password.length > 256) {
            throw new IOException("Usa una contraseña de 10 a 256 caracteres");
        }
    }

    private static byte[] random(int size) {
        byte[] bytes = new byte[size];
        RNG.nextBytes(bytes);
        return bytes;
    }

    private static Cipher cipher(int operation, char[] password, byte[] salt, byte[] nonce)
            throws GeneralSecurityException {
        PBEKeySpec parameters = new PBEKeySpec(password, salt, ITERATIONS, 256);
        byte[] key = null;
        try {
            key = SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256").generateSecret(parameters).getEncoded();
            Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
            cipher.init(operation, new SecretKeySpec(key, "AES"), new GCMParameterSpec(128, nonce));
            cipher.updateAAD(MAGIC);
            return cipher;
        } finally {
            parameters.clearPassword();
            if (key != null) Arrays.fill(key, (byte) 0);
        }
    }
}
