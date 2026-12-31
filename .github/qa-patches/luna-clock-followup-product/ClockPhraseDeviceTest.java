package org.luna.qa.device;
import android.app.*;
import android.content.*;
import android.os.*;
import android.widget.*;
import java.io.IOException;
import java.lang.reflect.*;
import java.util.concurrent.atomic.AtomicInteger;
import org.json.*;
import java.time.*;
import java.time.format.DateTimeFormatter;
import java.util.Locale;

public final class ClockPhraseDeviceTest extends Instrumentation {
    private static final String DATE="Sabes que día es hoy?", TIME="Y que hora es?";
    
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

    void rejectMissing(String query)throws Exception{
        String[] result=submit(query);
        req(query.equals(result[0]),"baseline must show exact unserved draft");
        req(result[1].contains("El modelo incluido no está disponible"),"baseline did not reach unavailable local-model route: "+result[1]);
        req("= 37".equals(result[2]),"prior history changed during baseline failure");
    }
    void clock(String query,boolean date,JSONArray rows)throws Exception{
        Instant before=Instant.now(); ZoneId zone=ZoneId.systemDefault();
        String[] result=submit(query);
        Instant after=Instant.now();
        req(!after.isBefore(before)&&Duration.between(before,after).toSeconds()<25,"bounded real-clock query");
        DateTimeFormatter f=DateTimeFormatter.ofPattern(date?"EEEE d 'de' MMMM 'de' uuuu":"HH:mm",new Locale("es","ES"));
        String prefix=date?"Hoy es ":"Son las ",suffix=date?".":" (hora del móvil).";
        String start=prefix+before.atZone(zone).format(f)+suffix,end=prefix+after.atZone(zone).format(f)+suffix;
        req(result[0].isEmpty()&&result[1].contains("Herramienta local"),"actual Send did not select local tool");
        req(result[2].equals(start)||result[2].equals(end),"device clock not within actual time bracket: "+result[2]);
        rows.put(new JSONObject().put("prompt",query).put("reply",result[2]).put("zone",zone.getId()));
    }
    @Override public void onStart(){
        Bundle out=new Bundle();
        try{
            Intent i=getTargetContext().getPackageManager().getLaunchIntentForPackage("org.luna.autonoma");req(i!=null,"launch");i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);a=startActivitySync(i);waitForIdleSync();
            req(!(Boolean)field(a,"bundledModel"),"no weights");
            Field verified=a.getClass().getDeclaredField("FREE_ACCOUNT_POLICY_VERIFIED");verified.setAccessible(true);req(!verified.getBoolean(null),"free account policy must remain false");
            JSONArray rows=new JSONArray();
            if("baseline".equals(mode)){
                rows.put(calc("19+6×3","= 37"));
                rejectMissing(DATE);rejectMissing(TIME);
                out.putString("marker","EXACT_BASELINE_TWO_NATURAL_CLOCK_PROMPTS_MISS_PASS");
            }else if("candidate".equals(mode)){
                String[] before=ui();req(TIME.equals(before[0])&&"= 37".equals(before[2]),"same-signature update did not preserve draft/history");
                clock(TIME,false,rows);clock(DATE,true,rows);
                out.putString("marker","CANDIDATE_ACTUAL_CLOCK_SEND_TWO_PROMPTS_PASS");
            }else throw new AssertionError("mode");
            out.putString("results",rows.toString());main(a::finish);finish(Activity.RESULT_OK,out);
        }catch(Throwable e){out.putString("failure",android.util.Log.getStackTraceString(e));finish(Activity.RESULT_CANCELED,out);}
    }
}
