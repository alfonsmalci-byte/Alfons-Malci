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
    static final String IT="Converti 80 mph in km/h";
    static final String SQ="Sa km/h janë 80 mph?";
    static final String REVERSE="Quanto fa 100 km/h in mph?";
    static final String ES="Convierte 1,25 mph a km/h";
    static final String ES_RESULT="Velocidad: 1,25 mph = 2,01168 km/h. No es una distancia.";
    static final String IT_RESULT="Velocità: 80 mph = 128,74752 km/h. Non è una distanza.";
    static final String SQ_RESULT="Shpejtësia: 80 mph = 128,74752 km/h. Kjo nuk është një distancë.";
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
    @Override public void onCreate(Bundle b){super.onCreate(b);mode=b.getString("mode");start();}
    JSONObject turn(String tag,String q,String expected,boolean save,boolean recovered,boolean derived)throws Exception{
        String[] before=ui();req("false".equals(before[3]),"idle before actual Send");
        if(recovered)req(q.equals(before[0]),"exact recovered baseline draft: "+Arrays.toString(before));
        resetObserver();
        main(()->{
            EditText p=(EditText)field(a,"prompt");
            if(!recovered)p.setText(q);
            req(q.equals(p.getText().toString()),"exact synthetic input");
            access(a,"draftHasAttachment").setBoolean(a,derived);
            req(((Button)field(a,"send")).performClick(),"actual Send");
        });
        String[] after;long start=SystemClock.elapsedRealtime();
        do{after=ui();if("false".equals(after[3]))break;
            if(SystemClock.elapsedRealtime()-start>=20000)throw new AssertionError("bounded model-free turn timeout "+tag);
            Thread.sleep(100);
        }while(true);
        int entries=trace("entryCount").getInt(null),file=trace("fileCalls").getInt(null),asset=trace("assetCalls").getInt(null),returned=trace("nativeReturns").getInt(null);
        req(entries==0&&file==0&&asset==0&&returned==0,"no local engine dispatch");
        boolean saved=after[0].isEmpty(),retained=q.equals(after[0]);
        req(saved==save&&retained!=save,"draft status actual "+tag+": "+Arrays.toString(after));
        if(saved){
            req(after[1].contains("Herramienta local"),"actual local tool route");
            req(expected.equals(after[2]),tag+" exact reply: "+after[2]+" != "+expected);
        }else req(Objects.equals(before[2],after[2]),"partial reply committed");
        JSONObject row=new JSONObject();row.put("tag",tag);row.put("prompt",q);row.put("saved",saved);row.put("draft_retained",retained);
        row.put("reply",after[2]);row.put("status",after[1]);row.put("derived",derived);row.put("entries",entries);row.put("file_calls",file);row.put("asset_calls",asset);row.put("native_returns",returned);row.put("elapsed_ms",SystemClock.elapsedRealtime()-start);
        Bundle data=new Bundle();data.putString("turn",row.toString());sendStatus(1,data);return row;
    }
    @Override public void onStart(){
        Bundle out=new Bundle();
        try{
            Intent i=getTargetContext().getPackageManager().getLaunchIntentForPackage("org.luna.autonoma");req(i!=null,"launch");i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);a=startActivitySync(i);waitForIdleSync();
            req(!(Boolean)field(a,"bundledModel"),"no asset or candidate weights in actual app");
            JSONArray rows=new JSONArray();
            if("baseline".equals(mode)){
                rows.put(turn("old_es",ES,ES_RESULT,true,false,false));
                rows.put(turn("baseline_reverse",REVERSE,null,false,false,false));
                rows.put(turn("baseline_it",IT,null,false,false,false));
                rows.put(turn("baseline_sq",SQ,null,false,false,false));
                out.putString("marker","LUNA_SPEED_LOCALES_BASELINE_ACTUAL_ABSENT_DRAFT_RETAINED");
            }else if("candidate".equals(mode)){
                rows.put(turn("recovered_sq",SQ,SQ_RESULT,true,true,false));
                rows.put(turn("it_direct",IT,IT_RESULT,true,false,false));
                rows.put(turn("it_reverse",REVERSE,"Velocità: 100 km/h ≈ 62,137119 mph. Non è una distanza.",true,false,false));
                rows.put(turn("sq_reverse_exact","Shndërro 128.74752 km/h në mph","Shpejtësia: 128,74752 km/h = 80 mph. Kjo nuk është një distancë.",true,false,false));
                rows.put(turn("it_full_unit","Quanti chilometri all’ora sono 80 mph?",IT_RESULT,true,false,false));
                rows.put(turn("sq_full_unit","Sa kilometra në orë janë 80 mph?",SQ_RESULT,true,false,false));
                rows.put(turn("it_ambiguous","Converti 1.200 mph in km/h","Il numero è ambiguo: può indicare decimali o migliaia. Scrivilo senza separatore delle migliaia o chiarisci il decimale.",true,false,false));
                rows.put(turn("sq_ambiguous","Konverto 1,200 mph në km/h","Numri është i paqartë: mund të tregojë shifra dhjetore ose mijëshe. Shkruaje pa ndarës mijëshe ose sqaro pjesën dhjetore.",true,false,false));
                rows.put(turn("it_same_unit","Converti 80 mph in mph","Indica due unità diverse: mph e km/h.",true,false,false));
                rows.put(turn("sq_same_unit","Konverto 80 km/h në km/h","Trego dy njësi të ndryshme: mph dhe km/h.",true,false,false));
                rows.put(turn("sq_negative","Konverto -1 km/h në mph","Trego një shpejtësi jo negative.",true,false,false));
                rows.put(turn("derived","Converti 80 mph in km/h","No hice la conversión. Escribe la pregunta directamente, sin adjuntos ni dictado.",true,false,true));
                rows.put(turn("old_es_regression",ES,ES_RESULT,true,false,false));
                rows.put(turn("it_dimension","Quanti chilometri sono 80 mph?",null,false,false,false));
                rows.put(turn("sq_dimension","Sa kilometra janë 80 mph?",null,false,false,false));
                rows.put(turn("it_compound","Converti 80 mph in km/h e racconta una storia",null,false,false,false));
                rows.put(turn("sq_quote","“Sa km/h janë 80 mph?”",null,false,false,false));
                rows.put(turn("third_person","Lei ha scritto converti 80 mph in km/h",null,false,false,false));
                rows.put(turn("malformed","Converti 1,2.3 mph in km/h",null,false,false,false));
                rows.put(turn("homograph","Converti 80 mph in Km/h",null,false,false,false));
                out.putString("marker","LUNA_SPEED_LOCALES_ACTUAL_SEND_EXACT_UNIT_GUARDS_PASS");
            }else if("restart".equals(mode)){
                rows.put(turn("reopen_decimal","Konverto 40,0 mph në km/h","Shpejtësia: 40 mph = 64,37376 km/h. Kjo nuk është një distancë.",true,false,false));
                out.putString("marker","LUNA_SPEED_LOCALES_REOPEN_DECIMAL_EXACT");
            }else throw new AssertionError("mode");
            out.putString("results",rows.toString());main(a::finish);finish(Activity.RESULT_OK,out);
        }catch(Throwable e){out.putString("failure",android.util.Log.getStackTraceString(e));finish(Activity.RESULT_CANCELED,out);}
    }
}
