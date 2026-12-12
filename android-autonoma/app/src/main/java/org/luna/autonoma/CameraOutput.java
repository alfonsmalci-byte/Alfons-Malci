package org.luna.autonoma;

import android.content.ClipData;
import android.content.Context;
import android.content.Intent;
import android.net.Uri;
import android.provider.MediaStore;
import androidx.core.content.FileProvider;

import java.io.File;
import java.io.IOException;
import java.util.UUID;
import java.util.regex.Pattern;

/** Owns one temporary camera output. No media-library writes or durable grants. */
final class CameraOutput {
    private static final Pattern NAME = Pattern.compile("luna-[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}\\.jpg");
    private static final int ACCESS = Intent.FLAG_GRANT_READ_URI_PERMISSION
        | Intent.FLAG_GRANT_WRITE_URI_PERMISSION;
    private static final long EXPIRY_MS = 24 * 60 * 60 * 1000L;
    private final File image;
    final Uri uri;

    private CameraOutput(Context ctx, File image) {
        this.image = image;
        uri = FileProvider.getUriForFile(ctx, ctx.getPackageName() + ".camera", image);
    }

    private static File directory(Context ctx) {
        return new File(ctx.getCacheDir(), "luna_camera");
    }

    static CameraOutput create(Context ctx) throws IOException {
        File dir = directory(ctx);
        if (!dir.isDirectory() && !dir.mkdirs() && !dir.isDirectory()) {
            throw new IOException("No se pudo preparar la cámara.");
        }
        // Purge only expired files from this feature's private cache after an interrupted process.
        File[] expired = dir.listFiles(file -> file.isFile() && NAME.matcher(file.getName()).matches()
            && file.lastModified() > 0 && file.lastModified() < System.currentTimeMillis() - EXPIRY_MS);
        if (expired != null) {
            for (File file : expired) new CameraOutput(ctx, file).discard(ctx);
        }
        File file = new File(dir, "luna-" + UUID.randomUUID() + ".jpg");
        if (!file.createNewFile()) throw new IOException("No se pudo reservar la foto.");
        try { return new CameraOutput(ctx, file); }
        catch (RuntimeException error) { file.delete(); throw error; }
    }

    static CameraOutput restore(Context ctx, String token) {
        if (token == null || !NAME.matcher(token).matches()) return null;
        File file = new File(directory(ctx), token);
        return file.isFile() ? new CameraOutput(ctx, file) : null;
    }

    String token() { return image.getName(); }

    Intent intent() {
        Intent request = new Intent(MediaStore.ACTION_IMAGE_CAPTURE);
        request.putExtra(MediaStore.EXTRA_OUTPUT, uri);
        request.setClipData(ClipData.newRawUri("Luna", uri));
        request.addFlags(ACCESS);
        return request;
    }

    void revoke(Context ctx) {
        try { ctx.revokeUriPermission(uri, ACCESS); }
        catch (RuntimeException ignored) {
            // Access is temporary; the exact file is removed by discard even if revocation fails.
        }
    }

    void discard(Context ctx) {
        try { revoke(ctx); } finally { image.delete(); }
    }
}
