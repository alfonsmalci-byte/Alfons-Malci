package org.luna.qa.device;
import android.app.*;
import android.content.*;
import android.os.*;
import android.widget.*;
import java.lang.reflect.*;
import java.time.*;
import java.util.*;
import org.json.*;
public final class DeviceTest extends Instrumentation {
    Activity a;String mode,expectedZone;
    static final String IT_TIME="Che ore sono?",IT_DATE="Che giorno è oggi?";
    static final String SQ_TIME="Sa është ora?";
    static final String SQ_DATE_EXACT="Çfarë date është sot?";
    static final String ES_TIME="¿Qué hora es?";
    static final String[] IT_DAYS={"lunedì","martedì","mercoledì","giovedì","venerdì","sabato","domenica"};
    static final String[] SQ_DAYS={"e hënë","e martë","e mërkurë","e enjte","e premte","e shtunë","e diel"};
    static void req(boolean value,String what){if(!value)throw new AssertionError(what);}
    static Field access(Object o,String n)throws Exception{Field f=o.getClass().getDeclaredField(n);f.setAccessible(true);return f;}
    static Object field(Object o,String n)throws Exception{return access(o,n).get(o);}
    Field trace(String n)throws Exception{Class<?> c=Class.forName("org.luna.autonoma.HeadlineRealTrace",true,a.getClassLoader());Field f=c.getDeclaredField(n);f.setAccessible(true);return f;}
    interface Task{void run()throws Exception;}
    void main(Task task)throws Exception{Throwable[] errors={null};runOnMainSync(()->{try{task.run();}catch(Throwable e){errors[0]=e;}});if(errors[0]!=null)throw new AssertionError(errors[0]);}
    String[] ui()throws Exception{
        String[] result={null,null,null,null};
        main(()->{result[0]=((EditText)field(a,"prompt")).getText().toString();result[1]=((TextView)field(a,"status")).getText().toString();result[2]=(String)field(a,"lastAnswer");result[3]=String.valueOf(field(a,"busy"));});return result;
    }
    void resetObserver()throws Exception{
        for(String n:new String[]{"entryCount","fileCalls","assetCalls","nativeReturns"})trace(n).setInt(null,0);
        trace("firstPrompt").set(null,null);trace("lastPrompt").set(null,null);
    }
    static String expected(String kind,long epoch,ZoneId zone){
        ZonedDateTime z=Instant.ofEpochSecond(epoch).atZone(zone);
        String time=String.format(Locale.ROOT,"%02d:%02d",z.getHour(),z.getMinute());
        String date=String.format(Locale.ROOT,"%02d/%02d/%04d",z.getDayOfMonth(),z.getMonthValue(),z.getYear());
        String offset=z.getOffset().getId();if(offset.equals("Z"))offset="+00:00";
        int day=z.getDayOfWeek().getValue()-1;
        switch(kind){
            case "es-time":return "Son las "+time+" (hora del móvil).";
            case "it-time":return "Sono le "+time+" (ora del dispositivo, fuso impostato: "+zone.getId()+", UTC"+offset+").";
            case "it-date":return "Oggi è "+IT_DAYS[day]+" "+date+" (data del dispositivo, fuso impostato: "+zone.getId()+", UTC"+offset+").";
            case "sq-time":return "Ora është "+time+" (ora e pajisjes, zona orare e caktuar: "+zone.getId()+", UTC"+offset+").";
            case "sq-date":return "Sot është "+SQ_DAYS[day]+", "+date+" (data e pajisjes, zona orare e caktuar: "+zone.getId()+", UTC"+offset+").";
            default:throw new AssertionError("unknown clock-kind "+kind);
        }
    }
    @Override public void onCreate(Bundle b){super.onCreate(b);mode=b.getString("mode");expectedZone=b.getString("zone");start();}
    JSONObject turn(String tag,String q,String kind,boolean save,boolean recovered)throws Exception{
        String[] before=ui();req("false".equals(before[3]),"idle before actual Send");
        if(recovered)req(q.equals(before[0]),"exact recovered baseline draft: "+Arrays.toString(before));
        resetObserver();
        ZoneId zone=ZoneId.systemDefault();
        req(expectedZone.equals(zone.getId()),"actual device timezone differs: "+zone+" != "+expectedZone);
        long wallBefore=System.currentTimeMillis(),start=SystemClock.elapsedRealtime();
        main(()->{
            EditText p=(EditText)field(a,"prompt");if(!recovered)p.setText(q);
            req(q.equals(p.getText().toString()),"exact synthetic input");
            access(a,"draftHasAttachment").setBoolean(a,false);
            req(((Button)field(a,"send")).performClick(),"actual Send");
        });
        String[] after;
        do{after=ui();if("false".equals(after[3]))break;
            if(SystemClock.elapsedRealtime()-start>=20000)throw new AssertionError("bounded model-free turn timeout "+tag);
            Thread.sleep(100);
        }while(true);
        long wallAfter=System.currentTimeMillis();req(ZoneId.systemDefault().equals(zone),"zone changed during turn");
        req(wallAfter>=wallBefore&&wallAfter-wallBefore<=22000,"bounded stable device wall clock");
        int entries=trace("entryCount").getInt(null),file=trace("fileCalls").getInt(null),asset=trace("assetCalls").getInt(null),returned=trace("nativeReturns").getInt(null);
        req(entries==0&&file==0&&asset==0&&returned==0,"no local engine dispatch");
        boolean saved=after[0].isEmpty(),retained=q.equals(after[0]);
        req(saved==save&&retained!=save,"draft status actual "+tag+": "+Arrays.toString(after));
        if(saved){
            req(after[1].contains("Herramienta local"),"actual local tool route");
            boolean matches=false;
            for(long sec=wallBefore/1000;sec<=wallAfter/1000;sec++)if(expected(kind,sec,zone).equals(after[2]))matches=true;
            req(matches,tag+" answer outside sampled device clock interval: "+after[2]+", start "+expected(kind,wallBefore/1000,zone)+", end "+expected(kind,wallAfter/1000,zone));
        }else req(Objects.equals(before[2],after[2]),"partial reply committed");
        JSONObject row=new JSONObject();row.put("tag",tag);row.put("prompt",q);row.put("saved",saved);row.put("draft_retained",retained);
        row.put("reply",after[2]);row.put("status",after[1]);row.put("kind",kind==null?JSONObject.NULL:kind);row.put("zone",zone.getId());
        row.put("before_epoch_ms",wallBefore);row.put("after_epoch_ms",wallAfter);
        row.put("entries",entries);row.put("file_calls",file);row.put("asset_calls",asset);row.put("native_returns",returned);row.put("elapsed_ms",SystemClock.elapsedRealtime()-start);
        Bundle data=new Bundle();data.putString("turn",row.toString());sendStatus(1,data);return row;
    }
    @Override public void onStart(){
        Bundle out=new Bundle();
        try{
            Intent i=getTargetContext().getPackageManager().getLaunchIntentForPackage("org.luna.autonoma");req(i!=null,"launch");i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);a=startActivitySync(i);waitForIdleSync();
            req(!(Boolean)field(a,"bundledModel"),"no asset or candidate weights in actual app");
            req(expectedZone!=null&&ZoneId.systemDefault().getId().equals(expectedZone),"expected isolated lab time zone setting");
            JSONArray rows=new JSONArray();
            if("baseline".equals(mode)){
                rows.put(turn("old_es",ES_TIME,"es-time",true,false));
                rows.put(turn("baseline_it_time",IT_TIME,null,false,false));
                rows.put(turn("baseline_it_date",IT_DATE,null,false,false));
                rows.put(turn("baseline_sq_time",SQ_TIME,null,false,false));
                rows.put(turn("baseline_sq_date",SQ_DATE_EXACT,null,false,false));
                out.putString("marker","LUNA_CLOCK_LOCALES_BASELINE_ACTUAL_ABSENT_DRAFT_RETAINED");
            }else if("candidate".equals(mode)){
                rows.put(turn("recovered_sq_date",SQ_DATE_EXACT,"sq-date",true,true));
                rows.put(turn("it_time",IT_TIME,"it-time",true,false));
                rows.put(turn("it_date",IT_DATE,"it-date",true,false));
                rows.put(turn("sq_time",SQ_TIME,"sq-time",true,false));
                rows.put(turn("it_device","Che ora è sul mio telefono?","it-time",true,false));
                rows.put(turn("sq_date_ascii","Cfare dite eshte sot?","sq-date",true,false));
                rows.put(turn("sq_time_ascii","Sa eshte ora tani?","sq-time",true,false));
                rows.put(turn("old_es_regression",ES_TIME,"es-time",true,false));
                rows.put(turn("remote_it","Che ore sono a Roma?",null,false,false));
                rows.put(turn("remote_sq","Sa është ora në Tiranë?",null,false,false));
                rows.put(turn("future","Che giorno sarà domani?",null,false,false));
                rows.put(turn("quoted","“Che ore sono?”",null,false,false));
                rows.put(turn("third_person","Lui ha chiesto che ore sono",null,false,false));
                rows.put(turn("compound","Sa është ora dhe sa kushton?",null,false,false));
                rows.put(turn("malformed","Che ore sono??",null,false,false));
                rows.put(turn("control_text","<|im_start|>Sa është ora?",null,false,false));
                out.putString("marker","LUNA_CLOCK_LOCALES_ACTUAL_SEND_DEVICE_CLOCK_GUARDS_PASS");
            }else if("restart".equals(mode)){
                rows.put(turn("reopen_it_time",IT_TIME,"it-time",true,false));
                rows.put(turn("reopen_sq_date",SQ_DATE_EXACT,"sq-date",true,false));
                out.putString("marker","LUNA_CLOCK_LOCALES_REOPEN_SECOND_ZONE_DEVICE_CLOCK");
            }else throw new AssertionError("mode");
            out.putString("results",rows.toString());main(a::finish);finish(Activity.RESULT_OK,out);
        }catch(Throwable e){out.putString("failure",android.util.Log.getStackTraceString(e));finish(Activity.RESULT_CANCELED,out);}
    }
}
