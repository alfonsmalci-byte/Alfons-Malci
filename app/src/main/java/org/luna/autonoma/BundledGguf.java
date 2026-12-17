package org.luna.autonoma;

import android.content.Context;
import android.content.res.AssetFileDescriptor;
import android.os.Build;

import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.StandardCopyOption;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.Arrays;

final class BundledGguf {
    static final long MODEL_BYTES = 491400032L;
    static final String MODEL_LABEL = "Qwen2.5 0.5B · GGUF Q4_K_M";
    private static final String ASSET = "luna-cognitive/qwen2.5-0.5b-instruct-q4_k_m.gguf";
    private static final String NAME = "qwen2.5-q4_k_m-74a4da8c.gguf";
    private static final byte[] SHA256 = parseDigest(
        "74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db");

    private final Context context;
    private File verified;

    BundledGguf(Context context) { this.context = context; }

    private static byte[] parseDigest(String hex) {
        byte[] bytes = new byte[32];
        for (int i = 0; i < bytes.length; i++) bytes[i] = (byte) Integer.parseInt(hex.substring(i * 2, i * 2 + 2), 16);
        return bytes;
    }

    boolean available() {
        if (!BuildConfig.LUNA_COGNITIVE) return false;
        // x86_64 is a CI-only emulator variant; production ABI is kept arm64-v8a.
        var abis = Arrays.asList(Build.SUPPORTED_64_BIT_ABIS);
        if (!abis.contains("arm64-v8a") && !abis.contains("x86_64")) return false;
        try (AssetFileDescriptor model = context.getAssets().openFd(ASSET)) {
            return model.getLength() == MODEL_BYTES;
        } catch (IOException absent) {
            return false;
        }
    }

    File materialize(Runnable checkCancelled) throws IOException {
        if (!available()) throw new IOException("Este APK no contiene un GGUF local compatible.");
        File root = new File(context.getFilesDir(), "luna-gguf");
        if (!root.isDirectory() && !root.mkdirs()) throw new IOException("No se pudo preparar el espacio privado.");
        File destination = new File(root, NAME);
        if (destination.equals(verified) && destination.length() == MODEL_BYTES && destination.isFile()) return destination;
        if (destination.isFile() && destination.length() == MODEL_BYTES) {
            try (InputStream existing = Files.newInputStream(destination.toPath())) {
                if (transfer(existing, null, checkCancelled)) return verified = destination;
            }
        }
        if (root.getUsableSpace() < MODEL_BYTES + 32L * 1024 * 1024) {
            throw new IOException("No hay espacio privado suficiente para preparar el GGUF incluido.");
        }

        // Copy only the pinned asset, never a user/model download. Publish only verified bytes.
        File temporary = File.createTempFile("luna-cognitive-", ".tmp", root);
        try {
            try (var source = context.getAssets().open(ASSET);
                 var result = new FileOutputStream(temporary)) {
                if (!transfer(source, result, checkCancelled)) {
                    throw new IOException("La copia no coincide con el GGUF incluido.");
                }
                result.getFD().sync();
            }
            checkCancelled.run();
            Files.move(temporary.toPath(), destination.toPath(), StandardCopyOption.ATOMIC_MOVE,
                       StandardCopyOption.REPLACE_EXISTING);
            return verified = destination;
        } finally {
            // Only our staging file is removed; old LiteRT models and user data are untouched.
            Files.deleteIfExists(temporary.toPath());
        }
    }

    private static boolean transfer(InputStream input, FileOutputStream output,
                                    Runnable checkCancelled) throws IOException {
        final MessageDigest hash;
        try { hash = MessageDigest.getInstance("SHA-256"); }
        catch (NoSuchAlgorithmException impossible) { throw new IOException("SHA-256 no disponible."); }
        byte[] buffer = new byte[64 * 1024];
        long count = 0;
        for (int n; (n = input.read(buffer)) != -1; ) {
            checkCancelled.run();
            count += n;
            if (count > MODEL_BYTES) return false;
            hash.update(buffer, 0, n);
            if (output != null) output.write(buffer, 0, n);
        }
        return count == MODEL_BYTES && MessageDigest.isEqual(hash.digest(), SHA256);
    }

    private static boolean directAssetEnabled() {
        return (BuildConfig.DEBUG && BuildConfig.LUNA_DIRECT_ASSET_QA)
            || (!BuildConfig.DEBUG && BuildConfig.LUNA_DIRECT_ASSET_RELEASE_CANDIDATE);
    }

    /** Cheap structural gate; hash verification is required separately for each inference. */
    boolean alignedAssetQa() {
        if (!directAssetEnabled() || !available()) return false;
        try (AssetFileDescriptor model = context.getAssets().openFd(ASSET)) {
            long start = model.getStartOffset();
            return model.getLength() == MODEL_BYTES && start > 0 && start % 64 == 0;
        } catch (IOException absent) {
            return false;
        }
    }

    interface ThreadBudget { int check() throws IOException; }

    String inferAssetQa(String prompt, ThreadBudget budget, long flag, Runnable checkCancelled) throws IOException {
        if ((!BuildConfig.DEBUG && !directAssetEnabled()) || !available()) throw new IOException("Modelo local directo no disponible.");
        final long verifying = android.os.SystemClock.elapsedRealtime();
        try (AssetFileDescriptor model = context.getAssets().openFd(ASSET);
             InputStream slice = model.createInputStream()) {
            if (model.getLength() != MODEL_BYTES || model.getStartOffset() <= 0 ||
                model.getStartOffset() % 64 != 0 || !transfer(slice, null, checkCancelled)) {
                throw new IOException("Entrada del modelo no alineada o no verificada.");
            }
            checkCancelled.run();
            if (BuildConfig.LUNA_DIRECT_ASSET_QA) android.util.Log.i("LunaAssetQA",
                "checksum_ms=" + (android.os.SystemClock.elapsedRealtime() - verifying));
            int threads = budget.check();
            final long generating = android.os.SystemClock.elapsedRealtime();
            try {
                final byte[] out = runAssetQa(model.getParcelFileDescriptor().getFd(), model.getStartOffset(),
                    model.getLength(), prompt.getBytes(StandardCharsets.UTF_8), threads, flag,
                    BuildConfig.DEBUG && BuildConfig.LUNA_DIRECT_ASSET_QA);
                return new String(out, StandardCharsets.UTF_8).strip();
            } finally {
                if (BuildConfig.LUNA_DIRECT_ASSET_QA) android.util.Log.i("LunaAssetQA",
                    "native_ms=" + (android.os.SystemClock.elapsedRealtime() - generating) + " threads=" + threads);
            }
        }
    }

    private static native byte[] runAssetQa(int fd, long start, long size, byte[] prompt,
                                            int threads, long flag, boolean traceQa) throws IOException;

    static void ensureLibrary() { System.loadLibrary("luna_gguf_jni"); }

    static String infer(File model, String prompt, int threads, long flag) throws IOException {
        return inferFile(model, prompt, threads, flag, false);
    }

    static String inferCopiedQa(File model, String prompt, int threads, long flag) throws IOException {
        if (!BuildConfig.DEBUG || !BuildConfig.LUNA_DIRECT_ASSET_QA || model.length() != MODEL_BYTES)
            throw new IOException("Prueba de copia no disponible.");
        return inferFile(model, prompt, threads, flag, true);
    }

    private static String inferFile(File model, String prompt, int threads, long flag, boolean traceQa) throws IOException {
        byte[] answer = run(model.getAbsolutePath(), prompt.getBytes(StandardCharsets.UTF_8), threads, flag, traceQa);
        return new String(answer, StandardCharsets.UTF_8).strip();
    }

    static native long newFlag() throws IOException;
    static native void stopFlag(long flag);
    static native void releaseFlag(long flag);
    private static native byte[] run(String file, byte[] prompt, int threads, long flag, boolean traceQa) throws IOException;
}
