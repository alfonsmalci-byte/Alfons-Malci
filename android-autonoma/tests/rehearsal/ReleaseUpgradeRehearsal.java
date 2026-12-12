package org.luna.rehearsal;

import android.app.Activity;
import android.app.Instrumentation;
import android.content.Context;
import android.content.Intent;
import android.net.ConnectivityManager;
import android.net.NetworkCapabilities;
import android.os.Bundle;
import android.os.SystemClock;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.EditText;
import android.widget.TextView;
import java.util.concurrent.atomic.AtomicBoolean;

public final class ReleaseUpgradeRehearsal extends Instrumentation {
    private static final String TARGET = "org.luna.autonoma";
    private static final String QUESTION = "¿Qué tienes disponible ahora?";
    private static final String REPORT = "Sin modelo puedo hacer cálculos y dar la fecha y hora del móvil. Desde Adjuntar puedo extraer texto de imágenes y de PDF con texto. No hay un modelo local preparado para conversación general sin Internet. El respaldo externo no está habilitado para este mensaje. No hago búsquedas automáticas desde el chat.";
    private static final String OLD_CALC = "/calcular 3+7";
    private static final String OLD_RESULT = "= 10";
    private static final String OLD_NAME = "Me llamo Elena";
    private static final String OLD_NAME_REPLY = "Entendido, Elena.";
    private static final String NAME_QUERY = "Como me llamo";
    private static final String NAME_REPLY = "Me dijiste que te llamas Elena";
    private static final String SEARCH = "Luna, ¿me buscas la canción Río de prueba en YouTube?";
    private static final String SEARCH_REPLY = "No he hecho esa búsqueda.";
    private static final String FOLLOWUP = "Pásame el enlace";
    private static final String FOLLOWUP_REPLY = "No tengo un enlace verificado: no he hecho la búsqueda.";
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
            var cm = ctx.getSystemService(ConnectivityManager.class);
            report.putString("network_before", networkSnapshot(cm));
            require("seed".equals(mode) || "upgrade".equals(mode) || "reopen".equals(mode), "Invalid proof mode");
            boolean seed = "seed".equals(mode);
            var pkg = ctx.getPackageManager().getPackageInfo(TARGET, 0);
            require(pkg.getLongVersionCode() == (seed ? 4 : 5), "Unexpected version code " + pkg.getLongVersionCode());
            require((seed ? "1.2.1" : "1.2.2").equals(pkg.versionName), "Unexpected version name " + pkg.versionName);
            Intent intent = new Intent().setClassName(TARGET, TARGET + ".MainActivity")
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            Activity shell = startActivitySync(intent);
            View root = shell.getWindow().getDecorView();
            if (seed) {
                submit(root, OLD_CALC);
                await(root, OLD_RESULT, false);
                submit(root, OLD_NAME);
                await(root, OLD_NAME_REPLY, true);
            }
            await(root, OLD_CALC, false);
            await(root, OLD_RESULT, false);
            await(root, OLD_NAME, false);
            await(root, OLD_NAME_REPLY, true);
            require("Elena".equals(ctx.getSharedPreferences("luna_profile_v1", Context.MODE_PRIVATE)
                .getString("display_name", "")), "Synthetic profile not retained");
            if ("upgrade".equals(mode)) {
                submit(root, NAME_QUERY);
                await(root, NAME_REPLY, true);
                submit(root, QUESTION);
                await(root, "Herramienta local · guardado en este móvil", false);
                await(root, REPORT, false);
                submit(root, SEARCH);
                await(root, SEARCH_REPLY, true);
                submit(root, FOLLOWUP);
                await(root, FOLLOWUP_REPLY, false);
            }
            if (!seed) {
                await(root, NAME_QUERY, false);
                await(root, NAME_REPLY, true);
                await(root, QUESTION, false);
                await(root, REPORT, false);
                await(root, SEARCH, false);
                await(root, SEARCH_REPLY, true);
                await(root, FOLLOWUP, false);
                await(root, FOLLOWUP_REPLY, false);
            }
            report.putString("network_after", networkSnapshot(cm));
            report.putString("luna_release_" + mode, "PASS");
            finish(Activity.RESULT_OK, report);
        } catch (Throwable failure) {
            report.putString("luna_release_" + mode, "FAIL");
            report.putString("reason", failure.toString());
            finish(Activity.RESULT_CANCELED, report);
        }
    }

    private String networkSnapshot(ConnectivityManager cm) {
        // The exact APK has no ACCESS_NETWORK_STATE manifest permission.
        // Query state with shell identity only for the assertion, not for chat actions.
        var automation = getUiAutomation();
        automation.adoptShellPermissionIdentity("android.permission.ACCESS_NETWORK_STATE");
        try {
            if (cm == null) return "SERVICE_UNAVAILABLE";
            var network = cm.getActiveNetwork();
            if (network == null) return "NO_DEFAULT_NETWORK";
            var caps = cm.getNetworkCapabilities(network);
            if (caps == null) return "ACTIVE_CAPABILITIES_UNAVAILABLE";
            return "ACTIVE internet=" + caps.hasCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET)
                + " validated=" + caps.hasCapability(NetworkCapabilities.NET_CAPABILITY_VALIDATED)
                + " wifi=" + caps.hasTransport(NetworkCapabilities.TRANSPORT_WIFI)
                + " cellular=" + caps.hasTransport(NetworkCapabilities.TRANSPORT_CELLULAR)
                + " ethernet=" + caps.hasTransport(NetworkCapabilities.TRANSPORT_ETHERNET);
        } catch (RuntimeException unavailable) {
            return "QUERY_FAILED_" + unavailable.getClass().getSimpleName();
        }
        finally { automation.dropShellPermissionIdentity(); }
    }

    private void submit(View root, String text) {
        long end = SystemClock.elapsedRealtime() + 10_000;
        AtomicBoolean clicked = new AtomicBoolean();
        do {
            waitForIdleSync();
            runOnMainSync(() -> {
                EditText input = (EditText) find(root, "Escribe a Luna", EditText.class, false);
                Button send = (Button) find(root, "Enviar", Button.class, false);
                if (input == null || send == null || !send.isEnabled()) return;
                require(input.length() == 0, "Previous text still pending");
                input.setText(text);
                require(send.performClick(), "Send control did not handle click");
                clicked.set(true);
            });
            if (clicked.get()) return;
            SystemClock.sleep(120);
        } while (SystemClock.elapsedRealtime() < end);
        throw new AssertionError("Chat controls unavailable");
    }

    private void await(View root, String needle, boolean prefix) {
        long end = SystemClock.elapsedRealtime() + 10_000;
        AtomicBoolean valid = new AtomicBoolean();
        do {
            runOnMainSync(() -> {
                TextView v = find(root, needle, TextView.class, prefix);
                valid.set(v != null && !(v instanceof EditText) && !v.getText().toString().contains("https://"));
            });
            if (valid.get()) return;
            SystemClock.sleep(120);
        } while (SystemClock.elapsedRealtime() < end);
        throw new AssertionError("Expected text not found: " + needle);
    }

    private static TextView find(View v, String needle, Class<?> type, boolean prefix) {
        if (type.isInstance(v)) {
            TextView t = (TextView) v;
            String value = t instanceof EditText ? String.valueOf(t.getHint()) : t.getText().toString();
            if (prefix ? value.startsWith(needle) : value.equals(needle)) return t;
        }
        if (v instanceof ViewGroup g) for (int i=0; i<g.getChildCount(); i++) {
            TextView maybe = find(g.getChildAt(i), needle, type, prefix);
            if (maybe != null) return maybe;
        }
        return null;
    }

    private static void require(boolean valid, String failure) {
        if (!valid) throw new AssertionError(failure);
    }
}
