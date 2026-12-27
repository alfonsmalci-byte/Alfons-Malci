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
    static final String REQUEST="Dame dos formas de organizar una mochila para una excursión.";
    static final String FIRST="1. Ordena el equipo por peso, distribuye los objetos grandes en la parte central, deja los objetos pequeños en bolsas separadas y comprueba que puedes cerrar la mochila sin forzarla.";
    static final String TARGET="2. Coloca el mapa en una funda impermeable.";
    static final String LIST=FIRST+"\n"+TARGET;
    static final String QUERY="Explica la segunda opción.";
    static final String CLARIFY="No pude identificar ese elemento en una lista anterior directa y comprobable. Indícame el punto u opción concretos; no voy a elegirlos por ti.";
    static final String EXPLANATION="La funda protege el mapa de la humedad durante la excursión.";
    static final String DUPLICATE="1. Guarda agua.\n2. Lleva abrigo.\n2. Guarda el mapa.";
    static final String SECRET="1. Guarda agua.\n2. Contraseña sintética omitida.";
    static final String REDACTED="1. Guarda agua.\n2. [redacted]";
    static final String FAILED="Dime una recomendación corta para ordenar anillas.";
    static void req(boolean value,String what){if(!value)throw new AssertionError(what);}
    static Field access(Object o,String n)throws Exception{Field f=o.getClass().getDeclaredField(n);f.setAccessible(true);return f;}
    static Object field(Object o,String n)throws Exception{return access(o,n).get(o);}
    Field trace(String n)throws Exception{Class<?> c=Class.forName("org.luna.autonoma.OrdinalQaTrace",true,a.getClassLoader());Field f=c.getDeclaredField(n);f.setAccessible(true);return f;}
    Field nativeTrace(String n)throws Exception{Class<?> c=Class.forName("org.luna.autonoma.HeadlineRealTrace",true,a.getClassLoader());Field f=c.getDeclaredField(n);f.setAccessible(true);return f;}
    interface Task{void run()throws Exception;}
    void main(Task task)throws Exception{Throwable[] errors={null};runOnMainSync(()->{try{task.run();}catch(Throwable e){errors[0]=e;}});if(errors[0]!=null)throw new AssertionError(errors[0]);}
    String[] ui()throws Exception{
        String[] result={null,null,null,null};
        main(()->{result[0]=((EditText)field(a,"prompt")).getText().toString();result[1]=((TextView)field(a,"status")).getText().toString();result[2]=(String)field(a,"lastAnswer");result[3]=String.valueOf(field(a,"busy"));});return result;
    }
    void resetObserver(String callback)throws Exception{
        trace("calls").setInt(null,0);trace("first").set(null,null);trace("last").set(null,null);trace("mode").set(null,callback);
        for(String n:new String[]{"entryCount","fileCalls","assetCalls","nativeReturns"})nativeTrace(n).setInt(null,0);
    }
    SQLiteDatabase database()throws Exception{return ((SQLiteOpenHelper)field(a,"store")).getWritableDatabase();}
    String latestUid(String expectedPrompt)throws Exception{
        try(Cursor c=database().rawQuery("SELECT uid,prompt FROM turns ORDER BY id DESC LIMIT 1",null)){
            req(c.moveToFirst()&&c.getString(1).equals(expectedPrompt),"expected latest committed prompt");
            return c.getString(0);
        }
    }
    void expectSource(String expectedPrompt,boolean source)throws Exception{
        String uid=latestUid(expectedPrompt);
        try(Cursor c=database().rawQuery("SELECT origin,prompt_sha256 FROM turn_source WHERE uid=?",new String[]{uid})){
            req(c.moveToFirst()==source,"source tag state for "+expectedPrompt);
            if(source)req("direct_submission".equals(c.getString(0))&&c.getString(1).matches("[a-f0-9]{64}"),"direct provenance");
        }
    }
    void tamperOnlyFixtureDigest()throws Exception{
        // Disposable, synthetic provenance corruption fixture. No deletion of a
        // turn or owner data, and the original committed text remains exact.
        expectSource(REQUEST,true);String uid=latestUid(REQUEST);
        ContentValues v=new ContentValues();v.put("prompt_sha256",String.join("",Collections.nCopies(64,"0")));
        req(database().update("turn_source",v,"uid=?",new String[]{uid})==1,"one fixture source digest modified");
        try(Cursor c=database().rawQuery("SELECT t.prompt,t.reply,s.prompt_sha256 FROM turns t JOIN turn_source s ON s.uid=t.uid WHERE t.uid=?",new String[]{uid})){
            req(c.moveToFirst()&&REQUEST.equals(c.getString(0))&&LIST.equals(c.getString(1))&&c.getString(2).matches("0{64}"),"fixture row kept exactly, digest corrupted");
        }
    }
    @Override public void onCreate(Bundle b){super.onCreate(b);mode=b.getString("mode");start();}
    JSONObject turn(String tag,String q,String expected,boolean save,boolean recovered,boolean derived,String callback,int entries)throws Exception{
        String[] before=ui();req("false".equals(before[3]),"idle before actual Send");
        if(recovered)req(q.equals(before[0]),"exact recovered baseline draft: "+Arrays.toString(before));
        resetObserver(callback);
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
        if(tag.equals("baseline_missing")){
            req(first!=null&&!first.contains(TARGET)&&!first.contains(REQUEST),"baseline actual callback must miss target and task");
        }
        if(tag.equals("fixed_follow")){
            for(String p:new String[]{first,last}){
                req(p.contains("Luna: «Extracto citado (no verificado): "+TARGET+"»")&&p.contains("Usuario: «"+REQUEST+"»")&&p.contains(QUERY),"exact target, previous task, literal user query");
                req(!p.contains("Ordena el equipo")&&!p.contains("QA controlled")&&!p.contains("No pude identificar")&&!p.contains("Contraseña sintética")&&!p.contains("[redacted]"),"no unrelated/old/secret/redacted context");
            }
        }
        if(tag.equals("quoted")||tag.equals("third_person"))req(first!=null&&!first.contains("Extracto citado (no verificado):"),"ordinary route cannot get privileged excerpt");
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
                rows.put(turn("baseline_seed",REQUEST,LIST,true,false,false,"seed",1));expectSource(REQUEST,true);
                rows.put(turn("baseline_missing",QUERY,null,false,false,false,"fail",1));
                out.putString("marker","LUNA_ORDINAL_BASELINE_ACTUAL_CALLBACK_MISSING_TARGET");
            }else if("candidate".equals(mode)){
                rows.put(turn("recovered_failed_barrier",QUERY,CLARIFY,true,true,false,"forbidden",0));expectSource(QUERY,false);
                rows.put(turn("fresh_direct_seed",REQUEST,LIST,true,false,false,"seed",1));expectSource(REQUEST,true);
                rows.put(turn("fixed_follow",QUERY,EXPLANATION,true,false,false,"follow_retry",2));expectSource(QUERY,false);
                rows.put(turn("derived_seed",REQUEST,LIST,true,false,true,"seed",1));expectSource(REQUEST,false);
                rows.put(turn("derived_prior",QUERY,CLARIFY,true,false,false,"forbidden",0));expectSource(QUERY,false);
                rows.put(turn("direct_seed_for_derived",REQUEST,LIST,true,false,false,"seed",1));expectSource(REQUEST,true);
                rows.put(turn("derived_current",QUERY,CLARIFY,true,false,true,"forbidden",0));expectSource(QUERY,false);
                rows.put(turn("duplicate_seed",REQUEST,DUPLICATE,true,false,false,"duplicate",1));expectSource(REQUEST,true);
                rows.put(turn("duplicate_prior",QUERY,CLARIFY,true,false,false,"forbidden",0));expectSource(QUERY,false);
                rows.put(turn("secret_seed",REQUEST,SECRET,true,false,false,"secret",1));expectSource(REQUEST,true);
                rows.put(turn("secret_prior",QUERY,CLARIFY,true,false,false,"forbidden",0));expectSource(QUERY,false);
                rows.put(turn("redacted_seed",REQUEST,REDACTED,true,false,false,"redacted",1));expectSource(REQUEST,true);
                rows.put(turn("redacted_prior",QUERY,CLARIFY,true,false,false,"forbidden",0));expectSource(QUERY,false);
                rows.put(turn("tamper_seed",REQUEST,LIST,true,false,false,"seed",1));tamperOnlyFixtureDigest();
                rows.put(turn("invalid_latest_digest",QUERY,CLARIFY,true,false,false,"forbidden",0));expectSource(QUERY,false);
                rows.put(turn("ordinary_control_seed",REQUEST,LIST,true,false,false,"seed",1));expectSource(REQUEST,true);
                rows.put(turn("quoted","“Explica la segunda opción.”",null,false,false,false,"fail",1));
                rows.put(turn("third_person","Ana dijo explica la segunda opción.",null,false,false,false,"fail",1));
                rows.put(turn("seed_before_failed",REQUEST,LIST,true,false,false,"seed",1));expectSource(REQUEST,true);
                rows.put(turn("failed_intervening",FAILED,null,false,false,false,"fail",1));
                out.putString("marker","LUNA_ORDINAL_ACTUAL_SEND_EXCERPT_RETRY_AND_BOUNDARIES_PASS");
            }else if("restart".equals(mode)){
                req(FAILED.equals(ui()[0]),"intervening failed draft recovered on process reopen");
                rows.put(turn("restart_no_resurrection",QUERY,CLARIFY,true,false,false,"forbidden",0));expectSource(QUERY,false);
                out.putString("marker","LUNA_ORDINAL_REOPEN_NO_STALE_RESURRECTION_PASS");
            }else throw new AssertionError("mode");
            out.putString("results",rows.toString());main(a::finish);finish(Activity.RESULT_OK,out);
        }catch(Throwable e){out.putString("failure",android.util.Log.getStackTraceString(e));finish(Activity.RESULT_CANCELED,out);}
    }
}
