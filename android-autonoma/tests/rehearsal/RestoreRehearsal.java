package org.luna.rehearsal;

import android.app.Activity;
import android.app.Instrumentation;
import android.content.Context;
import android.content.Intent;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.EditText;
import android.widget.TextView;
import java.util.concurrent.atomic.AtomicReference;
import android.os.Bundle;
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.DataOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.security.MessageDigest;
import java.util.HexFormat;
import java.util.Locale;
import java.util.regex.Pattern;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import java.nio.charset.StandardCharsets;
import java.security.SecureRandom;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.UUID;
import javax.crypto.Cipher;
import javax.crypto.SecretKeyFactory;
import javax.crypto.spec.GCMParameterSpec;
import javax.crypto.spec.PBEKeySpec;
import javax.crypto.spec.SecretKeySpec;

public final class RestoreRehearsal extends Instrumentation {
    private static final String TEST_PROMPT = "Mensaje ficticio del respaldo";
    private static final String TEST_REPLY = "Respuesta ficticia del respaldo";
    private static final char[] TEST_PASSWORD = "solo-ensayo-android".toCharArray();

    private String mode;
    @Override public void onCreate(Bundle args) {
        super.onCreate(args);
        mode = args == null ? null : args.getString("mode");
        start();
    }

    @Override public void onStart() {
        Bundle report = new Bundle();
        try {
            if ("seed".equals(mode)) {
                uiTurns(true);
                report.putString("luna_seed", "PASS");
            } else if ("upgrade".equals(mode)) {
                uiTurns(false);
                report.putString("luna_upgrade", "PASS");
            } else if (mode != null && mode.startsWith("overlap_")) {
                overlap(mode);
                report.putString("luna_" + mode, "PASS");
            } else if ("model".equals(mode)) {
                modelInApp();
                report.putString("luna_model_after_upgrade", "PASS");
            } else {
                exercise();
            }
            if (mode == null) report.putString("luna_restore", "PASS");
            finish(Activity.RESULT_OK, report);
        } catch (Throwable failure) {
            report.putString(mode == null ? "luna_restore" : "luna_" + mode, "FAIL");
            report.putString("reason", failure.toString());
            finish(Activity.RESULT_CANCELED, report);
        }
    }

    private void uiTurns(boolean seed) throws Exception {
        Context ctx = getTargetContext();
        long code = ctx.getPackageManager().getPackageInfo(ctx.getPackageName(), 0).getLongVersionCode();
        require(code == (seed ? 3 : 4), "Unexpected version code " + code);
        Intent launch = new Intent().setClassName(ctx.getPackageName(), "org.luna.autonoma.MainActivity")
            .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        Activity app = startActivitySync(launch);
        try {
            if (seed) {
                send(app, "/fecha");
                awaitReply(ctx, "Hoy es ");
                send(app, "Me llamo Elena");
                awaitReply(ctx, "Entendido, Elena.");
            } else {
                // Both replies must be present before entering a new message.
                awaitReply(ctx, "Hoy es ");
                awaitReply(ctx, "Entendido, Elena.");
                send(app, "Como me llamo");
                awaitReply(ctx, "Me dijiste que te llamas Elena");
                send(app, "Hola");
                awaitReply(ctx, "Hola, soy Luna.");
            }
        } finally {
            runOnMainSync(app::finish);
            waitForIdleSync();
        }
    }

    private void send(Activity app, String text) {
        runOnMainSync(() -> {
            View root = app.getWindow().getDecorView();
            EditText input = (EditText) control(root, false);
            Button send = (Button) control(root, true);
            require(input != null && send != null && send.isEnabled(), "Chat controls unavailable");
            input.setText(text);
            require(send.performClick(), "Send did not invoke the app");
        });
    }

    private static View control(View view, boolean button) {
        if (!button && view instanceof EditText) return view;
        if (button && view instanceof Button && "Enviar".contentEquals(((Button) view).getText())) return view;
        if (view instanceof ViewGroup) {
            ViewGroup group = (ViewGroup) view;
            for (int i = 0; i < group.getChildCount(); i++) {
                View hit = control(group.getChildAt(i), button);
                if (hit != null) return hit;
            }
        }
        return null;
    }

    private void awaitReply(Context ctx, String prefix) throws Exception {
        Class<?> storeClass = ctx.getClassLoader().loadClass("org.luna.autonoma.LocalStore");
        Method recent = storeClass.getMethod("recent", int.class);
        Method close = storeClass.getMethod("close");
        for (int i = 0; i < 80; i++) {
            Object store = storeClass.getConstructor(Context.class).newInstance(ctx);
            try {
                if (replies(recent, store).stream().anyMatch(x -> x.startsWith(prefix))) {
                    waitForIdleSync();
                    return;
                }
            } finally {
                close.invoke(store);
            }
            Thread.sleep(250);
        }
        throw new AssertionError("Expected persisted reply: " + prefix);
    }

    private void modelInApp() throws Exception {
        Context ctx = getTargetContext();
        long code = ctx.getPackageManager().getPackageInfo(ctx.getPackageName(), 0).getLongVersionCode();
        require(code == 4, "Expected upgrade before generation");
        File model = new File(ctx.getFilesDir(), "qwen2-05b.litertlm");
        require(model.length() == 647377840L, "Preserved Qwen file missing or truncated");
        MessageDigest sha = MessageDigest.getInstance("SHA-256");
        try (FileInputStream in = new FileInputStream(model)) {
            byte[] buf = new byte[1 << 20];
            for (int n; (n = in.read(buf)) >= 0;) sha.update(buf, 0, n);
        }
        require(HexFormat.of().formatHex(sha.digest()).equals(
            "0f01cc004b8eb62b92ba6be85ed05a248ba0d2f78af94c4949b313eccfb4c157"),
            "Model changed during update");
        android.util.Log.i("LunaQA","MODEL_SHA256_PRESERVED_AFTER_UPGRADE");
        Intent launch = new Intent().setClassName(ctx.getPackageName(), "org.luna.autonoma.MainActivity")
            .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        Activity app = startActivitySync(launch);
        String question = "¿De qué color es el cielo despejado durante el día? Responde en una frase.";
        try {
            send(app, question);
            awaitModelAnswer(app, ctx, question, "azul");
        } finally {
            runOnMainSync(app::finish);
            waitForIdleSync();
        }
    }

    private void awaitModelAnswer(Activity app, Context ctx, String question, String expected) throws Exception {
        Class<?> storeClass = ctx.getClassLoader().loadClass("org.luna.autonoma.LocalStore");
        Method recent = storeClass.getMethod("recent", int.class);
        Method close = storeClass.getMethod("close");
        var status = app.getClass().getDeclaredField("status");
        status.setAccessible(true);
        var button = app.getClass().getDeclaredField("send");
        button.setAccessible(true);
        TextView statusView = (TextView) status.get(app);
        Button sendView = (Button) button.get(app);
        AtomicReference<String> result = new AtomicReference<>();
        Pattern answerWord = Pattern.compile("\\b" + expected + "\\b");
        for (int i = 0; i < 180; i++) {
            Object store = storeClass.getConstructor(Context.class).newInstance(ctx);
            try {
                for (Object turn : (List<?>) recent.invoke(store, 20)) {
                    String prompt = (String) turn.getClass().getField("prompt").get(turn);
                    if (!question.equals(prompt)) continue;
                    String answer = (String) turn.getClass().getField("reply").get(turn);
                    require(answerWord.matcher(answer.toLowerCase(Locale.ROOT)).find(),
                        "Wrong offline model response: " + answer);
                    return;
                }
            } finally {
                close.invoke(store);
            }
            runOnMainSync(() -> {
                if (sendView.isEnabled()) result.set(statusView.getText().toString());
            });
            if (result.get() != null) {
                // A completed send may have persisted between the query and the UI callback.
                // Recheck on the next pass before classifying a stable error.
                String statusText = result.get();
                if (statusText.startsWith("No ") || statusText.startsWith("Para abrir")
                        || statusText.startsWith("Este teléfono") || statusText.startsWith("Batería")
                        || statusText.startsWith("El móvil") || statusText.startsWith("Prepara")) {
                    throw new AssertionError("Persisted Qwen file passed; app status: " + statusText);
                }
            }
            Thread.sleep(500);
        }
        runOnMainSync(() -> result.set(statusView.getText().toString()));
        throw new AssertionError("Persisted Qwen file passed; no reply in 90 seconds. App status: " + result.get());
    }

    private void exercise() throws Exception {
        Context ctx = getTargetContext();
        Class<?> storeClass = ctx.getClassLoader().loadClass("org.luna.autonoma.LocalStore");
        Method recent = storeClass.getMethod("recent", int.class);
        Method restore = storeClass.getMethod("restoreEncrypted", java.io.InputStream.class, char[].class);
        Method close = storeClass.getMethod("close");
        Object store = storeClass.getConstructor(Context.class).newInstance(ctx);
        byte[] backup = makeBackup();
        List<String> before;
        try {
            before = replies(recent, store);
            require(before.stream().anyMatch(x -> x.startsWith("Hoy es ")), "Previous offline turn missing");
            require(!before.contains(TEST_REPLY), "The test destination is not clean");
            expectRejected(restore, store, backup, "wrong-synthetic-password".toCharArray());
            byte[] corrupted = backup.clone();
            corrupted[corrupted.length - 1] ^= 1;
            expectRejected(restore, store, corrupted, TEST_PASSWORD);
            require(replies(recent, store).equals(before), "Failed import modified history");
            restore.invoke(store, new ByteArrayInputStream(backup), TEST_PASSWORD);
            restore.invoke(store, new ByteArrayInputStream(backup), TEST_PASSWORD);
        } finally {
            close.invoke(store);
        }
        Object reopened = storeClass.getConstructor(Context.class).newInstance(ctx);
        try {
            before.add(TEST_REPLY);
            require(replies(recent, reopened).equals(before), "Expected history after restore/reopen");
        } finally {
            close.invoke(reopened);
        }
    }

    private void overlap(String phase) throws Exception {
        Context ctx = getTargetContext();
        Class<?> type = ctx.getClassLoader().loadClass("org.luna.autonoma.LocalStore");
        Method recent = type.getMethod("recent", int.class);
        Method restore = type.getMethod("restoreEncrypted", java.io.InputStream.class, char[].class);
        Method close = type.getMethod("close");
        Method add = type.getMethod("add", String.class, String.class);
        Method export = type.getMethod("exportEncrypted", java.io.OutputStream.class, char[].class);
        String oldId = "3570eed8-19b0-4b85-99f6-456a87b15571";
        String[] old = {oldId, "Medidas antiguas", "Valores antiguos"};
        String[] newer = {"d4fa5b63-4105-46fa-a9b9-b1966869876e", "Otro turno antiguo", "Segundo turno"};
        String[] shared = {"7a908cec-0cd6-465e-9216-afb268d6e5d7", "Turno común", "Respuesta común"};
        String live = "Medida vigente: 38 m²";
        Object store = type.getConstructor(Context.class).newInstance(ctx);
        ByteArrayOutputStream exported = new ByteArrayOutputStream();
        List<String> expected = List.of(old[2], newer[2], shared[2], live);
        try {
            if ("overlap_reopened".equals(phase)) {
                require(replies(recent, store).equals(expected), "Wrong history after Android process restart");
                List<?> route = (List<?>) recent.invoke(store, 2);
                require(route.size() == 2 && live.equals(route.get(1).getClass().getField("reply").get(route.get(1))),
                    "Recent context no longer ends with the live turn");
                export.invoke(store, exported, TEST_PASSWORD);
            } else {
                if ("overlap_seed".equals(phase) || "overlap_broken".equals(phase)) {
                    require(replies(recent, store).isEmpty(), "Synthetic destination not empty");
                    restore.invoke(store, new ByteArrayInputStream(makeBackup(shared)), TEST_PASSWORD);
                    add.invoke(store, "Medidas vigentes", live);
                }
                require(replies(recent, store).equals(List.of(shared[2], live)),
                    "Seeded live turns missing or changed");
                if ("overlap_seed".equals(phase)) return;
                byte[] backup = makeBackup(old, newer, shared);
                for (int i = 0; i < 2; i++) {
                    restore.invoke(store, new ByteArrayInputStream(backup), TEST_PASSWORD);
                }
                List<String> after = replies(recent, store);
                if ("overlap_broken".equals(phase)) {
                    require(after.equals(List.of(shared[2], live, old[2], newer[2])),
                        "Exact released APK did not reproduce the chronology symptom");
                    return;
                }
                require(after.equals(expected), "Historical import displaced a live turn");
                String[] newBeforeCollision = {UUID.randomUUID().toString(), "No conservar", "No conservar"};
                String[] collision = {shared[0], shared[1], "Different content"};
                try {
                    restore.invoke(store, new ByteArrayInputStream(makeBackup(newBeforeCollision, collision)), TEST_PASSWORD);
                    throw new AssertionError("Conflicting UUID accepted");
                } catch (InvocationTargetException rejected) {
                    require(rejected.getCause() instanceof java.io.IOException, "Unexpected conflict failure");
                }
                require(replies(recent, store).equals(expected), "Conflict did not roll back whole import");
            }
        } finally {
            close.invoke(store);
        }
        if ("overlap_reopened".equals(phase)) {
            require(ctx.deleteDatabase("luna-local.db"), "Cannot reset isolated test database");
            Object empty = type.getConstructor(Context.class).newInstance(ctx);
            try {
                byte[] backup = exported.toByteArray();
                restore.invoke(empty, new ByteArrayInputStream(backup), TEST_PASSWORD);
                require(replies(recent, empty).equals(expected), "Empty-store restore changed export order");
                restore.invoke(empty, new ByteArrayInputStream(backup), TEST_PASSWORD);
                require(replies(recent, empty).equals(expected), "UUIDs not preserved by export and restore");
                add.invoke(empty, "Nueva instrucción", "Nueva");
                require(replies(recent, empty).equals(List.of(old[2], newer[2], shared[2], live, "Nueva")),
                    "New live writes are not recent");
            } finally {
                close.invoke(empty);
            }
        }
    }

    private static void expectRejected(Method restore, Object store, byte[] backup, char[] password)
            throws Exception {
        try {
            restore.invoke(store, new ByteArrayInputStream(backup), password);
            throw new AssertionError("Invalid input accepted");
        } catch (InvocationTargetException rejected) {
            require(rejected.getCause() instanceof java.security.GeneralSecurityException,
                "Unexpected rejection: " + rejected.getCause().getClass().getSimpleName());
        }
    }

    private static List<String> replies(Method recent, Object store) throws Exception {
        List<String> res = new ArrayList<>();
        for (Object turn : (List<?>) recent.invoke(store, 20)) {
            res.add((String) turn.getClass().getField("reply").get(turn));
        }
        return res;
    }

    private static byte[] makeBackup() throws Exception {
        return makeBackup(new String[]{UUID.randomUUID().toString(), TEST_PROMPT, TEST_REPLY});
    }

    private static byte[] makeBackup(String[]... turns) throws Exception {
        ByteArrayOutputStream plain = new ByteArrayOutputStream();
        try (DataOutputStream out = new DataOutputStream(plain)) {
            for (String[] turn : turns) {
                out.writeByte(1);
                out.write(turn[0].getBytes(StandardCharsets.US_ASCII));
                for (int i = 1; i < 3; i++) {
                    byte[] bytes = turn[i].getBytes(StandardCharsets.UTF_8);
                    out.writeInt(bytes.length);
                    out.write(bytes);
                }
            }
            out.writeByte(0);
        }
        byte[] magic = {'L','U','N','A','A','U','T',1};
        byte[] salt = new byte[16], nonce = new byte[12];
        SecureRandom rng = new SecureRandom();
        rng.nextBytes(salt);
        rng.nextBytes(nonce);
        PBEKeySpec spec = new PBEKeySpec(TEST_PASSWORD, salt, 600_000, 256);
        byte[] key = SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256").generateSecret(spec).getEncoded();
        try {
            Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
            cipher.init(Cipher.ENCRYPT_MODE, new SecretKeySpec(key, "AES"), new GCMParameterSpec(128, nonce));
            cipher.updateAAD(magic);
            ByteArrayOutputStream fixture = new ByteArrayOutputStream();
            fixture.write(magic);
            fixture.write(salt);
            fixture.write(nonce);
            fixture.write(cipher.doFinal(plain.toByteArray()));
            return fixture.toByteArray();
        } finally {
            spec.clearPassword();
            Arrays.fill(key, (byte) 0);
        }
    }

    private static void require(boolean ok, String failure) {
        if (!ok) throw new AssertionError(failure);
    }
}
