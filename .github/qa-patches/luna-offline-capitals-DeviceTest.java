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
    static final String ALBANIAN="Përgjigju vetëm me emrin e qytetit: Cili është kryeqyteti i Shqipërisë?";
    static final String PROVENANCE="Consulta local · Wikidata + GeoNames · corte 2026-12-27";
    static final String[] CONTROLS={
        "“¿Cuál es la capital de Italia?”",
        "¿Cuál es la capital de Italia y cuánto vale mi casa?",
        "¿Cuál es la capital de mi empresa?",
        "¿Cuál era la capital de Italia?",
        "Qual è la capitale di rischio?",
        "Përkthe: Cili është kryeqyteti i Shqipërisë?"
    };
    static void req(boolean value,String what){if(!value)throw new AssertionError(what);}
    static Object field(Object o,String n)throws Exception{Field f=o.getClass().getDeclaredField(n);f.setAccessible(true);return f.get(o);}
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
    JSONObject turn(String tag,String q,String expected,boolean lookup,boolean recovered)throws Exception{
        String[] before=ui();req("false".equals(before[3]),"idle before actual Send");
        if(recovered)req(q.equals(before[0]),"exact recovered baseline draft: "+Arrays.toString(before));
        resetObserver();
        main(()->{
            EditText p=(EditText)field(a,"prompt");if(!recovered)p.setText(q);
            req(q.equals(p.getText().toString()),"exact synthetic input");
            req(((Button)field(a,"send")).performClick(),"actual Send");
        });
        String[] after;long start=SystemClock.elapsedRealtime();
        do{after=ui();if("false".equals(after[3]))break;
            if(SystemClock.elapsedRealtime()-start>=20000)throw new AssertionError("bounded model-free turn timeout "+tag);
            Thread.sleep(100);
        }while(true);
        int entries=trace("entryCount").getInt(null),file=trace("fileCalls").getInt(null),asset=trace("assetCalls").getInt(null),returned=trace("nativeReturns").getInt(null);
        req(file==0&&asset==0&&returned==0,"no native model used");
        boolean saved=after[0].isEmpty(),retained=q.equals(after[0]);
        req(saved||retained,"draft mutated: "+Arrays.toString(after));
        if(retained)req(Objects.equals(before[2],after[2]),"partial reply committed");
        if(lookup){
            req(saved&&!retained&&entries==0&&after[1].contains(PROVENANCE),"explicit local lookup: "+Arrays.toString(after));
            req(expected.equals(after[2]),"exact grounded reply "+tag+": "+after[2]);
        }else{
            req(!after[1].contains(PROVENANCE),"ordinary task hijacked by lookup");
            if(tag.equals("baseline_albanian"))req(retained&&!saved,"prior actual no-model route unexpectedly answered");
            if(tag.equals("seed"))req(saved&&after[1].contains("Herramienta local")&&after[2].contains("87"),"old-history seed");
        }
        JSONObject row=new JSONObject();row.put("tag",tag);row.put("prompt",q);row.put("saved",saved);row.put("draft_retained",retained);
        row.put("reply",after[2]);row.put("status",after[1]);row.put("lookup",lookup);row.put("entries",entries);row.put("file_calls",file);row.put("asset_calls",asset);row.put("native_returns",returned);row.put("elapsed_ms",SystemClock.elapsedRealtime()-start);
        Bundle data=new Bundle();data.putString("turn",row.toString());sendStatus(1,data);return row;
    }
    static String es(String city){return city+". Fuente local: Wikidata y GeoNames, datos del 2026-12-27.";}
    static String it(String city){return city+". Fonte locale: Wikidata e GeoNames, dati del 2026-12-27.";}
    static String sq(String city){return city+". Burimi lokal: Wikidata dhe GeoNames, të dhëna të datës 2026-12-27.";}
    static String mes(){return "No tengo una capital única verificada para esa consulta en mi tabla local de 16 países. No he consultado Internet.";}
    static String mit(){return "Non ho una capitale unica verificata per questa richiesta nella tabella locale di 16 paesi. Non ho consultato Internet.";}
    static String msq(){return "Nuk kam një kryeqytet të vetëm të verifikuar për këtë pyetje në tabelën lokale me 16 vende. Nuk kam kërkuar në internet.";}
    @Override public void onStart(){
        Bundle out=new Bundle();
        try{
            Intent i=getTargetContext().getPackageManager().getLaunchIntentForPackage("org.luna.autonoma");req(i!=null,"launch");i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);a=startActivitySync(i);waitForIdleSync();
            req(!(Boolean)field(a,"bundledModel"),"no asset or candidate weights in actual app");
            JSONArray rows=new JSONArray();
            if("baseline".equals(mode)){
                rows.put(turn("seed","17+35×2",null,false,false));
                for(int n=0;n<CONTROLS.length;n++)rows.put(turn("control"+n,CONTROLS[n],null,false,false));
                rows.put(turn("baseline_albanian",ALBANIAN,null,false,false));
                out.putString("marker","LUNA_CAPITALS_BASELINE_ROUTE_ABSENT_DRAFT_RETAINED");
            }else if("candidate".equals(mode)){
                rows.put(turn("actual_albanian_recovered",ALBANIAN,"Tirana",true,true));
                rows.put(turn("es_belgium","¿Cuál es la capital de Bélgica?",es("Bruselas"),true,false));
                rows.put(turn("es_spain_only","Responde solo con el nombre de la ciudad: ¿Cuál es la capital de España?","Madrid",true,false));
                rows.put(turn("es_canada","¿Cuál es la capital de Canadá?",es("Ottawa"),true,false));
                rows.put(turn("it_italy","Qual è la capitale dell'Italia?",it("Roma"),true,false));
                rows.put(turn("it_sweden_only","Rispondi solo con il nome della città: Qual è la capitale della Svezia?","Stoccolma",true,false));
                rows.put(turn("it_austria","Qual è la capitale dell’Austria?",it("Vienna"),true,false));
                rows.put(turn("sq_italy","Cili është kryeqyteti i Italisë?",sq("Romë"),true,false));
                rows.put(turn("sq_spain_only","Përgjigju vetëm me emrin e qytetit: Cili është kryeqyteti i Spanjës?","Madridi",true,false));
                rows.put(turn("sq_romania","Cili është kryeqyteti i Rumanisë?",sq("Bukureshti"),true,false));
                rows.put(turn("ambiguous","¿Cuál es la capital de Congo?",mes(),true,false));
                rows.put(turn("multiple","¿Cuáles son las capitales de Italia y España?",mes(),true,false));
                rows.put(turn("unknown","¿Cuál es la capital del país Atlantis?",mes(),true,false));
                rows.put(turn("unknown_it","Qual è la capitale di Atlantide?",mit(),true,false));
                rows.put(turn("disputed_sq","Cili është kryeqyteti i Kosovës?",msq(),true,false));
                for(int n=0;n<CONTROLS.length;n++)rows.put(turn("control"+n,CONTROLS[n],null,false,false));
                out.putString("marker","LUNA_CAPITALS_ACTUAL_SEND_SOURCE_AND_CONTROLS_PASS");
            }else if("restart".equals(mode)){
                req(CONTROLS[CONTROLS.length-1].equals(ui()[0])||ui()[0].isEmpty(),"restart last draft represented exactly");
                req(!ui()[1].contains("Generando"),"restart settled");
                out.putString("marker","LUNA_CAPITALS_RESTART_NO_PENDING_GENERATION");
            }else throw new AssertionError("mode");
            out.putString("results",rows.toString());main(a::finish);finish(Activity.RESULT_OK,out);
        }catch(Throwable e){out.putString("failure",android.util.Log.getStackTraceString(e));finish(Activity.RESULT_CANCELED,out);}
    }
}
