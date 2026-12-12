package org.luna.rehearsal;

import android.app.Instrumentation;
import android.content.ContentValues;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import android.os.Bundle;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import java.io.File;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.security.KeyStore;
import java.security.GeneralSecurityException;
import java.util.Arrays;
import java.util.UUID;
import javax.crypto.AEADBadTagException;
import javax.crypto.KeyGenerator;
import javax.crypto.SecretKey;

/** Isolated rehearsal only: never opens application data or aliases. */
public final class MemoryKeystoreRehearsal extends Instrumentation {
    private static final String WRONG = "org.luna.qa.memory.envelope.wrong";
    private static final UUID STORE = UUID.fromString("6643d5dc-71bd-4c8f-a352-e1650ef30daf");
    private static final String ALIAS = "org.luna.autonoma.memory-store.v1." + STORE;
    private static final UUID ROW = UUID.fromString("60a95715-3672-49d4-8e17-d82dd6e17ad5");
    private static final byte[] CANARY = "LUNA_PRIVATE_QA_84e2a2 café përshëndetje".getBytes(StandardCharsets.UTF_8);
    private String mode;
    @Override public void onCreate(Bundle args) { super.onCreate(args); mode = args.getString("mode", "invalid"); start(); }
    @Override public void onStart() {
        Bundle result = new Bundle();
        try {
            runMode();
            result.putString("luna_memory_" + mode, "PASS");
            finish(android.app.Activity.RESULT_OK, result);
        } catch (Exception | AssertionError e) {
            result.putString("failure", android.util.Log.getStackTraceString(e));
            finish(android.app.Activity.RESULT_CANCELED, result);
        }
    }

    private void runMode() throws Exception {
        File dir = new File(getTargetContext().getNoBackupFilesDir(), "qa-envelope-only");
        File dbFile = new File(dir, "envelope.sqlite");
        KeyStore keys = KeyStore.getInstance("AndroidKeyStore");
        keys.load(null);
        ClassLoader target = getTargetContext().getClassLoader();
        Class<?> deviceKey = target.loadClass("org.luna.autonoma.MemoryDeviceKey");
        Method newKey = deviceKey.getDeclaredMethod("createForNewStore", UUID.class);
        Method openKey = deviceKey.getDeclaredMethod("openExisting", UUID.class);
        newKey.setAccessible(true);
        openKey.setAccessible(true);
        Class<?> envelope = target.loadClass("org.luna.autonoma.MemoryEnvelope");
        Class<?> field = target.loadClass("org.luna.autonoma.MemoryEnvelope$Field");
        Object prompt = field.getEnumConstants()[0];
        require(prompt.toString().equals("PROMPT"), "test field");
        Method seal = envelope.getDeclaredMethod("seal", SecretKey.class, UUID.class, UUID.class, field, byte[].class);
        Method read = envelope.getDeclaredMethod("open", SecretKey.class, UUID.class, UUID.class, field, byte[].class);
        seal.setAccessible(true);
        read.setAccessible(true);

        if ("seed".equals(mode)) {
            require(!dbFile.exists() && !keys.containsAlias(ALIAS) && !keys.containsAlias(WRONG), "fresh fixture required");
            require(dir.mkdir(), "create isolated directory");
            requireKeyRejection(openKey);
            require(!keys.containsAlias(ALIAS), "opening before first write created a key");
            SecretKey key = (SecretKey) newKey.invoke(null, STORE);
            requireKeyRejection(newKey);
            require(key.getEncoded() == null, "key must not be exportable");
            byte[] ciphertext = (byte[]) seal.invoke(null, key, STORE, ROW, prompt, CANARY);
            try (SQLiteDatabase db = SQLiteDatabase.openOrCreateDatabase(dbFile, null)) {
                require(db.enableWriteAheadLogging(), "WAL required");
                db.execSQL("CREATE TABLE sample (id TEXT PRIMARY KEY, payload BLOB NOT NULL)");
                ContentValues row = new ContentValues();
                row.put("id", ROW.toString());
                row.put("payload", ciphertext);
                db.insertOrThrow("sample", null, row);
                require(new File(dbFile.getPath() + "-wal").length() > 0, "WAL was not exercised");
                scan(dir);
            }
            scan(dir);
            return;
        }

        require(dbFile.isFile(), "existing store required");
        byte[] before = Files.readAllBytes(dbFile.toPath());
        byte[] ciphertext;
        try (SQLiteDatabase db = SQLiteDatabase.openDatabase(dbFile.getPath(), null, SQLiteDatabase.OPEN_READONLY);
             Cursor rows = db.rawQuery("SELECT typeof(payload), payload FROM sample WHERE id=?", new String[]{ROW.toString()})) {
            require(rows.moveToFirst() && "blob".equals(rows.getString(0)), "stored ciphertext required");
            ciphertext = rows.getBlob(1);
            require(!rows.moveToNext(), "one fixture row required");
        }
        if ("reopen".equals(mode)) {
            requireKeyRejection(newKey);
            SecretKey key = (SecretKey) openKey.invoke(null, STORE);
            require(key != null, "key did not persist");
            require(Arrays.equals(CANARY, (byte[]) read.invoke(null, key, STORE, ROW, prompt, ciphertext)),
                    "wrong decrypted bytes after restart");
            SecretKey wrongKey = generate(WRONG);
            try {
                read.invoke(null, wrongKey, STORE, ROW, prompt, ciphertext);
                throw new AssertionError("incorrect key decrypted a record");
            } catch (InvocationTargetException e) {
                if (!(e.getCause() instanceof AEADBadTagException)) throw e;
            }
            keys.deleteEntry(WRONG);
            keys.deleteEntry(ALIAS); // QA-only alias. Do not remove the encrypted fixture.
        } else if ("missing".equals(mode)) {
            requireKeyRejection(openKey);
            require(!keys.containsAlias(ALIAS), "key silently generated");
        } else {
            throw new AssertionError("unknown mode");
        }
        require(Arrays.equals(before, Files.readAllBytes(dbFile.toPath())), "existing store modified");
        scan(dir);
    }

    private static void requireKeyRejection(Method method) throws Exception {
        try {
            method.invoke(null, STORE);
            throw new AssertionError(method.getName() + " did not reject");
        } catch (InvocationTargetException e) {
            if (!(e.getCause() instanceof GeneralSecurityException)) throw e;
        }
    }

    private static SecretKey generate(String alias) throws Exception {
        KeyGenerator g = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore");
        g.init(new KeyGenParameterSpec.Builder(alias,
                KeyProperties.PURPOSE_ENCRYPT | KeyProperties.PURPOSE_DECRYPT)
                .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
                .setKeySize(256).setRandomizedEncryptionRequired(true).build());
        return g.generateKey();
    }
    private static void scan(File dir) throws Exception {
        File[] files = dir.listFiles();
        require(files != null && files.length > 0, "no SQLite files to inspect");
        for (File file : files) {
            require(file.isFile(), "unexpected fixture entry");
            byte[] bytes = Files.readAllBytes(file.toPath());
            for (int i = 0; i <= bytes.length - CANARY.length; i++) {
                if (Arrays.equals(bytes, i, i + CANARY.length, CANARY, 0, CANARY.length))
                    throw new AssertionError("synthetic plaintext found in " + file.getName());
            }
        }
    }
    private static void require(boolean value, String error) {
        if (!value) throw new AssertionError(error);
    }
}
