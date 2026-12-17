package org.luna.autonoma;

import android.app.Activity;
import android.app.Instrumentation;
import android.content.Context;
import android.database.sqlite.SQLiteDatabaseCorruptException;
import android.os.Bundle;
import java.io.File;
import java.nio.file.Files;
import java.util.Arrays;

public final class HistoryCorruptionQa extends Instrumentation {
    private String mode;
    @Override public void onCreate(Bundle arguments) {
        super.onCreate(arguments);
        mode = arguments.getString("mode");
        start();
    }
    private static void must(boolean condition, String reason) {
        if (!condition) throw new AssertionError(reason);
    }
    @Override public void onStart() {
        Bundle report = new Bundle();
        try {
            exercise();
            report.putString("LUNA_HISTORY_" + mode.toUpperCase(java.util.Locale.ROOT), "PASS");
            finish(Activity.RESULT_OK, report);
        } catch (Exception | AssertionError failure) {
            report.putString("failure", android.util.Log.getStackTraceString(failure));
            finish(Activity.RESULT_CANCELED, report);
        }
    }

    private void exercise() throws Exception {
        must("baseline".equals(mode) || "fixed".equals(mode), "explicit mode required");
        Context ctx = getTargetContext();
        must("org.luna.corruption.fixture".equals(ctx.getPackageName()), "isolated package only");
        final String name = mode + "-not-owner-data.db";
        File file = ctx.getDatabasePath(name);
        must(!file.exists(), "fresh synthetic database only");
        try (LocalStore store = new LocalStore(ctx, name)) {
            store.add("Test note", "Test answer");
            must(store.recent(5).size() == 1, "failed to seed synthetic row");
        }
        byte[] bad = Files.readAllBytes(file.toPath());
        must(bad.length >= 4096, "not a SQLite page");
        Arrays.fill(bad, 0, 16, (byte) 'X');
        Files.write(file.toPath(), bad);
        boolean refused = false;
        int rows = -1;
        try (LocalStore store = new LocalStore(ctx, name)) {
            rows = store.recent(5).size();
        } catch (SQLiteDatabaseCorruptException corrupt) {
            refused = true;
        }
        final boolean preserved = file.isFile() && Arrays.equals(Files.readAllBytes(file.toPath()), bad);
        if ("baseline".equals(mode)) {
            must(!preserved, "default handler did not modify synthetic file; do not claim reproduction");
            must(refused || rows == 0, "unexpected unpatched behavior");
        } else {
            must(refused, "corruption was not returned to the caller");
            must(preserved, "corrupt file bytes changed");
            try (LocalStore retry = new LocalStore(ctx, name)) {
                retry.recent(5);
                throw new AssertionError("retry accepted a corrupt source");
            } catch (SQLiteDatabaseCorruptException expected) {}
            must(file.isFile() && Arrays.equals(Files.readAllBytes(file.toPath()), bad), "retry changed bytes");
            try (LocalStore healthy = new LocalStore(ctx, "known-good-test.db")) {
                healthy.add("Test note two", "Test answer two");
            }
            try (LocalStore healthy = new LocalStore(ctx, "known-good-test.db")) {
                must(healthy.recent(5).size() == 1 && "Test answer two".equals(healthy.recent(5).get(0).reply),
                     "healthy recorded chat did not survive reopen");
            }
        }
    }
}
