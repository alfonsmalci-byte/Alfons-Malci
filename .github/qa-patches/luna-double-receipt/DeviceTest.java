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
    static final String CALC87="17+35×2";
    static final String CALC20="10×4÷2";
    static final String DOUBLE="Ahora duplica ese resultado";
    static final String MISSING="No encuentro un cálculo anterior que pueda comprobar.";
    static final String FAIL="Qué significa la palabra aurora?";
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
    void failDraft()throws Exception{
        reset(null);trace("mode").set(null,"fail");
        long start=SystemClock.elapsedRealtime();
        main(()->{EditText p=(EditText)field(a,"prompt");p.setText(FAIL);access(a,"draftHasAttachment").setBoolean(a,false);req(((Button)field(a,"send")).performClick(),"actual failed Send");});
        String[] after;do{after=ui();if("false".equals(after[3]))break;if(SystemClock.elapsedRealtime()-start>=20000)throw new AssertionError("bounded failure timeout");Thread.sleep(100);}while(true);
        req(FAIL.equals(after[0]),"failed draft retained");
        req(after[1].contains("QA controlled callback stopped"),"controlled error status "+after[1]);
        req(trace("calls").getInt(null)==1,"one failed callback");
        for(String n:new String[]{"entryCount","fileCalls","assetCalls","nativeReturns"})req(nativeTrace(n).getInt(null)==0,"no production engine dispatch");
        Bundle b=new Bundle();b.putString("failure_control","FAILED_DRAFT_RETAINED_NO_MODEL_NO_SAVE");sendStatus(1,b);
    }
    void exact(JSONArray rows,String tag,String q,boolean derived,String expected)throws Exception{
        JSONObject row=turn(tag,q,null,derived,s(expected),s());
        req(row.getString("reply").equals(expected),"exact reply "+tag);
        rows.put(row);
    }
    @Override public void onStart(){
        Bundle out=new Bundle();
        try{
            Intent i=getTargetContext().getPackageManager().getLaunchIntentForPackage("org.luna.autonoma");req(i!=null,"launch");i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);a=startActivitySync(i);waitForIdleSync();
            req(!(Boolean)field(a,"bundledModel"),"no model weights");
            JSONArray rows=new JSONArray();
            if("baseline".equals(mode)){
                exact(rows,"old_calc",CALC87,false,"= 87");
                failDraft();
                exact(rows,"old_stale",DOUBLE,false,"= 174");
                exact(rows,"old_derived",CALC20,true,"= 20");
                exact(rows,"old_derived_double",DOUBLE,false,"= 40");
                out.putString("marker","LUNA_DOUBLE_RECEIPT_BASELINE_STALE_AND_DERIVED_PASS");
            }else if("candidate".equals(mode)){
                exact(rows,"new_calc",CALC87,false,"= 87");
                exact(rows,"acknowledged_double",DOUBLE,false,"= 174");
                exact(rows,"new_calc_20",CALC20,false,"= 20");
                failDraft();
                exact(rows,"stale_double_rejected",DOUBLE,false,MISSING);
                exact(rows,"new_derived",CALC20,true,"= 20");
                exact(rows,"derived_double_rejected",DOUBLE,false,MISSING);
                exact(rows,"new_calc_again",CALC87,false,"= 87");
                exact(rows,"attachment_current_double_rejected",DOUBLE,true,MISSING);
                out.putString("marker","LUNA_DOUBLE_RECEIPT_CANDIDATE_ACTUAL_SEND_PASS");
            }else throw new AssertionError("mode");
            out.putString("results",rows.toString());main(a::finish);finish(Activity.RESULT_OK,out);
        }catch(Throwable e){out.putString("failure",android.util.Log.getStackTraceString(e));finish(Activity.RESULT_CANCELED,out);}
    }
}
