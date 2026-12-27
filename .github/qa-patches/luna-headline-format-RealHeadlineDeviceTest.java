package org.luna.qa.device;
import android.app.*;
import android.content.*;
import android.os.*;
import android.widget.*;
import java.lang.reflect.*;
import java.util.*;
import java.io.*;
import java.util.regex.*;
import org.json.*;
public final class DeviceTest extends Instrumentation {
    Activity a;
    static final String SHORT="La orquesta municipal toca en Tirana el sábado. Redacta un titular de hasta seis palabras sobre el concierto. Incluye Tirana y termina exactamente con FINAL.";
    static void req(boolean value,String what){if(!value)throw new AssertionError(what);}
    static Object field(Object o,String n)throws Exception{
        Field f=o.getClass().getDeclaredField(n);f.setAccessible(true);return f.get(o);
    }
    Field trace(String n)throws Exception{
        Class<?> c=Class.forName("org.luna.autonoma.HeadlineRealTrace",true,a.getClassLoader());
        Field f=c.getDeclaredField(n);f.setAccessible(true);return f;
    }
    interface Task{void run()throws Exception;}
    void main(Task task)throws Exception{
        Throwable[] errors={null};runOnMainSync(()->{try{task.run();}catch(Throwable e){errors[0]=e;}});
        if(errors[0]!=null)throw new AssertionError(errors[0]);
    }
    String[] ui()throws Exception{
        String[] result={null,null,null,null};
        main(()->{result[0]=((EditText)field(a,"prompt")).getText().toString();
            result[1]=((TextView)field(a,"status")).getText().toString();result[2]=(String)field(a,"lastAnswer");result[3]=String.valueOf(field(a,"busy"));});return result;
    }
    long rss()throws Exception{
        try(BufferedReader r=new BufferedReader(new FileReader("/proc/self/status"))){for(String l;(l=r.readLine())!=null;)if(l.startsWith("VmRSS:"))return Long.parseLong(l.split("\\s+")[1]);}return -1;
    }
    static boolean structural(String answer){
        if(answer==null||answer.indexOf('\n')>=0||answer.indexOf('\r')>=0)return false;
        String t=answer.trim();if(!t.matches("(?s).+[ \\t]FINAL$"))return false;
        Matcher words=Pattern.compile("[\\p{L}\\p{M}\\p{N}]+").matcher(t);int count=0;boolean place=false;
        while(words.find()){count++;if(words.group().equals("Tirana"))place=true;}
        return place&&count<=6;
    }
    @Override public void onCreate(Bundle b){super.onCreate(b);start();}
    @Override public void onStart(){
        Bundle out=new Bundle();
        try{
            Intent i=getTargetContext().getPackageManager().getLaunchIntentForPackage("org.luna.autonoma");req(i!=null,"launch");i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);a=startActivitySync(i);waitForIdleSync();
            req((Boolean)field(a,"bundledModel"),"genuine bundled model expected");String[] before=ui();req("false".equals(before[3])&&before[0].isEmpty(),"clean idle editor");
            req(trace("entryCount").getInt(null)==0&&trace("nativeReturns").getInt(null)==0,"fresh observer counts");
            main(()->{EditText p=(EditText)field(a,"prompt");p.setText(SHORT);req(SHORT.equals(p.getText().toString()),"exact synthetic input");req(((Button)field(a,"send")).performClick(),"actual Send");});
            long start=SystemClock.elapsedRealtime(),maxRss=0,maxPss=0;boolean generating=false;String[] after;
            do{after=ui();maxRss=Math.max(maxRss,rss());maxPss=Math.max(maxPss,Debug.getPss());generating|=after[1].contains("Generando");if("false".equals(after[3]))break;if(SystemClock.elapsedRealtime()-start>=125000)throw new AssertionError("bounded turn timeout");Thread.sleep(500);}while(true);
            int entries=trace("entryCount").getInt(null),file=trace("fileCalls").getInt(null),asset=trace("assetCalls").getInt(null),returned=trace("nativeReturns").getInt(null);
            req(entries>=1&&entries<=2&&file+asset<=entries&&returned<=file+asset,"shared one-retry boundary");
            req(((String)trace("firstPrompt").get(null)).endsWith(SHORT)&&((String)trace("lastPrompt").get(null)).endsWith(SHORT),"exact current literal observed in each real route");
            req(((String)trace("lastPrompt").get(null)).contains("Respeta las condiciones literales")== (entries==2),"repair guide only on second real attempt");
            boolean saved=after[0].isEmpty(),retained=SHORT.equals(after[0]);req(saved||retained,"draft mutated");
            String result;
            if(saved){req(structural(after[2])&&returned>=1&&after[1].contains("Modelo en este móvil"),"saved real response must satisfy explicit shape");result=entries==1?"valid_first":"valid_retry";}
            else{req(Objects.equals(before[2],after[2]),"no partial output committed");result=after[1].contains("El modelo no completó el formato pedido")?"abstained_format":"abstained_engine_or_limit";if(result.equals("abstained_format"))req(entries==2,"format abstention after bounded retry");}
            JSONObject row=new JSONObject();row.put("prompt",SHORT);row.put("saved",saved);row.put("draft_retained",retained);row.put("reply",after[2]);row.put("status",after[1]);row.put("outcome",result);row.put("sampled_generating",generating);row.put("entries",entries);row.put("native_file_calls",file);row.put("native_asset_calls",asset);row.put("native_returns",returned);row.put("elapsed_ms",SystemClock.elapsedRealtime()-start);row.put("peak_rss_kib",maxRss);row.put("peak_pss_kib",maxPss);
            out.putString("real_short_result",row.toString());out.putString("marker","LUNA_REAL_SHORT_HEADLINE_QA_COMPLETE");main(a::finish);finish(Activity.RESULT_OK,out);
        }catch(Throwable e){out.putString("failure",android.util.Log.getStackTraceString(e));finish(Activity.RESULT_CANCELED,out);}
    }
}
