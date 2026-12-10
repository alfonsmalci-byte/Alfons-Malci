package org.luna.autonoma;

import android.app.DownloadManager;
import android.content.Context;
import android.content.SharedPreferences;
import android.database.Cursor;
import android.net.Uri;
import android.os.Environment;
import android.os.ParcelFileDescriptor;
import android.os.StatFs;

import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.file.Files;
import java.nio.file.StandardCopyOption;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.UUID;
import java.util.concurrent.atomic.AtomicBoolean;

/** One approved, pinned model download. No accounts, arbitrary endpoints or usage data. */
public final class ModelDownloads {
    public static final long MODEL_BYTES = 647_377_840L;
    public static final String MODEL_FILENAME = "Qwen2_0.5B_Instruct.litertlm";
    private static final String URL = "https://huggingface.co/litert-community/Qwen2-0.5B-Instruct"
            + "/resolve/6412f2b6afabca3cc299dcac80740dc856ef298d/" + MODEL_FILENAME;
    private static final String SHA256 = "0f01cc004b8eb62b92ba6be85ed05a248ba0d2f78af94c4949b313eccfb4c157";
    private static final String ID = "android_download_id";
    private static final long STORAGE_HEADROOM = 64L * 1024 * 1024;
    private static final Object LOCK = new Object();
    private static final AtomicBoolean INSTALLING = new AtomicBoolean();
    private final Context app;
    private final DownloadManager manager;
    private final SharedPreferences preferences;

    public enum Kind { IDLE, QUEUED, DOWNLOADING, PAUSED, READY, FAILED, INSTALLED }

    public static final class State {
        public final Kind kind;
        public final long downloadedBytes;
        public final long totalBytes;
        public final String message;
        State(Kind kind, long downloaded, String message) {
            this.kind = kind;
            this.downloadedBytes = Math.max(0, Math.min(downloaded, MODEL_BYTES));
            this.totalBytes = MODEL_BYTES;
            this.message = message;
        }
    }

    public ModelDownloads(Context context) {
        app = context.getApplicationContext();
        manager = app.getSystemService(DownloadManager.class);
        preferences = app.getSharedPreferences("luna_model_download", Context.MODE_PRIVATE);
    }

    public File modelFile() { return new File(app.getFilesDir(), "qwen2-05b.litertlm"); }

    private boolean installed() {
        File model = modelFile();
        return model.isFile() && model.length() == MODEL_BYTES;
    }

    public boolean supported() {
        return android.os.Process.is64Bit()
                && java.util.Arrays.stream(android.os.Build.SUPPORTED_64_BIT_ABIS)
                    .anyMatch(abi -> "arm64-v8a".equals(abi) || "x86_64".equals(abi));
    }

    /**
     * Call once per explicit approval. A queued job is never silently duplicated.
     * Returns -1 if a model is already installed. No retry if the user did not approve.
     */
    public long enqueue() throws IOException {
        synchronized (LOCK) {
            if (installed()) return -1L;
            if (!supported()) throw new IOException("Este teléfono no admite el motor local de 64 bits.");
            if (manager == null) throw new IOException("Android no tiene un gestor de descargas disponible.");
            long previous = preferences.getLong(ID, -1L);
            File stage = app.getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS);
            if (stage == null || !stage.isDirectory()) {
                throw new IOException("El almacenamiento para descargas no está disponible.");
            }
            try {
                if (previous >= 0) {
                    State old = query(previous);
                    if (old.kind != Kind.FAILED) return previous;
                    manager.remove(previous);
                    if (!preferences.edit().remove(ID).commit()) {
                        throw new IOException("No pude guardar el estado del gestor de descargas.");
                    }
                }
                // During SHA-256 verification both the staging and the private copy exist.
                long reserve = 2L * MODEL_BYTES + STORAGE_HEADROOM;
                if (available(stage) < reserve || available(app.getFilesDir()) < reserve) {
                    throw new IOException("Deja al menos 1,4 GB libres para preparar el modelo.");
                }
                DownloadManager.Request request = new DownloadManager.Request(Uri.parse(URL))
                        .setTitle("Modelo local de Luna")
                        .setDescription("Qwen2 0.5B • 647 MB • conexión sin medición")
                        .setMimeType("application/octet-stream")
                        .setAllowedOverMetered(false)
                        .setAllowedOverRoaming(false)
                        .setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE)
                        .setDestinationInExternalFilesDir(app, Environment.DIRECTORY_DOWNLOADS,
                                "luna-model-" + UUID.randomUUID().toString() + ".part");
                long id = manager.enqueue(request);
                if (id < 0) throw new IOException("Android no pudo iniciar la descarga.");
                if (!preferences.edit().putLong(ID, id).commit()) {
                    manager.remove(id);
                    throw new IOException("No pude guardar el estado de la descarga.");
                }
                return id;
            } catch (IllegalArgumentException | IllegalStateException | SecurityException error) {
                throw new IOException("El gestor de descargas de Android no está disponible.");
            }
        }
    }

    public State poll() {
        synchronized (LOCK) {
            if (installed()) return new State(Kind.INSTALLED, MODEL_BYTES, "Modelo listo sin Internet.");
            long id = preferences.getLong(ID, -1L);
            if (id < 0) return new State(Kind.IDLE, 0, "Aún no se ha descargado el modelo.");
            if (manager == null) return new State(Kind.FAILED, 0, "Descargas de Android no disponible.");
            try {
                return query(id);
            } catch (IllegalArgumentException | IllegalStateException | SecurityException error) {
                // A temporary query problem must not authorize duplicate transport.
                return new State(Kind.PAUSED, 0, "Esperando al gestor de descargas de Android.");
            }
        }
    }

    private State query(long id) {
        try (Cursor c = manager.query(new DownloadManager.Query().setFilterById(id))) {
            if (c == null) return new State(Kind.PAUSED, 0, "Esperando al gestor de descargas de Android.");
            if (!c.moveToFirst()) return new State(Kind.FAILED, 0, "Android ya no encuentra la descarga.");
            int st = c.getInt(c.getColumnIndexOrThrow(DownloadManager.COLUMN_STATUS));
            long done = c.getLong(c.getColumnIndexOrThrow(DownloadManager.COLUMN_BYTES_DOWNLOADED_SO_FAR));
            if (st == DownloadManager.STATUS_SUCCESSFUL) {
                return new State(Kind.READY, done, "Descarga completa. Falta verificar el archivo.");
            }
            if (st == DownloadManager.STATUS_FAILED) {
                int reason = c.getInt(c.getColumnIndexOrThrow(DownloadManager.COLUMN_REASON));
                return new State(Kind.FAILED, done, reason == DownloadManager.ERROR_INSUFFICIENT_SPACE
                        ? "No hay espacio suficiente para la descarga."
                        : "Android no pudo descargar el modelo. Puedes reintentarlo.");
            }
            if (st == DownloadManager.STATUS_RUNNING) {
                return new State(Kind.DOWNLOADING, done, "Descargando el modelo…");
            }
            if (st == DownloadManager.STATUS_PAUSED) {
                return new State(Kind.PAUSED, done, "Esperando una conexión sin medición o un reintento de Android.");
            }
            return new State(Kind.QUEUED, done, "Descarga en cola. Solo se permite una conexión sin medición.");
        }
    }

    /**
     * Verify/copy only on a worker; polling never waits for the 647 MB copy.
     * The old file stays in place until the completed verified file is atomically installed.
     */
    public File install() throws IOException {
        if (!INSTALLING.compareAndSet(false, true)) throw new IOException("Ya se está verificando el modelo.");
        long id = -1;
        File temp = null;
        try {
            synchronized (LOCK) {
                if (installed()) return modelFile();
                id = preferences.getLong(ID, -1L);
                if (manager == null || id < 0 || query(id).kind != Kind.READY) {
                    throw new IOException("La descarga no está lista.");
                }
            }
            if (available(app.getFilesDir()) < MODEL_BYTES + STORAGE_HEADROOM) {
                throw new IOException("No hay espacio para verificar el modelo; la descarga sigue guardada.");
            }
            temp = File.createTempFile("luna-model-", ".partial", app.getFilesDir());
            MessageDigest digest = MessageDigest.getInstance("SHA-256");
            long count = 0;
            ParcelFileDescriptor fd = manager.openDownloadedFile(id);
            if (fd == null) throw new IOException("Android no pudo abrir el archivo descargado.");
            try (InputStream in = new ParcelFileDescriptor.AutoCloseInputStream(fd);
                    FileOutputStream out = new FileOutputStream(temp)) {
                byte[] chunk = new byte[128 * 1024];
                int n;
                while ((n = in.read(chunk)) != -1) {
                    if (Thread.currentThread().isInterrupted() || preferences.getLong(ID, -1L) != id) {
                        throw new IOException("Verificación cancelada.");
                    }
                    count += n;
                    if (count > MODEL_BYTES) throw new InvalidModel();
                    digest.update(chunk, 0, n);
                    out.write(chunk, 0, n);
                }
                if (count != MODEL_BYTES || !MessageDigest.isEqual(digest.digest(), expectedHash())) {
                    throw new InvalidModel();
                }
                out.getFD().sync();
            }
            synchronized (LOCK) {
                if (preferences.getLong(ID, -1L) != id) throw new IOException("Verificación cancelada.");
                // A parallel SAF import may already have supplied the same verified model.
                if (!installed()) {
                    Files.move(temp.toPath(), modelFile().toPath(),
                            StandardCopyOption.ATOMIC_MOVE, StandardCopyOption.REPLACE_EXISTING);
                }
                purge(id);
            }
            return modelFile();
        } catch (InvalidModel error) {
            synchronized (LOCK) {
                if (id >= 0 && preferences.getLong(ID, -1L) == id) purge(id);
            }
            throw new IOException("La descarga no coincide con el modelo oficial. No se instaló.");
        } catch (NoSuchAlgorithmException | IllegalArgumentException | IllegalStateException | SecurityException error) {
            throw new IOException("No pude verificar la descarga. El modelo anterior no se reemplazó.");
        } finally {
            if (temp != null && temp.isFile()) temp.delete();
            INSTALLING.set(false);
        }
    }

    public void cancel() {
        synchronized (LOCK) {
            long id = preferences.getLong(ID, -1L);
            if (id >= 0) purge(id);
        }
    }

    private void purge(long id) {
        preferences.edit().remove(ID).commit();
        if (manager == null) return;
        try { manager.remove(id); }
        catch (IllegalArgumentException | IllegalStateException | SecurityException ignored) {
            // The download entry may already be gone. An installed model is private and unaffected.
        }
    }

    private static long available(File directory) { return new StatFs(directory.getPath()).getAvailableBytes(); }

    private static byte[] expectedHash() {
        byte[] bytes = new byte[32];
        for (int i = 0; i < bytes.length; i++) {
            bytes[i] = (byte) Integer.parseInt(SHA256.substring(i * 2, i * 2 + 2), 16);
        }
        return bytes;
    }

    private static final class InvalidModel extends IOException {}
}
