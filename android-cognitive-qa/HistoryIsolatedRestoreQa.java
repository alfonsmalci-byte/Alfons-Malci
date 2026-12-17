package org.luna.autonoma;

import android.app.Activity;
import android.app.Instrumentation;
import android.content.Context;
import android.os.Bundle;
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.GeneralSecurityException;
import java.util.Arrays;
import java.util.List;

public final class HistoryIsolatedRestoreQa extends Instrumentation {
    private static final String ORIGINAL = "luna-local.db";
    private static final String SOURCE = "luna-synthetic-source.db";
    private static final String RECOVERY = "luna-synthetic-recovered.db";
    private static final String[] SUFFIXES = {"", "-wal", "-shm"};
    private static final String[] PROMPTS = {"Confirmé la entrega el jueves.", "Cambió a 23 EUR."};
    private static final String[] REPLIES = {"Entrega: jueves.", "Importe confirmado: 23 EUR."};
    private static final char[] SYNTHETIC_PASSWORD = "archive fixture only, not a credential".toCharArray();
    private String phase;

    @Override public void onCreate(Bundle args) {
        super.onCreate(args);
        phase = args.getString("phase", "");
        start();
    }

    private static void require(boolean value, String label) {
        if (!value) throw new AssertionError(label);
    }

    private static Path file(Context c, String name) {
        return c.getDatabasePath(name).toPath();
    }

    private static byte[] sentinel(String suffix) {
        return ("not SQLite; original fixture marker:" + suffix).getBytes(StandardCharsets.UTF_8);
    }

    private static void familyUnchanged(Context c) throws Exception {
        for (String suffix : SUFFIXES)
            require(Arrays.equals(sentinel(suffix), Files.readAllBytes(file(c, ORIGINAL + suffix))),
                    "original family changed: " + suffix);
    }

    private static void absentRecovery(Context c) {
        for (String suffix : SUFFIXES)
            require(!Files.exists(file(c, RECOVERY + suffix)), "unauthenticated recovery output: " + suffix);
    }

    private static void reject(Context c, byte[] backup, char[] password) throws Exception {
        boolean rejected = false;
        try (LocalStore separated = new LocalStore(c, RECOVERY)) {
            separated.restoreEncrypted(new ByteArrayInputStream(backup), password);
        } catch (GeneralSecurityException expected) {
            rejected = true;
        }
        require(rejected, "unauthenticated backup accepted");
        absentRecovery(c);
        familyUnchanged(c);
    }

    private static void rows(List<LocalStore.Turn> recovered, List<LocalStore.Turn> source) {
        require(recovered.size() == PROMPTS.length && source.size() == PROMPTS.length, "invalid count");
        for (int i = 0; i < PROMPTS.length; ++i) {
            LocalStore.Turn actual = recovered.get(i), original = source.get(i);
            require(PROMPTS[i].equals(actual.prompt) && REPLIES[i].equals(actual.reply),
                    "changed transcript or order");
            require(actual.uid.equals(original.uid)
                    && actual.prompt.equals(original.prompt) && actual.reply.equals(original.reply), "changed source row");
        }
    }

    private static void stage(Context c) throws Exception {
        Files.createDirectories(file(c, ORIGINAL).getParent());
        for (String suffix : SUFFIXES)
            Files.write(file(c, ORIGINAL + suffix), sentinel(suffix),
                    java.nio.file.StandardOpenOption.CREATE_NEW, java.nio.file.StandardOpenOption.WRITE);
        byte[] backup;
        List<LocalStore.Turn> originals;
        try (LocalStore source = new LocalStore(c, SOURCE)) {
            for (int i = 0; i < PROMPTS.length; ++i) source.add(PROMPTS[i], REPLIES[i]);
            ByteArrayOutputStream output = new ByteArrayOutputStream();
            source.exportEncrypted(output, SYNTHETIC_PASSWORD);
            backup = output.toByteArray();
            originals = source.recent(10);
        }

        reject(c, backup, "wrong fixture password".toCharArray());
        byte[] altered = backup.clone();
        altered[altered.length - 1] ^= 1;
        reject(c, altered, SYNTHETIC_PASSWORD);
        try (LocalStore separated = new LocalStore(c, RECOVERY)) {
            LocalStore.RestoreResult first = separated.restoreEncrypted(new ByteArrayInputStream(backup), SYNTHETIC_PASSWORD);
            require(first.added == 2 && first.existing == 0, "valid archive not restored");
            LocalStore.RestoreResult second = separated.restoreEncrypted(new ByteArrayInputStream(backup), SYNTHETIC_PASSWORD);
            require(second.added == 0 && second.existing == 2, "repeat added duplicates");
            rows(separated.recent(10), originals);
        }
        familyUnchanged(c);
    }

    private static void reopen(Context c) throws Exception {
        familyUnchanged(c);
        try (LocalStore source = new LocalStore(c, SOURCE);
             LocalStore recovered = new LocalStore(c, RECOVERY)) {
            rows(recovered.recent(10), source.recent(10));
            try (android.database.Cursor cursor = recovered.getReadableDatabase().rawQuery("PRAGMA quick_check", null)) {
                require(cursor.moveToFirst() && "ok".equals(cursor.getString(0)), "alternate database integrity check");
            }
        }
        familyUnchanged(c);
    }

    @Override public void onStart() {
        Bundle result = new Bundle();
        try {
            Context c = getTargetContext();
            if ("stage".equals(phase)) stage(c);
            else if ("reopen".equals(phase)) reopen(c);
            else throw new AssertionError("unknown fixture phase");
            result.putString("LUNA_ISOLATED_RESTORE_" + phase.toUpperCase(java.util.Locale.ROOT), "PASS");
            finish(Activity.RESULT_OK, result);
        } catch (Throwable ex) {
            result.putString("failure", ex.getClass().getName() + ": " + ex.getMessage());
            finish(Activity.RESULT_CANCELED, result);
        }
    }
}
