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
    Activity a;String mode;
    static final String HEADLINE="La orquesta municipal toca en Tirana el sábado. Redacta un titular de hasta seis palabras sobre el concierto. Incluye Tirana y termina exactamente con FINAL.";
    static final String ALBANIAN="Përgjigju vetëm me emrin e qytetit: Cili është kryeqyteti i Shqipërisë?";
    static final long MODEL_BYTES=563036064L;
    static final String NAME="qwen35-q4_0-57d19977.gguf";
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
    static boolean albanian(String answer){
        if(answer==null)return false;
        return answer.trim().toLowerCase(Locale.ROOT).replaceFirst("[.!]$","").matches("tiran[aeë]");
    }
    @Override public void onCreate(Bundle b){super.onCreate(b);mode=b.getString("mode");start();}
    File createWrongFile()throws Exception{
        File root=new File(getTargetContext().getFilesDir(),"luna-gguf");
        req(!root.exists()||root.isDirectory(),"private fixture root");
        if(!root.isDirectory())req(root.mkdirs(),"create private fixture root");
        android.system.Os.chmod(root.getAbsolutePath(),0700);
        File f=new File(root,NAME);
        req(!f.exists(),"fresh private fixture file only");
        try(RandomAccessFile r=new RandomAccessFile(f,"rw")){r.setLength(MODEL_BYTES);r.getFD().sync();}
        android.system.Os.chmod(f.getAbsolutePath(),0400);
        req(f.length()==MODEL_BYTES,"same-sized zero sparse fixture");
        return f;
    }
    void resetObserver()throws Exception{
        for(String n:new String[]{"entryCount","fileCalls","assetCalls","nativeReturns"})trace(n).setInt(null,0);
        trace("firstPrompt").set(null,null);trace("lastPrompt").set(null,null);
    }
    JSONObject turn(String tag,String q,String previousDraft,boolean recovered)throws Exception{
        String[] before=ui();req("false".equals(before[3]),"idle before actual Send");
        req(before[0].equals(previousDraft),"exact expected draft");
        resetObserver();
        main(()->{
            EditText p=(EditText)field(a,"prompt");
            if(recovered)req(q.equals(p.getText().toString()),"exact durable recovered draft");
            else p.setText(q);
            req(q.equals(p.getText().toString()),"exact synthetic input");
            req(((Button)field(a,"send")).performClick(),"actual Send");
        });
        long start=SystemClock.elapsedRealtime(),maxRss=0,maxPss=0;boolean generating=false;String[] after;
        do{after=ui();maxRss=Math.max(maxRss,rss());maxPss=Math.max(maxPss,Debug.getPss());generating|=after[1].contains("Generando");
            if("false".equals(after[3]))break;if(SystemClock.elapsedRealtime()-start>=125000)throw new AssertionError("bounded turn timeout "+tag);Thread.sleep(500);}while(true);
        int entries=trace("entryCount").getInt(null),file=trace("fileCalls").getInt(null),asset=trace("assetCalls").getInt(null),returned=trace("nativeReturns").getInt(null);
        req(entries>=1&&entries<=2&&asset==0&&file<=entries&&returned<=file,"bounded file-only route");
        req(((String)trace("firstPrompt").get(null)).endsWith(q)&&((String)trace("lastPrompt").get(null)).endsWith(q),"exact current literal observed");
        boolean saved=after[0].isEmpty(),retained=q.equals(after[0]);req(saved||retained,"draft mutated");if(retained)req(Objects.equals(before[2],after[2]),"partial reply committed");
        boolean quality=false;
        String outcome;
        if(tag.equals("wrong_hash")){
            req(!saved&&retained&&entries==1&&file==0&&returned==0&&!generating&&after[1].contains("QA candidate SHA-256 mismatch"),"same-size wrong SHA must fail before native dispatch: "+Arrays.toString(after));
            outcome="wrong_sha_blocked";
        }else if(saved){
            req(returned>=1&&after[1].contains("Modelo en este móvil"),"actual native response");
            quality=tag.equals("headline")?structural(after[2]):albanian(after[2]);
            if(tag.equals("headline"))req(quality,"explicit format guard must refuse invalid result");
            outcome=quality?(entries==1?"valid_first":"valid_retry"):"wrong_saved_answer";
        }else{
            outcome=after[1].contains("El modelo no completó el formato pedido")?"abstained_format":"abstained_engine_or_limit";
            if(outcome.equals("abstained_format"))req(entries==2,"format retry bound");
        }
        JSONObject row=new JSONObject();row.put("tag",tag);row.put("prompt",q);row.put("saved",saved);row.put("draft_retained",retained);
        row.put("reply",after[2]);row.put("status",after[1]);row.put("outcome",outcome);row.put("quality_pass",quality);
        row.put("sampled_generating",generating);row.put("entries",entries);row.put("file_calls",file);row.put("asset_calls",asset);row.put("native_returns",returned);
        row.put("elapsed_ms",SystemClock.elapsedRealtime()-start);row.put("peak_rss_kib",maxRss);row.put("peak_pss_kib",maxPss);
        Bundle data=new Bundle();data.putString("turn",row.toString());sendStatus(1,data);return row;
    }
    @Override public void onStart(){
        Bundle out=new Bundle();File wrong=null;
        try{
            if("negative".equals(mode))wrong=createWrongFile();
            Intent i=getTargetContext().getPackageManager().getLaunchIntentForPackage("org.luna.autonoma");req(i!=null,"launch");i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);a=startActivitySync(i);waitForIdleSync();
            req((Boolean)field(a,"bundledModel"),"fixed private file cheap gate");
            JSONArray rows=new JSONArray();
            if("negative".equals(mode)){
                rows.put(turn("wrong_hash",HEADLINE,"",false));
                req(wrong.delete(),"remove only our synthetic wrong hash fixture");wrong=null;
                out.putString("marker","LUNA_QWEN35_WRONG_SHA_NO_NATIVE_DRAFT_RETAINED");
            }else{
                JSONObject first=turn("headline",HEADLINE,HEADLINE,true);rows.put(first);
                // Do not keep stressing the emulator after a load/resource/control failure.
                if(first.getInt("native_returns")>0&&!first.getString("outcome").equals("abstained_engine_or_limit")){
                    rows.put(turn("albanian",ALBANIAN,first.getBoolean("draft_retained")?HEADLINE:"",false));
                }
                out.putString("marker","LUNA_QWEN35_PRIVATE_REAL_EVALUATION_COMPLETE");
            }
            out.putString("results",rows.toString());main(a::finish);finish(Activity.RESULT_OK,out);
        }catch(Throwable e){out.putString("failure",android.util.Log.getStackTraceString(e));finish(Activity.RESULT_CANCELED,out);}
        finally{if(wrong!=null)wrong.delete();} // only the file created by this disposable negative fixture
    }
}
