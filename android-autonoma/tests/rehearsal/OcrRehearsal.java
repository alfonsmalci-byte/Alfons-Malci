package org.luna.rehearsal;

import android.app.Activity;
import android.app.Instrumentation;
import android.content.ContentValues;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.widget.EditText;
import java.io.FileNotFoundException;
import java.util.concurrent.atomic.AtomicReference;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.Typeface;
import android.net.Uri;
import android.os.Bundle;
import android.provider.MediaStore;
import java.io.IOException;
import java.io.OutputStream;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import java.util.Locale;

public final class OcrRehearsal extends Instrumentation {
    private static final String FINE = "REVISION DEL FILTRO";

    private boolean cameraMode;

    @Override public void onCreate(Bundle args) {
        super.onCreate(args);
        cameraMode = args != null && "camera_result".equals(args.getString("mode"));
        start();
    }

    @Override public void onStart() {
        Bundle report = new Bundle();
        String marker = cameraMode ? "luna_camera_result" : "luna_synthetic_ocr_compare";
        try {
            if (cameraMode) exerciseCameraResult();
            else compareSameLabel();
            report.putString(marker, "PASS");
            finish(Activity.RESULT_OK, report);
        } catch (Throwable failure) {
            report.putString(marker, "FAIL");
            report.putString("reason", failure.toString());
            finish(Activity.RESULT_CANCELED, report);
        }
    }

    private void compareSameLabel() throws Exception {
        Context ctx = getTargetContext();
        Class<?> media = ctx.getClassLoader().loadClass("org.luna.autonoma.LocalMedia");
        Method fromPicker = media.getDeclaredMethod("readImage", Context.class, Uri.class);
        Method fromThumbnail = media.getDeclaredMethod("readBitmap", Bitmap.class);
        fromPicker.setAccessible(true);
        fromThumbnail.setAccessible(true);

        Bitmap label = Bitmap.createBitmap(1600, 1000, Bitmap.Config.ARGB_8888);
        Bitmap thumbnail = null;
        Uri uri = null;
        try {
            Canvas draw = new Canvas(label);
            draw.drawColor(Color.WHITE);
            Paint ink = new Paint(Paint.ANTI_ALIAS_FLAG);
            ink.setColor(Color.BLACK);
            ink.setTypeface(Typeface.create("sans-serif", Typeface.BOLD));
            ink.setTextSize(200);
            draw.drawText("EQUIPO", 160, 340, ink);
            ink.setTextSize(30);
            draw.drawText(FINE, 160, 620, ink);

            ContentValues row = new ContentValues();
            row.put(MediaStore.Images.Media.DISPLAY_NAME, "luna-ocr-synthetic-label.png");
            row.put(MediaStore.Images.Media.MIME_TYPE, "image/png");
            row.put(MediaStore.Images.Media.RELATIVE_PATH, "Pictures/LunaQA");
            row.put(MediaStore.Images.Media.IS_PENDING, 1);
            uri = ctx.getContentResolver().insert(MediaStore.Images.Media.EXTERNAL_CONTENT_URI, row);
            require(uri != null, "Synthetic content URI not created");
            try (OutputStream out = ctx.getContentResolver().openOutputStream(uri)) {
                require(out != null && label.compress(Bitmap.CompressFormat.PNG, 100, out),
                    "Synthetic label could not be written");
            }
            String full = text(fromPicker.invoke(null, ctx, uri));
            require(full.contains(FINE), "Bounded content URI OCR missed the fine-print phrase");

            // Model a camera's small returned bitmap; this does not assert a physical camera size.
            thumbnail = Bitmap.createScaledBitmap(label, 160, 100, true);
            String small;
            try {
                small = text(fromThumbnail.invoke(null, thumbnail));
            } catch (InvocationTargetException ex) {
                if (!(ex.getCause() instanceof IOException)) throw ex;
                String why = ex.getCause().getMessage();
                require("No se detectó texto en la imagen.".equals(why), "Different thumbnail failure: " + why);
                small = "";
            }
            require(!small.contains(FINE), "Simulated thumbnail still recovered the fine-print phrase");
            android.util.Log.i("LunaQA", "SYNTHETIC_1600_URI_FINE_TEXT_PRESENT_160_THUMBNAIL_FINE_TEXT_ABSENT");
        } finally {
            if (uri != null) ctx.getContentResolver().delete(uri, null, null);
            if (thumbnail != null) thumbnail.recycle();
            label.recycle();
        }
    }

    private void exerciseCameraResult() throws Exception {
        Context ctx = getTargetContext();
        Class<?> outputType = ctx.getClassLoader().loadClass("org.luna.autonoma.CameraOutput");
        Method create = outputType.getDeclaredMethod("create", Context.class);
        Method makeIntent = outputType.getDeclaredMethod("intent");
        Method restore = outputType.getDeclaredMethod("restore", Context.class, String.class);
        create.setAccessible(true);
        makeIntent.setAccessible(true);
        restore.setAccessible(true);
        require(restore.invoke(null, ctx, "../luna-test.jpg") == null, "Accepted an invalid cache handle");

        var provider = ctx.getPackageManager().resolveContentProvider(ctx.getPackageName() + ".camera", 0);
        require(provider != null && !provider.exported && provider.grantUriPermissions,
            "The temporary provider is not private and scoped");

        Intent launch = new Intent().setClassName(ctx.getPackageName(), "org.luna.autonoma.MainActivity")
            .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        Activity app = startActivitySync(launch);
        try {
            var pending = app.getClass().getDeclaredField("pendingCamera");
            var editor = app.getClass().getDeclaredField("prompt");
            var source = app.getClass().getDeclaredField("draftHasAttachment");
            Method result = app.getClass().getDeclaredMethod("onActivityResult",
                int.class, int.class, Intent.class);
            pending.setAccessible(true);
            editor.setAccessible(true);
            source.setAccessible(true);
            result.setAccessible(true);
            EditText prompt = (EditText) editor.get(app);

            Class<?> roles = ctx.getClassLoader().loadClass("org.luna.autonoma.LunaContext");
            Method typedName = roles.getDeclaredMethod("introducedNameFromDraft", String.class, boolean.class);
            typedName.setAccessible(true);

            int flags = Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_GRANT_WRITE_URI_PERMISSION;
            String temporaryClient = getContext().getPackageName();
            int clientUid = ctx.getPackageManager().getApplicationInfo(temporaryClient, 0).uid;
            require(clientUid != android.os.Process.myUid(), "The grant client is not isolated");
            String previous = "";
            for (int resultCode : new int[]{Activity.RESULT_OK, Activity.RESULT_CANCELED}) {
                Object output = create.invoke(null, ctx);
                Intent request = (Intent) makeIntent.invoke(output);
                Uri uri = request.getParcelableExtra(MediaStore.EXTRA_OUTPUT, Uri.class);
                require(MediaStore.ACTION_IMAGE_CAPTURE.equals(request.getAction())
                    && uri != null && uri.equals(request.getClipData().getItemAt(0).getUri())
                    && request.getFlags() == flags, "Unexpected camera intent or permissions");

                ctx.grantUriPermission(temporaryClient, uri, flags);
                require(ctx.checkUriPermission(uri, -1, clientUid, flags) == PackageManager.PERMISSION_GRANTED,
                    "The modeled outside grantee could not access the file");

                // Write the same bytes a camera would put in EXTRA_OUTPUT, but do not launch a camera.
                Bitmap photo = Bitmap.createBitmap(1600, 1000, Bitmap.Config.ARGB_8888);
                try {
                    Canvas page = new Canvas(photo);
                    page.drawColor(Color.WHITE);
                    Paint ink = new Paint(Paint.ANTI_ALIAS_FLAG);
                    ink.setColor(Color.BLACK);
                    ink.setTextSize(84);
                    page.drawText("Me llamo Ana", 140, 370, ink);
                    try (OutputStream out = ctx.getContentResolver().openOutputStream(uri, "wt")) {
                        require(out != null && photo.compress(Bitmap.CompressFormat.JPEG, 95, out),
                            "Synthetic camera could not write output");
                    }
                } finally { photo.recycle(); }
                AtomicReference<Throwable> uiError = new AtomicReference<>();
                runOnMainSync(() -> {
                    try {
                        pending.set(app, output);
                        result.invoke(app, 17, resultCode, null);
                    } catch (Exception problem) {
                        uiError.set(problem);
                    }
                });
                if (uiError.get() != null) throw new AssertionError("Camera result failed", uiError.get());
                require(ctx.checkUriPermission(uri, -1, clientUid, flags) == PackageManager.PERMISSION_DENIED,
                    "The temporary camera grant remained");
                awaitDiscard(ctx, uri);
                AtomicReference<String> draft = new AtomicReference<>();
                AtomicReference<Boolean> attachment = new AtomicReference<>();
                runOnMainSync(() -> {
                    draft.set(prompt.getText().toString());
                    try { attachment.set(source.getBoolean(app)); }
                    catch (Exception problem) { uiError.set(problem); }
                });
                if (uiError.get() != null) throw new AssertionError("Draft inspection failed", uiError.get());
                if (resultCode == Activity.RESULT_OK) {
                    require(draft.get().equalsIgnoreCase("Me llamo Ana") && Boolean.TRUE.equals(attachment.get()),
                        "Null result data lost OCR text or attachment provenance");
                    require(typedName.invoke(null, draft.get(), attachment.get()) == null,
                        "OCR attachment was interpreted as a typed name");
                    previous = draft.get();
                } else {
                    require(previous.equals(draft.get()) && Boolean.TRUE.equals(attachment.get()),
                        "Cancel modified the existing draft");
                }
            }
        } finally {
            runOnMainSync(app::finish);
        }
    }

    private static void awaitDiscard(Context ctx, Uri uri) throws Exception {
        for (int i = 0; i < 120; i++) {
            try (var fd = ctx.getContentResolver().openFileDescriptor(uri, "r")) {
                require(fd != null, "Unexpected provider result");
            } catch (FileNotFoundException deleted) { return; }
            Thread.sleep(250);
        }
        throw new AssertionError("The temporary image was not deleted");
    }

    private static String text(Object result) throws Exception {
        var field = result.getClass().getDeclaredField("text");
        field.setAccessible(true);
        return ((String) field.get(result)).toUpperCase(Locale.ROOT).replaceAll("\\s+", " ");
    }

    private static void require(boolean expected, String message) {
        if (!expected) throw new AssertionError(message);
    }
}
