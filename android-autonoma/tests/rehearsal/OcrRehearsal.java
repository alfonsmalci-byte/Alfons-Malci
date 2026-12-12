package org.luna.rehearsal;

import android.app.Activity;
import android.app.Instrumentation;
import android.content.ContentValues;
import android.content.Context;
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

    @Override public void onCreate(Bundle args) {
        super.onCreate(args);
        start();
    }

    @Override public void onStart() {
        Bundle report = new Bundle();
        try {
            compareSameLabel();
            report.putString("luna_synthetic_ocr_compare", "PASS");
            finish(Activity.RESULT_OK, report);
        } catch (Throwable failure) {
            report.putString("luna_synthetic_ocr_compare", "FAIL");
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

    private static String text(Object result) throws Exception {
        var field = result.getClass().getDeclaredField("text");
        field.setAccessible(true);
        return ((String) field.get(result)).toUpperCase(Locale.ROOT).replaceAll("\\s+", " ");
    }

    private static void require(boolean expected, String message) {
        if (!expected) throw new AssertionError(message);
    }
}
