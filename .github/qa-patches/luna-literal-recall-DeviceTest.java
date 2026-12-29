package org.luna.qa.device;
import android.app.*;
import android.content.*;
import android.os.*;
import android.widget.*;
import java.lang.reflect.*;
import java.util.*;
import org.json.*;
public final class DeviceTest extends Instrumentation {
    Activity a;String mode;
    static final String ONE="El ano aparece en una ficha de anatomía.";
    static final String TWO="El año del proyecto fue 2025.";
    static final String THREE="La montaña era alta.";
    static final String FOUR="La palabra fata está en la hoja.";
    static final String FIVE="La palabra fată está en el cuaderno.";
    static final String DERIVED="El año del documento adjunto fue 2027.";
    static final String QYEAR="Qué te dije sobre año?";
    static final String QROM="Qué te dije sobre fată?";
    static final String QFALLBACK="Qué te dije sobre montana?";
    static void req(boolean value,String what){if(!value)throw new AssertionError(what);}
    static Field access(Object o,String n)throws Exception{Field f=o.getClass().getDeclaredField(n);f.setAccessible(true);return f;}
    static Object field(Object o,String n)throws Exception{return access(o,n).get(o);}
    Field trace(String n)throws Exception{Class<?> c=Class.forName("org.luna.autonoma.ShortEchoQaTrace",true,a.getClassLoader());Field f=c.getDeclaredField(n);f.setAccessible(true);return f;}
    Field nativeTrace(String n)throws Exception{Class<?> c=Class.forName("org.luna.autonoma.HeadlineRealTrace",true,a.getClassLoader());Field f=c.getDeclaredField(n);f.setAccessible(true);return f;}
    interface Task{void run()throws Exception;}
    void main(Task t)throws Exception{Throwable[] err={null};runOnMainSync(()->{try{t.run();}catch(Throwable e){err[0]=e;}});if(err[0]!=null)throw new AssertionError(err[0]);}
    String[] ui()throws Exception{String[] r={null,null,null,null};main(()->{r[0]=((EditText)field(a,"prompt")).getText().toString();r[1]=((TextView)field(a,"status")).getText().toString();r[2]=(String)field(a,"lastAnswer");r[3]=String.valueOf(field(a,"busy"));});return r;}
    void reset(String reply)throws Exception{
        trace("calls").setInt(null,0);trace("first").set(null,null);trace("last").set(null,null);trace("mode").set(null,reply==null?"forbidden":"reply");trace("responseFirst").set(null,reply);trace("responseSecond").set(null,null);
        for(String n:new String[]{"entryCount","fileCalls","assetCalls","nativeReturns"})nativeTrace(n).setInt(null,0);
    }
    @Override public void onCreate(Bundle b){super.onCreate(b);mode=b.getString("mode");start();}
    JSONObject turn(String tag,String q,String modelReply,boolean derived,String[] must,String[] mustNot)throws Exception{
        String[] before=ui();req("false".equals(before[3]),"idle before actual Send");
        reset(modelReply);long start=SystemClock.elapsedRealtime();
        main(()->{EditText p=(EditText)field(a,"prompt");p.setText(q);req(q.equals(p.getText().toString()),"exact input");access(a,"draftHasAttachment").setBoolean(a,derived);req(((Button)field(a,"send")).performClick(),"actual Send");});
        String[] after;do{after=ui();if("false".equals(after[3]))break;if(SystemClock.elapsedRealtime()-start>=20000)throw new AssertionError("bounded model-free turn timeout "+tag);Thread.sleep(100);}while(true);
        int calls=trace("calls").getInt(null);req(calls==(modelReply==null?0:1),"callback count "+tag+" "+calls);
        int entry=nativeTrace("entryCount").getInt(null),file=nativeTrace("fileCalls").getInt(null),asset=nativeTrace("assetCalls").getInt(null),ret=nativeTrace("nativeReturns").getInt(null);
        req(entry==0&&file==0&&asset==0&&ret==0,"no production engine dispatch");
        req(after[0].isEmpty(),"draft was not saved "+tag+Arrays.toString(after));
        req(after[1].contains(modelReply==null?"Herramienta local":"Modelo en este móvil"),"actual route "+tag+" "+after[1]);
        if(modelReply!=null)req(modelReply.equals(after[2]),"callback output "+tag+" "+after[2]);
        for(String x:must)req(after[2].contains(x),"missing "+x+" in "+tag+": "+after[2]);
        for(String x:mustNot)req(!after[2].contains(x),"unexpected "+x+" in "+tag+": "+after[2]);
        JSONObject row=new JSONObject();row.put("tag",tag);row.put("prompt",q);row.put("reply",after[2]);row.put("derived",derived);row.put("saved",true);row.put("callback_calls",calls);row.put("native_entries",entry);row.put("file_calls",file);row.put("asset_calls",asset);row.put("native_returns",ret);row.put("elapsed_ms",SystemClock.elapsedRealtime()-start);Bundle b=new Bundle();b.putString("turn",row.toString());sendStatus(1,b);return row;
    }
    static String[] s(String... x){return x;}
    @Override public void onStart(){
        Bundle out=new Bundle();
        try{
            Intent i=getTargetContext().getPackageManager().getLaunchIntentForPackage("org.luna.autonoma");req(i!=null,"launch");i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);a=startActivitySync(i);waitForIdleSync();
            req(!(Boolean)field(a,"bundledModel"),"no model weights");
            JSONArray rows=new JSONArray();
            if("baseline".equals(mode)){
                rows.put(turn("seed_anatomy",ONE,"Ese es un dato de anatomía.",false,s(),s()));
                rows.put(turn("seed_year",TWO,"Entendido, es una fecha del proyecto.",false,s(),s()));
                rows.put(turn("seed_mountain",THREE,"Es una descripción de una montaña.",false,s(),s()));
                rows.put(turn("seed_romanian_1",FOUR,"Se trata de una palabra en la hoja.",false,s(),s()));
                rows.put(turn("seed_romanian_2",FIVE,"Se trata de una palabra del cuaderno.",false,s(),s()));
                rows.put(turn("seed_derived",DERIVED,"Ese texto procede del documento.",true,s(),s()));
                rows.put(turn("old_year",QYEAR,null,false,s(ONE,TWO),s(DERIVED)));
                rows.put(turn("old_romanian",QROM,null,false,s(FOUR,FIVE),s()));
                rows.put(turn("old_fallback",QFALLBACK,null,false,s(THREE),s("aproximada")));
                out.putString("marker","LUNA_LITERAL_RECALL_BASELINE_ACTUAL_COLLISION_PASS");
            }else if("candidate".equals(mode)){
                rows.put(turn("exact_year",QYEAR,null,false,s(TWO),s(ONE,DERIVED,"aproximada")));
                rows.put(turn("exact_romanian",QROM,null,false,s(FIVE),s(FOUR,"aproximada")));
                rows.put(turn("labelled_fallback",QFALLBACK,null,false,s(THREE,"aproximada sin distinguir acentos","no equivale a una coincidencia exacta"),s()));
                rows.put(turn("multiword","Qué te dije sobre año proyecto?",null,false,s(TWO),s(ONE,DERIVED,"coincidencias parciales")));
                rows.put(turn("partial","Qué te dije sobre año montaña?",null,false,s(TWO,THREE,"coincidencias parciales"),s(ONE,DERIVED)));
                rows.put(turn("derived_query",QYEAR,null,true,s("necesito una pregunta directa sin adjuntos ni citas"),s(TWO,ONE,DERIVED)));
                rows.put(turn("repeat_after_queries",QYEAR,null,false,s(TWO),s(ONE,DERIVED,"«"+QYEAR+"»")));
                out.putString("marker","LUNA_LITERAL_RECALL_CANDIDATE_ACTUAL_SEND_PASS");
            }else throw new AssertionError("mode");
            out.putString("results",rows.toString());main(a::finish);finish(Activity.RESULT_OK,out);
        }catch(Throwable e){out.putString("failure",android.util.Log.getStackTraceString(e));finish(Activity.RESULT_CANCELED,out);}
    }
}
