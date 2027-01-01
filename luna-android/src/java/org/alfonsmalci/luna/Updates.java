package org.alfonsmalci.luna;

import android.content.ContentProvider;
import android.content.ContentValues;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageInfo;
import android.content.pm.PackageManager;
import android.database.Cursor;
import android.database.MatrixCursor;
import android.net.Uri;
import android.os.ParcelFileDescriptor;
import android.provider.OpenableColumns;
import java.io.File;
import java.io.FileNotFoundException;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.StandardCopyOption;
import java.util.Arrays;

public final class Updates extends ContentProvider {
    private static final String APK_MIME = "application/vnd.android.package-archive";
    private static final String VERIFIED = "luna-actualizacion.apk";

    static long verify(Context context, Uri input) throws Exception {
        File temp = File.createTempFile("update-", ".apk", context.getCacheDir());
        try {
            try (var source = context.getContentResolver().openInputStream(input);
                 var output = Files.newOutputStream(temp.toPath())) {
                if (source == null) throw new IOException("No se pudo abrir el APK.");
                byte[] buffer = new byte[128 * 1024];
                long size = 0;
                for (int count; (count = source.read(buffer)) != -1;) {
                    size += count;
                    if (size > 128 * Models.MIB || Thread.currentThread().isInterrupted()) {
                        throw new IOException("El APK excede el límite o la comprobación fue interrumpida.");
                    }
                    output.write(buffer, 0, count);
                }
            }
            PackageManager manager = context.getPackageManager();
            int flags = PackageManager.GET_SIGNING_CERTIFICATES;
            PackageInfo incoming = manager.getPackageArchiveInfo(temp.getPath(), flags);
            PackageInfo installed = manager.getPackageInfo(context.getPackageName(), flags);
            if (incoming == null || !installed.packageName.equals(incoming.packageName) ||
                incoming.signingInfo == null || !Arrays.equals(incoming.signingInfo.getApkContentsSigners(),
                    installed.signingInfo.getApkContentsSigners())) {
                throw new IOException("Este APK no coincide con la aplicación y su certificado de firma.");
            }
            if (incoming.getLongVersionCode() <= installed.getLongVersionCode()) {
                throw new IOException("El APK debe tener una versión posterior a la instalada.");
            }
            Files.move(temp.toPath(), new File(context.getCacheDir(), VERIFIED).toPath(),
                StandardCopyOption.ATOMIC_MOVE, StandardCopyOption.REPLACE_EXISTING);
            return incoming.getLongVersionCode();
        } finally { temp.delete(); }
    }

    static Intent installer(Context context) {
        Uri uri = Uri.parse("content://" + context.getPackageName() + ".updates/" + VERIFIED);
        return new Intent(Intent.ACTION_VIEW).setDataAndType(uri, APK_MIME)
            .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
    }

    @Override public boolean onCreate() { return true; }

    @Override public String getType(Uri uri) { return APK_MIME; }

    @Override public ParcelFileDescriptor openFile(Uri uri, String mode) throws FileNotFoundException {
        if (!"r".equals(mode) || !("/" + VERIFIED).equals(uri.getPath())) throw new FileNotFoundException();
        return ParcelFileDescriptor.open(new File(getContext().getCacheDir(), VERIFIED), ParcelFileDescriptor.MODE_READ_ONLY);
    }

    @Override public Cursor query(Uri uri, String[] projection, String selection, String[] args, String order) {
        String[] columns = projection != null ? projection : new String[]{OpenableColumns.DISPLAY_NAME, OpenableColumns.SIZE};
        MatrixCursor cursor = new MatrixCursor(columns);
        if (!("/" + VERIFIED).equals(uri.getPath())) return cursor;
        MatrixCursor.RowBuilder row = cursor.newRow();
        for (String column : columns) {
            switch (column) {
                case OpenableColumns.DISPLAY_NAME -> row.add(VERIFIED);
                case OpenableColumns.SIZE -> row.add(new File(getContext().getCacheDir(), VERIFIED).length());
                default -> row.add(null);
            }
        }
        return cursor;
    }

    @Override public Uri insert(Uri uri, ContentValues values) { throw new UnsupportedOperationException(); }
    @Override public int delete(Uri uri, String selection, String[] args) { throw new UnsupportedOperationException(); }
    @Override public int update(Uri uri, ContentValues values, String selection, String[] args) { throw new UnsupportedOperationException(); }
}
