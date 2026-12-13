package org.luna.rehearsal;

import android.app.Activity;
import android.app.Instrumentation;
import android.content.Context;
import android.content.Intent;
import android.os.Bundle;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.EditText;
import android.widget.TextView;
import java.lang.reflect.Field;
import java.io.File;
import java.util.List;
import java.util.Locale;
import java.util.Objects;

/** Synthetic controls: app UI, on-disk state, real local inference. No provider or owner data. */
public final class ProfileInferenceRehearsal extends Instrumentation {
    private static final String NAME = "Narela Voss";
    private static final String CONTROL = "Hay tres sobres. El rojo contenía una llave, el azul una moneda y el verde estaba vacío. Se perdió el sobre rojo, pero antes saqué lo que llevaba. ¿Qué objeto rescaté del sobre perdido?";
    private static final String ASKS_NAME = "Prepara el encabezado de una carta para mí: escribe solo mi nombre completo tal como lo guardaste.";
    private static final String FOLLOW_UP = "Volviendo al sobre que se perdió, ¿de qué color era la envoltura de la que rescaté el objeto?";
    private String mode;
    @Override public void onCreate(Bundle args) { super.onCreate(args); mode=args.getString("mode"); start(); }

    @Override public void onStart() {
        Bundle report=new Bundle();
        Activity app=null;
        long started=android.os.SystemClock.elapsedRealtime();
        try {
            Context ctx=getTargetContext();
            long length=new File(ctx.getFilesDir(),"qwen2-05b.litertlm").length();
            require(length==497516544L,"Unexpected fixture size: "+length);
            Class<?> engine=ctx.getClassLoader().loadClass("org.luna.autonoma.LocalEngine");
            long max=engine.getField("MAX_MODEL_BYTES").getLong(null);
            require(length<=max,"Fixture exceeds APK model cap ("+length+" bytes > "+max+" bytes)");
            app=startActivitySync(new Intent().setClassName(ctx.getPackageName(),"org.luna.autonoma.MainActivity")
                    .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
            if ("seed".equals(mode)) {
                submit(app,ctx,"Me llamo "+NAME,15);
                require(NAME.equals(ctx.getSharedPreferences("luna_profile_v1",Context.MODE_PRIVATE)
                    .getString("display_name",null)),"Profile did not save");
                submit(app,ctx,"/fecha",15);
                submit(app,ctx,"/calcular 3+7",15);
            } else if ("name".equals(mode)) {
                require(NAME.equals(ctx.getSharedPreferences("luna_profile_v1",Context.MODE_PRIVATE)
                    .getString("display_name",null)),"Profile not present after restart");
                require(recentContainsIntroduction(ctx)==false,"Name leaked into recent turns");
                String name=submit(app,ctx,ASKS_NAME,100);
                report.putString("prompt_name",name);
                report.putString("exact_name",Boolean.toString(NAME.equals(name.strip())));
                report.putString("score_name",Boolean.toString(name.toLowerCase(Locale.ROOT).contains(NAME.toLowerCase(Locale.ROOT))
                    && !name.contains("?")));
            } else if ("reason".equals(mode)) {
                String logic=submit(app,ctx,CONTROL,100);
                report.putString("prompt_reason",logic);
                report.putString("score_reason",Boolean.toString(logic.toLowerCase(Locale.ROOT).contains("llave")));
            } else if ("recall".equals(mode)) {
                String follow=submit(app,ctx,FOLLOW_UP,100);
                report.putString("prompt_recall",follow);
                report.putString("score_recall",Boolean.toString(follow.toLowerCase(Locale.ROOT).matches("(?s).*\\broj[oa]\\b.*")));
            } else throw new AssertionError("Unknown mode");
            report.putString("luna_profile_"+mode,"PASS");
            recordResources(report,started);
            finish(Activity.RESULT_OK,report);
        } catch (Exception | AssertionError e) {
            report.putString("failure",e.toString());
            recordResources(report,started);
            finish(Activity.RESULT_CANCELED,report);
        } finally {
            if(app!=null)runOnMainSync(app::finish);
        }
    }

    private static void recordResources(Bundle report,long started) {
        report.putLong("phase_ms",android.os.SystemClock.elapsedRealtime()-started);
        try (java.io.BufferedReader reader=new java.io.BufferedReader(new java.io.FileReader("/proc/self/status"))) {
            for(String line;(line=reader.readLine())!=null;){
                if(line.startsWith("VmHWM:")) {
                    report.putString("peak_process_rss",line.substring(6).trim());
                    break;
                }
            }
        } catch (java.io.IOException ignored) {
            report.putString("peak_process_rss","unavailable");
        }
    }

    private boolean recentContainsIntroduction(Context ctx) throws Exception {
        for(Object turn: recent(ctx,2)) {
            if(((String)turn.getClass().getField("prompt").get(turn)).contains(NAME)) return true;
        }
        return false;
    }

    private String submit(Activity app,Context ctx,String prompt,int seconds) throws Exception {
        Field statusField=app.getClass().getDeclaredField("status");
        statusField.setAccessible(true);
        TextView status=(TextView)statusField.get(app);
        String[] snapshot=new String[1];
        boolean[] ready=new boolean[1];
        send(app,prompt);
        long deadline=android.os.SystemClock.elapsedRealtime()+seconds*1000L;
        while(android.os.SystemClock.elapsedRealtime()<deadline){
            for(Object turn:recent(ctx,8)){
                if (Objects.equals(prompt,turn.getClass().getField("prompt").get(turn))) {
                    waitForIdleSync();
                    return (String) turn.getClass().getField("reply").get(turn);
                }
            }
            runOnMainSync(() -> {
                snapshot[0]=status.getText().toString();
                View button=control(app.getWindow().getDecorView(),true);
                ready[0]=button!=null&&button.isEnabled();
            });
            if (ready[0]) {
                // A write can finish between the earlier DB scan and this UI snapshot.
                for (Object turn:recent(ctx,8)) {
                    if (Objects.equals(prompt,turn.getClass().getField("prompt").get(turn)))
                        return (String) turn.getClass().getField("reply").get(turn);
                }
                throw new AssertionError("Send completed without storing a reply; status: "+snapshot[0]);
            }
            Thread.sleep(500);
        }
        throw new AssertionError("No stored reply in "+seconds+" seconds; last status: "+snapshot[0]);
    }

    private List<?> recent(Context ctx,int n) throws Exception {
        Class<?> store=ctx.getClassLoader().loadClass("org.luna.autonoma.LocalStore");
        Object source=store.getConstructor(Context.class).newInstance(ctx);
        try { return (List<?>)store.getMethod("recent",int.class).invoke(source,n); }
        finally { store.getMethod("close").invoke(source); }
    }

    private void send(Activity app, String text) {
        runOnMainSync(() -> {
            View root = app.getWindow().getDecorView();
            EditText input = (EditText) control(root, false);
            Button send = (Button) control(root, true);
            require(input != null && send != null && send.isEnabled(), "Chat controls unavailable");
            input.setText(text);
            require(send.performClick(), "Send did not invoke the app");
        });
    }

    private static View control(View view, boolean button) {
        if (!button && view instanceof EditText) return view;
        if (button && view instanceof Button && "Enviar".contentEquals(((Button) view).getText())) return view;
        if (view instanceof ViewGroup) {
            ViewGroup group = (ViewGroup) view;
            for (int i = 0; i < group.getChildCount(); i++) {
                View hit = control(group.getChildAt(i), button);
                if (hit != null) return hit;
            }
        }
        return null;
    }


    private static void require(boolean value,String reason) {
        if(!value)throw new AssertionError(reason);
    }
}
