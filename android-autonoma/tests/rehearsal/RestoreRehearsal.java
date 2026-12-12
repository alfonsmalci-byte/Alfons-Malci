package org.luna.rehearsal;

import android.app.Activity;
import android.app.Instrumentation;
import android.content.Context;
import android.content.Intent;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.EditText;
import android.os.Bundle;
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.DataOutputStream;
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
            } else {
                exercise();
            }
            report.putString("luna_restore", "PASS");
            finish(Activity.RESULT_OK, report);
        } catch (Throwable failure) {
            report.putString("luna_restore", "FAIL");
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
        ByteArrayOutputStream plain = new ByteArrayOutputStream();
        try (DataOutputStream out = new DataOutputStream(plain)) {
            out.writeByte(1);
            out.write(UUID.randomUUID().toString().getBytes(StandardCharsets.US_ASCII));
            for (String value : new String[]{TEST_PROMPT, TEST_REPLY}) {
                byte[] bytes = value.getBytes(StandardCharsets.UTF_8);
                out.writeInt(bytes.length);
                out.write(bytes);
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
