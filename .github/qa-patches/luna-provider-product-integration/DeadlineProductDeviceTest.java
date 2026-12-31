package org.luna.qa.device;
import android.app.*;
import android.content.*;
import android.os.*;
import android.widget.*;
import java.io.IOException;
import java.lang.reflect.*;
import java.util.concurrent.atomic.AtomicInteger;
import org.json.*;

public final class DeadlineProductDeviceTest extends Instrumentation {
    private static final String FAKE="sk-or-AAAAAAAAAAAAAAAAAAAA";
    private static final String FAIL="Qué significa la palabra aurora?";
    Activity a;String mode;
    static void req(boolean value,String what){if(!value)throw new AssertionError(what);}
    static Field access(Object o,String n)throws Exception{Field f=o.getClass().getDeclaredField(n);f.setAccessible(true);return f;}
    static Object field(Object o,String n)throws Exception{return access(o,n).get(o);}
    static Method method(Class<?> c,String n,Class<?>... types)throws Exception{Method m=c.getDeclaredMethod(n,types);m.setAccessible(true);return m;}
    interface Task{void run()throws Exception;}
    void main(Task t)throws Exception{Throwable[] err={null};runOnMainSync(()->{try{t.run();}catch(Throwable e){err[0]=e;}});if(err[0]!=null)throw new AssertionError(err[0]);}
    @Override public void onCreate(Bundle b){super.onCreate(b);mode=b.getString("mode");start();}
    String[] ui()throws Exception{
        String[] r={null,null,null,null};
        main(()->{r[0]=((EditText)field(a,"prompt")).getText().toString();r[1]=((TextView)field(a,"status")).getText().toString();r[2]=(String)field(a,"lastAnswer");r[3]=String.valueOf(field(a,"busy"));});
        return r;
    }
    String[] submit(String q)throws Exception {
        req("false".equals(ui()[3]),"idle before actual Send");
        main(()->{EditText p=(EditText)field(a,"prompt");p.setText(q);req(q.equals(p.getText().toString()),"exact input");access(a,"draftHasAttachment").setBoolean(a,false);req(((Button)field(a,"send")).performClick(),"actual Send");});
        long until=SystemClock.elapsedRealtime()+20000;
        while(true){String[] after=ui();if("false".equals(after[3]))return after;req(SystemClock.elapsedRealtime()<until,"bounded turn");Thread.sleep(100);}
    }
    JSONObject calc(String q,String expect)throws Exception{
        String[] after=submit(q);
        req(after[0].isEmpty()&&after[1].contains("Herramienta local")&&expect.equals(after[2]),"exact local tool reply");
        JSONObject row=new JSONObject();return row.put("prompt",q).put("reply",after[2]);
    }
    void fixturePreference(boolean seed)throws Exception {
        Field verified=a.getClass().getDeclaredField("FREE_ACCOUNT_POLICY_VERIFIED");verified.setAccessible(true);
        req(!verified.getBoolean(null),"product policy not disabled");
        SharedPreferences p=(SharedPreferences)method(a.getClass(),"pref").invoke(a);
        Object vault=field(a,"vault");
        Class<?> c=vault.getClass();
        if(seed){
            char[] chars=FAKE.toCharArray();
            try{method(c,"put",String.class,char[].class).invoke(vault,"openrouter",chars);}
            finally{java.util.Arrays.fill(chars,'\0');}
            req(p.edit().putBoolean("allow_openrouter_free",true).commit(),"fixture opt-in");
        }
        req(p.getBoolean("allow_openrouter_free",false),"fixture preference not preserved");
        req(Boolean.TRUE.equals(method(c,"has",String.class).invoke(vault,"openrouter")),"fixture vault not preserved");
        req(FAKE.equals(method(c,"get",String.class).invoke(vault,"openrouter")),"fixture vault wrong");
    }
    IOException rejected(Method respond,Object factory,boolean policy)throws Exception {
        try{respond.invoke(null,"openrouter-free",FAKE,"synthetic",policy,factory);}
        catch(InvocationTargetException ex){req(ex.getCause() instanceof IOException,"unexpected provider exception");return (IOException)ex.getCause();}
        throw new AssertionError("unexpected provider result");
    }
    void providerBoundary(boolean baseline)throws Exception {
        ClassLoader loader=a.getClassLoader();
        Class<?> provider=Class.forName("org.luna.autonoma.HybridProviders",true,loader);
        Class<?> kind=Class.forName("org.luna.autonoma.HybridProviders$ConnectionFactory",true,loader);
        Method respond=method(provider,"respond",String.class,String.class,String.class,boolean.class,kind);
        AtomicInteger opened=new AtomicInteger();
        Object factory=Proxy.newProxyInstance(loader,new Class<?>[]{kind},(o,m,args)->{
            req("open".equals(m.getName()),"unexpected fixture call");
            opened.incrementAndGet();
            throw new IOException("SYNTHETIC_FACTORY_REACHED_NO_CONNECTION");
        });
        req(rejected(respond,factory,false).getMessage().contains("política gratuita")&&opened.get()==0,"false policy admitted");
        // True is passed only to this private class probe with throwing local substitute:
        // no connection is opened, no payment, no real provider or product-policy change.
        for(int i=0;i<20;i++){
            Thread.currentThread().interrupt();IOException err;
            try{err=rejected(respond,factory,true);req(Thread.currentThread().isInterrupted(),"cleared interruption");}
            finally{Thread.interrupted();}
            req(err.getMessage().contains(baseline?"SYNTHETIC_FACTORY_REACHED_NO_CONNECTION":"cancelada"),"pre-interrupt outcome");
        }
        req(opened.get()==(baseline?20:0),"pre-interrupted factory boundary");
        req(rejected(respond,factory,true).getMessage().equals("SYNTHETIC_FACTORY_REACHED_NO_CONNECTION"),"fresh slot");
        req(opened.get()==(baseline?21:1),"fresh factory count");
    }
    @Override public void onStart(){
        Bundle out=new Bundle();
        try{
            Intent i=getTargetContext().getPackageManager().getLaunchIntentForPackage("org.luna.autonoma");req(i!=null,"launch");i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);a=startActivitySync(i);waitForIdleSync();
            req(!(Boolean)field(a,"bundledModel"),"no weights");
            req(Boolean.TRUE.equals(method(a.getClass(),"expectsBundledModel").invoke(null)),"embedded route expected");
            JSONArray rows=new JSONArray();
            if("baseline".equals(mode)){
                fixturePreference(true);providerBoundary(true);
                rows.put(calc("17+35×2","= 87"));
                out.putString("marker","EXACT_BASELINE_PRE_CANCEL_FACTORY_20_AND_SEND_PASS");
            }else if("candidate".equals(mode)){
                fixturePreference(false);providerBoundary(false);
                String[] after=submit(FAIL);
                req(FAIL.equals(after[0])&&after[1].contains("El modelo incluido no está disponible")&&after[1].contains("Conservé tu borrador"),"failed draft and no fallback");
                req("= 87".equals(after[2]),"old history visible");
                out.putString("marker","EXACT_CANDIDATE_PRE_CANCEL_FACTORY_ZERO_AND_DRAFT_HELD");
            }else if("resume".equals(mode)){
                fixturePreference(false);
                String[] before=ui();
                req(FAIL.equals(before[0])&&"= 87".equals(before[2]),"draft/history reopen");
                rows.put(calc("10×4÷2","= 20"));
                out.putString("marker","EXACT_CANDIDATE_REOPEN_AND_SEND_PASS");
            }else throw new AssertionError("mode");
            out.putString("results",rows.toString());main(a::finish);finish(Activity.RESULT_OK,out);
        }catch(Throwable e){out.putString("failure",android.util.Log.getStackTraceString(e));finish(Activity.RESULT_CANCELED,out);}
    }
}
