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
    static final String PREV="Que tal te va?", CURRENT="Yo bien,y tú?", BARE="¿Y tú?";
    static final String OTHER="Qué es una brújula?", SOCIAL="¿Cómo estás?";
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
        if(tag.equals("fixed_observed")||tag.equals("fixed_bare")){
            String previous=tag.equals("fixed_observed")?PREV:CURRENT;
            for(String p:new String[]{first,last}){
                req(p!=null&&p.contains("Mensaje anterior del usuario (referencia): «"+previous+"»"),"actual direct predecessor not preserved "+tag+": "+p);
                req(p.contains("Mensaje actual del usuario: «"+q+"»"),"actual current utterance not preserved "+tag+": "+p);
                req(!p.contains("Yo estoy bien."),"invented user state in "+tag);
            }
        }
        if(tag.startsWith("unqualified_")){
            for(String p:new String[]{first,last}){
                req(p!=null&&!p.contains("Mensaje anterior del usuario (referencia):"),"unqualified direct predecessor "+tag+": "+p);
                req(!p.contains("Yo estoy bien."),"invented user state in "+tag);
            }
        }
        if(tag.equals("baseline_observed"))req(first!=null&&first.contains(q)&&!first.contains("Mensaje anterior del usuario (referencia):"),"baseline screenshot form not reproduced");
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
                rows.put(turn("baseline_prev",PREV,"Estoy disponible para conversar.",true,false,false,"reply",1,"Estoy disponible para conversar.",null));
                rows.put(turn("baseline_observed",CURRENT,"Me encuentro preparada para seguir charlando.",true,false,false,"reply",1,"Me encuentro preparada para seguir charlando.",null));
                rows.put(turn("baseline_social",SOCIAL,"Estoy aquí para conversar contigo.",true,false,false,"reply",1,"Estoy aquí para conversar contigo.",null));
                rows.put(turn("baseline_bare",BARE,"Me tienes disponible.",true,false,false,"reply",1,"Me tienes disponible.",null));
                out.putString("marker","LUNA_SOCIAL_BASELINE_ACTUAL_SEND_OBSERVED_FORM");
            }else if("candidate".equals(mode)){
                rows.put(turn("fixed_prev",PREV,"Me encuentro disponible para hablar contigo.",true,false,false,"reply",1,"Me encuentro disponible para hablar contigo.",null));
                rows.put(turn("fixed_observed",CURRENT,"Estoy preparada para responderte.",true,false,false,"reply",2,CURRENT,"Estoy preparada para responderte."));
                rows.put(turn("fixed_bare",BARE,"Sigo disponible para seguir contigo la conversación.",true,false,false,"reply",1,"Sigo disponible para seguir contigo la conversación.",null));
                rows.put(turn("unrelated_prev",OTHER,"La aguja indica el norte magnético.",true,false,false,"reply",1,"La aguja indica el norte magnético.",null));
                rows.put(turn("unqualified_unrelated",BARE,"Puedo explicarlo desde otra perspectiva.",true,false,false,"reply",1,"Puedo explicarlo desde otra perspectiva.",null));
                rows.put(turn("derived_prev",PREV,"Estoy lista para escuchar.",true,false,true,"reply",1,"Estoy lista para escuchar.",null));
                rows.put(turn("unqualified_derived",BARE,"Puedo continuar si así lo deseas.",true,false,false,"reply",1,"Puedo continuar si así lo deseas.",null));
                rows.put(turn("failed_prev",SOCIAL,null,false,false,false,"fail",1,null,null));
                rows.put(turn("unqualified_failed",BARE,"Estoy disponible para lo que me preguntes.",true,false,false,"reply",1,"Estoy disponible para lo que me preguntes.",null));
                out.putString("marker","LUNA_SOCIAL_ACTUAL_SEND_DIRECT_RECEIPT_AND_UNQUALIFIED_CONTROLS_PASS");
            }else throw new AssertionError("mode");
            out.putString("results",rows.toString());main(a::finish);finish(Activity.RESULT_OK,out);
        }catch(Throwable e){out.putString("failure",android.util.Log.getStackTraceString(e));finish(Activity.RESULT_CANCELED,out);}
    }
}
