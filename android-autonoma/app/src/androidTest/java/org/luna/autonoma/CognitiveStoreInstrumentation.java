package org.luna.autonoma;

import android.app.Activity;
import android.app.Instrumentation;
import android.content.Context;
import android.os.Bundle;
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.util.Arrays;
import java.util.List;
import java.util.UUID;

/** Run only on an isolated test device. Always uses random fixture database names. */
public final class CognitiveStoreInstrumentation extends Instrumentation {
    private static void require(boolean value, String test) {
        if (!value) throw new AssertionError(test);
    }

    private boolean assetOnly, compareAsset;
    @Override public void onCreate(Bundle args) {
        super.onCreate(args);
        assetOnly = args != null && "true".equals(args.getString("assetOnly"));
        compareAsset = args != null && "true".equals(args.getString("compareAsset"));
        start();
    }

    @Override public void onStart() {
        if (compareAsset) { compareAssets(); return; }
        if (assetOnly) { testEmbeddedAsset(); return; }
        Bundle result = new Bundle();
        int code = Activity.RESULT_CANCELED;
        Context context = getTargetContext().getApplicationContext();
        String source = "cognitive-fixture-" + UUID.randomUUID();
        String restored = "cognitive-fixture-" + UUID.randomUUID();
        char[] testPassword = "SYNTHETIC-only-2026-password".toCharArray();
        try {
            byte[] copy;
            String name = "Përshëndetje, Luna 🌙";
            try (LocalStore first = new LocalStore(context, source)) {
                first.add("mensaje antiguo", "no está en el contexto corto");
                first.add(name, "Hola. El historial es local.");
                first.add("Para el cálculo usa 19 metros.", "De acuerdo.");
                ByteArrayOutputStream out = new ByteArrayOutputStream();
                first.exportEncrypted(out, testPassword);
                copy = out.toByteArray();
            }
            try (LocalStore reopened = new LocalStore(context, source)) {
                List<LocalStore.Turn> visible = reopened.recent(40);
                require(visible.size() == 3 && name.equals(visible.get(1).prompt), "persist after reopen");
                List<String[]> window = reopened.recentContext();
                require(window.size() == 2 && name.equals(window.get(0)[0]), "recent context order");
                String question = "¿Qué medida te di?";
                String rendered = LunaContext.prompt(question, window);
                require(rendered.contains("19 metros") && !rendered.contains("mensaje antiguo")
                    && rendered.endsWith(question), "context continuity and isolation");
                String longPrompt = LunaContext.prompt("🌙".repeat(2200), window);
                require(longPrompt.codePointCount(0, longPrompt.length()) < 2400, "Unicode context bound");
            }
            require(!new String(copy, StandardCharsets.ISO_8859_1).contains("19 metros"), "no plaintext backup");
            try (LocalStore destination = new LocalStore(context, restored)) {
                destination.add("entrada existente", "no sobrescribir");
                destination.restoreEncrypted(new ByteArrayInputStream(copy), testPassword);
                destination.restoreEncrypted(new ByteArrayInputStream(copy), testPassword);
                byte[] tampered = copy.clone(); tampered[tampered.length - 1] ^= 1;
                try {
                    destination.restoreEncrypted(new ByteArrayInputStream(tampered), testPassword);
                    throw new AssertionError("tampered backup accepted");
                } catch (GeneralSecurityException expected) { }
                List<LocalStore.Turn> all = destination.recent(40);
                require(all.size() == 4 && "entrada existente".equals(all.get(3).prompt)
                    && name.equals(all.get(1).prompt), "authenticated merge and preservation");
            }
            result.putString("stream", "\nOK: SQLite Android reopen, bounded context, encrypted backup, dedup and tamper rejection.\n");
            code = Activity.RESULT_OK;
        } catch (Exception | AssertionError error) {
            result.putString("stream", "\nFAILED: " + error + "\n");
        } finally {
            Arrays.fill(testPassword, '\0');
            context.deleteDatabase(source);
            context.deleteDatabase(restored);
        }
        finish(code, result);
    }
    private void compareAssets() {
        Bundle result = new Bundle();
        int code = Activity.RESULT_CANCELED;
        java.io.File copied = null;
        long handle = 0;
        try {
            Context c = getTargetContext().getApplicationContext();
            var folder = new java.io.File(c.getFilesDir(), "luna-gguf");
            require(BuildConfig.DEBUG && BuildConfig.LUNA_DIRECT_ASSET_QA && !folder.exists(),
                "comparison requires a disposable no-cache fixture");
            var asset = new BundledGguf(c);
            BundledGguf.ensureLibrary();
            handle = BundledGguf.newFlag();
            long start = android.os.SystemClock.elapsedRealtime();
            copied = asset.materialize(() -> {});
            require(copied.length() == BundledGguf.MODEL_BYTES, "verified fixture copy");
            android.util.Log.i("LunaAssetQA", "copy_fixture_ms=" + (android.os.SystemClock.elapsedRealtime() - start));
            final String prompt =
                "Historial citado: mi nombre secreto es Mariela.\nSolicitud: ¿Cuál es mi nombre? Responde solo el nombre.";
            String reference = null;
            boolean[] direct = {true, false, false, true};
            for (int i = 0; i < direct.length; i++) {
                android.util.Log.i("LunaAssetQA", "sample=" + (i + 1) + " mode=" + (direct[i] ? "direct" : "copied"));
                String reply = direct[i] ? asset.inferAssetQa(prompt, () -> 2, handle, () -> {})
                    : BundledGguf.inferCopiedQa(copied, prompt, 2, handle);
                require(reply.matches("(?i)Mariela\\.?"), "both routes must recover the synthetic name");
                if (reference == null) reference = reply;
                require(reply.equals(reference), "routes must produce byte-identical answers");
            }
            result.putString("result", "luna_android_asset_abba_same_reply=PASS");
            code = Activity.RESULT_OK;
        } catch (Exception | AssertionError | LinkageError error) {
            result.putString("result", "luna_android_asset_abba_same_reply=FAIL " + error);
        } finally {
            if (handle != 0) BundledGguf.releaseFlag(handle);
            if (copied != null) {
                try {
                    java.nio.file.Files.delete(copied.toPath());
                    java.nio.file.Files.delete(copied.getParentFile().toPath());
                } catch (java.io.IOException error) {
                    result.putString("cleanup", "QA fixture cleanup failed");
                    code = Activity.RESULT_CANCELED;
                }
            }
        }
        finish(code, result);
    }

    private void testEmbeddedAsset() {
        Bundle result = new Bundle();
        int code = Activity.RESULT_CANCELED;
        long handle = 0;
        try {
            Context c = getTargetContext().getApplicationContext();
            var modelFolder = new java.io.File(c.getFilesDir(), "luna-gguf");
            require(!modelFolder.exists(), "use a fresh local fixture");
            BundledGguf.ensureLibrary();
            handle = BundledGguf.newFlag();
            var out = new BundledGguf(c).inferAssetQa(
                "Historial citado: mi nombre secreto es Mariela.\nSolicitud: ¿Cuál es mi nombre? Responde solo el nombre.",
                () -> 2, handle, () -> {});
            require(out.contains("Mariela"), "real bound model response");
            require(!modelFolder.exists(), "must not create a second model copy");
            require(BuildConfig.LUNA_DIRECT_ASSET_QA, "opt-in debug route not enabled");
            try (LocalEngine engine = new LocalEngine(c)) {
                var stages = new java.util.ArrayList<LocalEngine.Stage>();
                boolean cancelled = false;
                try {
                    engine.generateBundled("Solicitud sintética", stage -> {
                        if (stage == LocalEngine.Stage.OPENING) engine.cancel();
                    });
                } catch (java.util.concurrent.CancellationException expected) { cancelled = true; }
                require(cancelled, "cancel before asset verification should end the request");
                out = engine.generateBundled(
                    "Historial citado: mi color preferido es violeta.\nSolicitud: ¿Cuál es mi color preferido?",
                    stages::add);
                require(out.toLowerCase(java.util.Locale.ROOT).contains("violeta"), "native route must recall supplied context");
                require(stages.equals(List.of(LocalEngine.Stage.OPENING, LocalEngine.Stage.GENERATING,
                    LocalEngine.Stage.CLOSING)), "unexpected progress stages");
                require(!modelFolder.exists(), "LocalEngine must not materialize an aligned APK asset");
            }
            result.putString("result", "luna_android_asset_descriptor_no_copy=PASS");
            result.putString("route", "luna_android_asset_normal_engine_route_cancel_no_copy=PASS");
            code = Activity.RESULT_OK;
        } catch (Exception | AssertionError | LinkageError error) {
            result.putString("result", "luna_android_asset_descriptor_no_copy=FAIL " + error);
        } finally {
            if (handle != 0) BundledGguf.releaseFlag(handle);
            finish(code, result);
        }
    }

}
