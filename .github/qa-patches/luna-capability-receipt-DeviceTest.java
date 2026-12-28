package org.luna.qa.device;
import android.app.*;
import android.content.*;
import android.database.Cursor;
import android.database.sqlite.*;
import android.os.*;
import android.widget.*;
import java.lang.reflect.*;
import java.util.*;
import org.json.*;
public final class DeviceTest extends Instrumentation {
    Activity a;String mode;
    static final String FIRST="Explica en dos frases la diferencia entre leer texto de una foto y reconocer que objeto sale.";
    static final String OBJECT="y si la foto tiene un reloj sin numeros cual usarias";
    static final String TEXT="y para leer la hora impresa en numeros";
    static final String LAST="y si no esta disponible, que me dirias";
    static final String FAIL="Qué significa la palabra aurora?";
    static final String STANDALONE="Cual usarias para leer numeros impresos en una foto";
    static final String FIRST_ANSWER="OCR extrae el texto visible de una foto. Reconocer y etiquetar objetos es una capacidad distinta, que esta app no tiene comprobada.";
    static final String OBJECT_ANSWER="Para identificar un reloj usaría detección de objetos, no OCR; esta app no tiene esa capacidad comprobada y no puede interpretar las agujas. No he analizado una foto.";
    static final String TEXT_ANSWER="Usaría OCR para leer los números o el texto impreso si son visibles y el lector funciona; no reconocimiento de objetos. No he analizado una foto.";
    static final String OBJECT_ALTERNATIVE="Si te refieres a detectar objetos, esta app no tiene una detección comprobada. Puedes describirme sus rasgos y te ayudaré a identificarlo, sin afirmar que lo vi.";
    static final String TEXT_ALTERNATIVE="Si te refieres al OCR y no funciona, no diré que leí los números de una foto. Puedes escribirlos y te ayudaré con ellos.";
    static final String CLARIFY="No pude comprobar a qué herramienta te refieres. Dime si hablas del OCR o del detector; no analicé ninguna foto con esta consulta.";
    static void req(boolean value,String what){if(!value)throw new AssertionError(what);}
    static Field access(Object o,String n)throws Exception{Field f=o.getClass().getDeclaredField(n);f.setAccessible(true);return f;}
    static Object field(Object o,String n)throws Exception{return access(o,n).get(o);}
    Field trace(String n)throws Exception{Class<?> c=Class.forName("org.luna.autonoma.ShortEchoQaTrace",true,a.getClassLoader());Field f=c.getDeclaredField(n);f.setAccessible(true);return f;}
    Field nativeTrace(String n)throws Exception{Class<?> c=Class.forName("org.luna.autonoma.HeadlineRealTrace",true,a.getClassLoader());Field f=c.getDeclaredField(n);f.setAccessible(true);return f;}
    interface Task{void run()throws Exception;}
    void main(Task task)throws Exception{Throwable[] errors={null};runOnMainSync(()->{try{task.run();}catch(Throwable e){errors[0]=e;}});if(errors[0]!=null)throw new AssertionError(errors[0]);}
    String[] ui()throws Exception{
        String[] result={null,null,null,null};
        main(()->{result[0]=((EditText)field(a,"prompt")).getText().toString();result[1]=((TextView)field(a,"status")).getText().toString();result[2]=(String)field(a,"lastAnswer");result[3]=String.valueOf(field(a,"busy"));});return result;
    }
    void resetObserver(String callback,String r1,String r2)throws Exception{
        trace("calls").setInt(null,0);trace("first").set(null,null);trace("last").set(null,null);trace("mode").set(null,callback);
        trace("responseFirst").set(null,r1);trace("responseSecond").set(null,r2);
        for(String n:new String[]{"entryCount","fileCalls","assetCalls","nativeReturns"})nativeTrace(n).setInt(null,0);
    }
    @Override public void onCreate(Bundle b){super.onCreate(b);mode=b.getString("mode");start();}
    JSONObject turn(String tag,String q,String expected,boolean save,boolean recovered,boolean derived,String callback,int entries,String r1,String r2)throws Exception{
        String[] before=ui();req("false".equals(before[3]),"idle before actual Send");
        if(recovered)req(q.equals(before[0]),"exact recovered baseline draft: "+Arrays.toString(before));
        resetObserver(callback,r1,r2);
        long start=SystemClock.elapsedRealtime();
        main(()->{
            EditText p=(EditText)field(a,"prompt");if(!recovered)p.setText(q);
            req(q.equals(p.getText().toString()),"exact synthetic input");
            access(a,"draftHasAttachment").setBoolean(a,derived);
            req(((Button)field(a,"send")).performClick(),"actual Send");
        });
        String[] after;
        do{after=ui();if("false".equals(after[3]))break;
            if(SystemClock.elapsedRealtime()-start>=20000)throw new AssertionError("bounded model-free turn timeout "+tag);
            Thread.sleep(100);
        }while(true);
        int calls=trace("calls").getInt(null);String first=(String)trace("first").get(null),last=(String)trace("last").get(null);
        req(calls==entries,"actual callback count "+tag+": "+calls+" != "+entries);
        int nativeEntries=nativeTrace("entryCount").getInt(null),file=nativeTrace("fileCalls").getInt(null),asset=nativeTrace("assetCalls").getInt(null),returned=nativeTrace("nativeReturns").getInt(null);
        req(nativeEntries==0&&file==0&&asset==0&&returned==0,"no production engine dispatch");
        boolean saved=after[0].isEmpty(),retained=q.equals(after[0]);
        req(saved==save&&retained!=save,"draft status actual "+tag+": "+Arrays.toString(after));
        if(saved){
            req(after[1].contains(entries==0?"Herramienta local":"Modelo en este móvil"),"actual route label");
            req(expected.equals(after[2]),tag+" exact reply: "+after[2]+" != "+expected);
        }else req(Objects.equals(before[2],after[2]),"partial reply committed");
        if(tag.equals("baseline_stale"))req(saved&&OBJECT_ALTERNATIVE.equals(after[2])&&entries==0,"baseline stale older branch was not reproduced");
        if(tag.startsWith("fixed_unqualified"))req(saved&&CLARIFY.equals(after[2])&&entries==0,"unqualified branch did not clarify unaided");
        if(tag.equals("fixed_genuine_alternative"))req(saved&&TEXT_ALTERNATIVE.equals(after[2])&&entries==0,"legitimate immediate acknowledged alternative regressed");
        JSONObject row=new JSONObject();row.put("tag",tag);row.put("prompt",q);row.put("saved",saved);row.put("draft_retained",retained);
        row.put("reply",after[2]);row.put("status",after[1]);row.put("derived",derived);row.put("callback_calls",calls);
        row.put("native_entries",nativeEntries);row.put("file_calls",file);row.put("asset_calls",asset);row.put("native_returns",returned);
        row.put("first_callback",first==null?JSONObject.NULL:first);row.put("last_callback",last==null?JSONObject.NULL:last);row.put("elapsed_ms",SystemClock.elapsedRealtime()-start);
        Bundle data=new Bundle();data.putString("turn",row.toString());sendStatus(1,data);return row;
    }
    @Override public void onStart(){
        Bundle out=new Bundle();
        try{
            Intent i=getTargetContext().getPackageManager().getLaunchIntentForPackage("org.luna.autonoma");req(i!=null,"launch");i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);a=startActivitySync(i);waitForIdleSync();
            req(!(Boolean)field(a,"bundledModel"),"no asset or candidate weights in actual app");
            JSONArray rows=new JSONArray();
            if("baseline".equals(mode)){
                rows.put(turn("baseline_first",FIRST,FIRST_ANSWER,true,false,false,"forbidden",0,null,null));
                rows.put(turn("baseline_object",OBJECT,OBJECT_ANSWER,true,false,false,"forbidden",0,null,null));
                rows.put(turn("baseline_intervening_failed",FAIL,null,false,false,false,"fail",1,null,null));
                rows.put(turn("baseline_stale",LAST,OBJECT_ALTERNATIVE,true,false,false,"forbidden",0,null,null));
                out.putString("marker","LUNA_CAPABILITY_RECEIPT_BASELINE_STALE_AFTER_FAILED_SEND_PASS");
            }else if("candidate".equals(mode)){
                rows.put(turn("fixed_first",FIRST,FIRST_ANSWER,true,false,false,"forbidden",0,null,null));
                rows.put(turn("fixed_text",TEXT,TEXT_ANSWER,true,false,false,"forbidden",0,null,null));
                rows.put(turn("fixed_genuine_alternative",LAST,TEXT_ALTERNATIVE,true,false,false,"forbidden",0,null,null));
                rows.put(turn("fixed_second_first",FIRST,FIRST_ANSWER,true,false,false,"forbidden",0,null,null));
                rows.put(turn("fixed_object",OBJECT,OBJECT_ANSWER,true,false,false,"forbidden",0,null,null));
                rows.put(turn("fixed_intervening_failed",FAIL,null,false,false,false,"fail",1,null,null));
                rows.put(turn("fixed_unqualified_failed",LAST,CLARIFY,true,false,false,"forbidden",0,null,null));
                rows.put(turn("fixed_standalone",STANDALONE,TEXT_ANSWER,true,false,false,"forbidden",0,null,null));
                rows.put(turn("fixed_derived_prior",OBJECT,"Describe lo que quieres verificar.",true,false,true,"reply",1,"Describe lo que quieres verificar.",null));
                rows.put(turn("fixed_unqualified_derived",LAST,CLARIFY,true,false,false,"forbidden",0,null,null));
                out.putString("marker","LUNA_CAPABILITY_RECEIPT_ACTUAL_SEND_GENUINE_AND_UNQUALIFIED_PASS");
            }else throw new AssertionError("mode");
            out.putString("results",rows.toString());main(a::finish);finish(Activity.RESULT_OK,out);
        }catch(Throwable e){out.putString("failure",android.util.Log.getStackTraceString(e));finish(Activity.RESULT_CANCELED,out);}
    }
}
