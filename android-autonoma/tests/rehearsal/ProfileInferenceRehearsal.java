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
import java.lang.reflect.Method;
import java.lang.reflect.Proxy;
import java.util.Map;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicReference;
import java.io.File;
import java.util.List;
import java.util.Locale;
import java.util.Objects;

/** Synthetic controls: app UI, on-disk state, real local inference. No provider or owner data. */
public final class ProfileInferenceRehearsal extends Instrumentation {
    private static final String NAME = "Narela Voss";
    private static final String PROBE = "Tengo siete fichas. Regalo dos. ¿Cuántas quedan?";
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
            if ("asyncProbe".equals(mode)) {
                asyncProbe(ctx,report,started);
                report.putString("luna_profile_"+mode,"PASS");
                recordResources(report,started);
                finish(Activity.RESULT_OK,report);
                return;
            }
            app=startActivitySync(new Intent().setClassName(ctx.getPackageName(),"org.luna.autonoma.MainActivity")
                    .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
            if ("uiProbe".equals(mode)) {
                mark(started,"ui_send");
                // Do not log prompts or responses even in this synthetic diagnostic.
                submit(app,ctx,PROBE,100);
                mark(started,"ui_sqlite_reply_observed");
            } else if ("seed".equals(mode)) {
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

    private void asyncProbe(Context ctx,Bundle report,long start) throws Exception {
        ClassLoader loader=ctx.getClassLoader();
        Class<?> context=loader.loadClass("org.luna.autonoma.LunaContext");
        Method format=context.getDeclaredMethod("inferenceInput",String.class,List.class,String.class);
        format.setAccessible(true);
        Object input=format.invoke(null,PROBE,List.of(),null);
        Method system=input.getClass().getDeclaredMethod("system"), user=input.getClass().getDeclaredMethod("userMessage");
        system.setAccessible(true);
        user.setAccessible(true);
        String prefix="com.google.ai.edge.litertlm.";
        Class<?> backend=loader.loadClass(prefix+"Backend");
        Object cpu=loader.loadClass(prefix+"Backend$CPU").getConstructor(Integer.class,Integer.class).newInstance(2,null);
        Class<?> engineConfig=loader.loadClass(prefix+"EngineConfig");
        Object config=engineConfig.getConstructor(String.class,backend,backend,backend,Integer.class,Integer.class,String.class)
            .newInstance(new File(ctx.getFilesDir(),"qwen2-05b.litertlm").getPath(),cpu,null,null,1536,null,":nocache");
        Class<?> engineClass=loader.loadClass(prefix+"Engine");
        Object engine=engineClass.getConstructor(engineConfig).newInstance(config);
        try {
            engineClass.getMethod("initialize").invoke(engine);
            mark(start,"engine_initialized");
            Class<?> contents=loader.loadClass(prefix+"Contents");
            Object companion=contents.getField("Companion").get(null);
            Object rules=companion.getClass().getMethod("of",String.class).invoke(companion,system.invoke(input));
            Class<?> convConfig=loader.loadClass(prefix+"ConversationConfig");
            Class<?> sampler=loader.loadClass(prefix+"SamplerConfig");
            Object settings=convConfig.getConstructor(contents,List.class,List.class,sampler,boolean.class)
                .newInstance(rules,List.of(),List.of(),null,false);
            Object conversation=engineClass.getMethod("createConversation",convConfig).invoke(engine,settings);
            mark(start,"conversation_created");
            try {
                Class<?> callback=loader.loadClass(prefix+"MessageCallback");
                Class<?> repeat=loader.loadClass(prefix+"RepetitionPenaltyConfig");
                Class<?> ngram=loader.loadClass(prefix+"NoRepeatNgramConfig");
                Class<?> suppress=loader.loadClass(prefix+"SuppressTokensConfig");
                Method send=conversation.getClass().getMethod("sendMessageAsync",String.class,callback,Map.class,
                    repeat,ngram,suppress,Integer.class);
                CountDownLatch ended=new CountDownLatch(1);
                AtomicBoolean first=new AtomicBoolean();
                AtomicReference<String> result=new AtomicReference<>("pending");
                Object cb=Proxy.newProxyInstance(loader,new Class<?>[]{callback},(proxy,method,args)->{
                    switch(method.getName()) {
                        case "onMessage":
                            if(!args[0].toString().isBlank()&&first.compareAndSet(false,true))
                                mark(start,"first_nonblank_callback");
                            return null;
                        case "onDone":
                            result.set("done");
                            mark(start,"callback_done");
                            ended.countDown();
                            return null;
                        case "onError":
                            result.set("error_"+args[0].getClass().getSimpleName());
                            mark(start,"callback_error");
                            ended.countDown();
                            return null;
                        case "toString": return "Luna rehearsal callback";
                        case "hashCode": return System.identityHashCode(proxy);
                        case "equals": return proxy==args[0];
                        default: return null;
                    }
                });
                mark(start,"async_send_cap32");
                send.invoke(conversation,user.invoke(input),cb,Map.of(),null,null,null,32);
                if(!ended.await(100,TimeUnit.SECONDS)) {
                    mark(start,"callback_timeout");
                    report.putString("async_probe","timeout");
                    conversation.getClass().getMethod("cancelProcess").invoke(conversation);
                } else report.putString("async_probe",result.get());
                report.putBoolean("async_saw_nonblank",first.get());
            } finally {
                conversation.getClass().getMethod("close").invoke(conversation);
                mark(start,"conversation_closed");
            }
        } finally {
            engineClass.getMethod("close").invoke(engine);
            mark(start,"engine_closed");
        }
    }

    private static void mark(long start,String stage) {
        android.util.Log.i("LunaProbeQA",stage+" "+(android.os.SystemClock.elapsedRealtime()-start)+"ms");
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
