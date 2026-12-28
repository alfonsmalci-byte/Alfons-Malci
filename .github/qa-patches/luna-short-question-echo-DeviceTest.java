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
    static final String ES="Que tal te va?",ES_ECHO="Que tal te va!",ES_ANSWER="Estoy lista para conversar contigo.";
    static final String IT="Come funziona una bussola?",IT_ANSWER="Indica il nord magnetico.";
    static final String SQ="Si funksionon një busull?",SQ_ANSWER="Tregon drejtimin e veriut magnetik.";
    static final String DOUBLE="Dónde está la estación central?",DOUBLE_ECHO="Dónde está la estación central!";
    static final String RECOVERY="No tengo una estación concreta identificada.";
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
        if(tag.equals("fixed_es")||tag.equals("fixed_it")||tag.equals("fixed_sq")){
            req(first!=null&&last!=null&&first.contains(q)&&last.contains(q),"actual first and retry literal question");
            req(last.contains("sin copiar el enunciado"),"repair directive added separately");
        }
        if(tag.equals("double_echo"))req(after[1].contains("copió tu solicitud")&&after[1].contains("borrador"),"persistent short echo actual status");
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
                rows.put(turn("baseline_saved_echo",ES,ES_ECHO,true,false,false,"reply",1,ES_ECHO,null));
                rows.put(turn("baseline_retained_it",IT,null,false,false,false,"fail",1,null,null));
                out.putString("marker","LUNA_SHORT_ECHO_BASELINE_ACTUAL_ECHO_SAVED");
            }else if("candidate".equals(mode)){
                rows.put(turn("fixed_it",IT,IT_ANSWER,true,true,false,"reply",2,IT,IT_ANSWER));
                rows.put(turn("fixed_es",ES,ES_ANSWER,true,false,false,"reply",2,ES_ECHO,ES_ANSWER));
                rows.put(turn("fixed_sq",SQ,SQ_ANSWER,true,false,false,"reply",2,"Si funksionon një busull.",SQ_ANSWER));
                rows.put(turn("valid_first","Qué es un faro?","Un faro emite luz para orientar embarcaciones.",true,false,false,"reply",1,"Un faro emite luz para orientar embarcaciones.",null));
                rows.put(turn("literal","Repite literalmente esta pregunta: ¿Qué tal te va?","¿Qué tal te va?",true,false,false,"reply",1,"¿Qué tal te va?",null));
                rows.put(turn("translation","Cómo se dice «buen viaje» en italiano?","Buon viaggio.",true,false,false,"reply",1,"Buon viaggio.",null));
                rows.put(turn("double_echo",DOUBLE,null,false,false,false,"reply",2,DOUBLE_ECHO,DOUBLE));
                out.putString("marker","LUNA_SHORT_ECHO_ACTUAL_SEND_RETRY_AND_DOUBLE_DRAFT_PASS");
            }else if("restart".equals(mode)){
                req(DOUBLE.equals(ui()[0]),"persistent echo draft recovered after process reopen");
                rows.put(turn("recovered_double",DOUBLE,RECOVERY,true,true,false,"reply",1,RECOVERY,null));
                out.putString("marker","LUNA_SHORT_ECHO_REOPEN_DRAFT_AND_VALID_FIRST_PASS");
            }else throw new AssertionError("mode");
            out.putString("results",rows.toString());main(a::finish);finish(Activity.RESULT_OK,out);
        }catch(Throwable e){out.putString("failure",android.util.Log.getStackTraceString(e));finish(Activity.RESULT_CANCELED,out);}
    }
}
