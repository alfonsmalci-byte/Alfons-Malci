package org.luna.rehearsal;

import android.app.Activity;
import android.app.Instrumentation;
import android.content.Context;
import android.os.Bundle;
import java.lang.reflect.InvocationTargetException;

public final class TranslationRehearsal extends Instrumentation {
    private String mode;
    @Override public void onCreate(Bundle args) {
        super.onCreate(args);
        mode = args == null ? "" : args.getString("mode", "");
        start();
    }
    @Override public void onStart() {
        Bundle report = new Bundle();
        try {
            Context ctx = getTargetContext();
            Class<?> type = ctx.getClassLoader().loadClass("org.luna.autonoma.QaTranslation");
            if ("prepare".equals(mode)) type.getMethod("prepare", Context.class).invoke(null, ctx);
            else if ("offline".equals(mode)) type.getMethod("offline", Context.class).invoke(null, ctx);
            else throw new IllegalArgumentException("Expected translation probe mode");
            report.putString("luna_translation_" + mode, "PASS");
            finish(Activity.RESULT_OK, report);
        } catch (Throwable failure) {
            Throwable root = failure instanceof InvocationTargetException ? failure.getCause() : failure;
            report.putString("luna_translation_" + mode, "FAIL");
            report.putString("reason", root.toString());
            finish(Activity.RESULT_CANCELED, report);
        }
    }
}
