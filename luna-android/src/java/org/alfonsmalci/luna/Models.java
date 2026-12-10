package org.alfonsmalci.luna;

import android.app.ActivityManager;
import android.content.Context;
import android.os.StatFs;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.nio.file.Files;
import java.nio.file.StandardCopyOption;
import java.security.MessageDigest;
import java.util.Locale;
import java.util.function.IntConsumer;

final class Models {
    static final long MIB = 1024 * 1024;
    static final Model LIGHT = new Model("0.5", 491400032L, "74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db");
    static final Model LARGE = new Model("1.5", 1117320736L, "6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e");
    record Model(String size, long bytes, String sha256) {
        String name() { return "qwen2.5-" + size + "b-instruct-q4_k_m.gguf"; }
        String url() { return "https://huggingface.co/Qwen/Qwen2.5-" + size + "B-Instruct-GGUF/resolve/main/" + name(); }
    }

    static ActivityManager.MemoryInfo memory(Context context) {
        ActivityManager.MemoryInfo info = new ActivityManager.MemoryInfo();
        context.getSystemService(ActivityManager.class).getMemoryInfo(info);
        return info;
    }

    static Model recommended(Context context) {
        ActivityManager.MemoryInfo info = memory(context);
        return info.totalMem >= 5500 * MIB && info.availMem >= 2200 * MIB ? LARGE : LIGHT;
    }

    static void download(Context context, Model model, File target, IntConsumer progress) throws Exception {
        HttpURLConnection connection = Net.open(model.url());
        for (int i = 0; i < 5; i++) {
            int code = connection.getResponseCode();
            if (code != 301 && code != 302 && code != 307 && code != 308) break;
            String location = connection.getHeaderField("Location");
            java.net.URL next = new java.net.URL(connection.getURL(), location);
            connection.disconnect();
            connection = Net.open(next.toString());
        }
        try {
            if (connection.getResponseCode() != 200) throw new IOException("Descarga fallida, HTTP " + connection.getResponseCode());
            try (InputStream input = connection.getInputStream()) {
                copy(context, input, target, model.bytes(), model.sha256(), progress);
            }
        } finally { connection.disconnect(); }
    }

    static void copy(Context context, InputStream input, File target, long limit, String expected, IntConsumer progress) throws Exception {
        long free = new StatFs(context.getFilesDir().getPath()).getAvailableBytes();
        long maximum = Math.min(limit, free - 128 * MIB);
        if (maximum < 4 || (expected != null && maximum < limit)) throw new IOException("Espacio insuficiente.");
        MessageDigest sha = MessageDigest.getInstance("SHA-256");
        File temp = File.createTempFile("model-", ".part", context.getFilesDir());
        byte[] buffer = new byte[128 * 1024];
        long count = 0;
        int previous = -1;
        try {
            try (FileOutputStream output = new FileOutputStream(temp)) {
                if (input.readNBytes(buffer, 0, 4) != 4 || buffer[0] != 'G' || buffer[1] != 'G' ||
                    buffer[2] != 'U' || buffer[3] != 'F') throw new IOException("Cabecera GGUF inválida.");
                output.write(buffer, 0, 4);
                sha.update(buffer, 0, 4);
                count = 4;
                for (int read; (read = input.read(buffer)) != -1;) {
                    if (Thread.currentThread().isInterrupted()) throw new IOException("Importación interrumpida.");
                    count += read;
                    if (count > maximum) throw new IOException("El archivo excede el límite disponible.");
                    output.write(buffer, 0, read);
                    sha.update(buffer, 0, read);
                    int current = (int) (count * 100 / limit);
                    if (current != previous) progress.accept(current);
                    previous = current;
                }
                output.getFD().sync();
            }
            if (expected != null && (count != limit || !expected.equals(hex(sha.digest())))) {
                throw new IOException("El archivo no coincide con el tamaño o SHA-256 oficial.");
            }
            Files.move(temp.toPath(), target.toPath(), StandardCopyOption.ATOMIC_MOVE, StandardCopyOption.REPLACE_EXISTING);
        } finally { temp.delete(); }
    }

    static String hex(byte[] hash) {
        StringBuilder text = new StringBuilder(hash.length * 2);
        for (byte value : hash) text.append(String.format(Locale.ROOT, "%02x", value & 255));
        return text.toString();
    }
}
