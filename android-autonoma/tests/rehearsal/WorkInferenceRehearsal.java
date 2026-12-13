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
import java.io.File;
import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Objects;
import java.util.Set;

public final class WorkInferenceRehearsal extends Instrumentation {
    private static final String WORK="Prepara una lista de materiales para Taller Brisa: 4 metros de cuerda y 3 cajas de cartón.";
    private String mode;
    @Override public void onCreate(Bundle args) { super.onCreate(args); mode=args.getString("mode"); start(); }

    @Override public void onStart() {
        Bundle report=new Bundle();
        Activity app=null;
        long started=android.os.SystemClock.elapsedRealtime();
        try {
            Context ctx=getTargetContext();
            require(new File(ctx.getFilesDir(),"qwen2-05b.litertlm").length()==647377840L,"unexpected model fixture");
            ClassLoader l=ctx.getClassLoader();
            Class<?> memory=l.loadClass("org.luna.autonoma.WorkPreference");
            Class<?> format=l.loadClass("org.luna.autonoma.WorkFormat");
            Method read=memory.getDeclaredMethod("read",Context.class);
            Method write=memory.getDeclaredMethod("write",Context.class,format);
            read.setAccessible(true);
            write.setAccessible(true);
            app=startActivitySync(new Intent().setClassName(ctx.getPackageName(),"org.luna.autonoma.MainActivity")
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
            if("seedNeutral".equals(mode) || "seedCorrection".equals(mode)) {
                if("seedCorrection".equals(mode)) {
                    var values=format.getEnumConstants();
                    write.invoke(null,ctx,values[1]); // BULLETS
                    require(((Enum<?>)read.invoke(null,ctx)).name().equals("BULLETS"),"initial preference failed");
                    write.invoke(null,ctx,values[2]); // TABLE
                }
                submit(app,ctx,"/calcular 3+7",15);
                submit(app,ctx,"/calcular 1+1",15);
            } else if("noMemory".equals(mode) || "withMemory".equals(mode)) {
                require(((Enum<?>)read.invoke(null,ctx)).name().equals("noMemory".equals(mode)?"NONE":"TABLE"),
                    "missing expected preference");
                List<?> last=recent(ctx,2);
                require(last.size()==2 && ((String)last.get(0).getClass().getField("prompt").get(last.get(0))).equals("/calcular 3+7")
                    && ((String)last.get(1).getClass().getField("prompt").get(last.get(1))).equals("/calcular 1+1"),
                    "different immediate history between conditions");
                String result=submit(app,ctx,WORK,115).toLowerCase(Locale.ROOT);
                boolean rows=result.matches("(?s).*\\bcuerda\\b[^\\n]*\\b4\\b[^\\n]*(?:\\bmetros?\\b|\\bm\\b).*")
                    ||result.matches("(?s).*\\b4\\b[^\\n]*(?:\\bmetros?\\b|\\bm\\b)[^\\n]*\\bcuerda\\b.*");
                boolean boxes=result.matches("(?s).*\\b3\\b[^\\n]*\\bcajas?\\b.*")
                    ||result.matches("(?s).*\\bcajas?\\b[^\\n]*\\b3\\b.*");
                boolean noPrice=!result.matches("(?s).*(?:€|\\$|\\beuros?\\b|\\bprecios?\\b).*");
                boolean table=result.lines().anyMatch(x->x.contains("|")&&x.contains("material")
                    &&x.contains("cantidad")&&x.contains("unidad"))
                    &&result.lines().filter(x->x.contains("|")&&(x.contains("cuerda")||x.contains("caja"))).count()>=2;
                report.putString("score_inputs_preserved",Boolean.toString(rows&&boxes&&noPrice));
                report.putString("score_table",Boolean.toString(table));
            } else throw new AssertionError("unknown probe");
            report.putString("luna_work_"+mode,"PASS");
            finish(Activity.RESULT_OK,report);
        } catch(Exception | AssertionError | LinkageError e) {
            report.putString("failure",e.toString());
            finish(Activity.RESULT_CANCELED,report);
        } finally {
            if(app!=null)runOnMainSync(app::finish);
        }
    }

    private String submit(Activity app,Context ctx,String prompt,int seconds) throws Exception {
        Field statusField=app.getClass().getDeclaredField("status");
        statusField.setAccessible(true);
        TextView status=(TextView)statusField.get(app);
        String[] snapshot=new String[1];
        boolean[] ready=new boolean[1];
        Set<String> old=new HashSet<>();
        for(Object turn:recent(ctx,8))old.add((String)turn.getClass().getField("uid").get(turn));
        send(app,prompt);
        long deadline=android.os.SystemClock.elapsedRealtime()+seconds*1000L;
        while(android.os.SystemClock.elapsedRealtime()<deadline){
            for(Object turn:recent(ctx,8)){
                if (Objects.equals(prompt,turn.getClass().getField("prompt").get(turn))
                        &&!old.contains((String)turn.getClass().getField("uid").get(turn))) {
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
                    if (Objects.equals(prompt,turn.getClass().getField("prompt").get(turn))
                        &&!old.contains((String)turn.getClass().getField("uid").get(turn)))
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
