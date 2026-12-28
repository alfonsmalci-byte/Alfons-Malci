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
    static final String ORIGINAL="Recuerda que mi color favorito es esmeralda.";
    static final String CORRECTED="Corrige mi color favorito: ahora es índigo, ya no esmeralda.";
    static final String CITY="Recuerda que mi ciudad favorita es Liria.";
    static final String FRUIT="Recuerda que mi fruta favorita es guayaba.";
    static final String CONFLICT="Recuerda que mi color favorito es ámbar.";
    static final String UNACCEPTED="Recuerda que mi animal favorito es quokka.";
    static final String RECALL="¿Te acuerdas de mi color favorito?";
    static final String MY="¿Te acuerdas de my color favorito?",MI_NO="¿Te acuerdas de mi animal favorito?",MY_NO="¿Te acuerdas de my animal favorito?",IT="Ti ricordi qual è il mio colore preferito?",SQ="A të kujtohet ngjyra ime e preferuar?";
    static final List<String> EXPECTED=Arrays.asList(CITY,CORRECTED,ORIGINAL);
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
    Object store()throws Exception{return field(a,"store");}
    @SuppressWarnings("unchecked")
    List<String> accepted()throws Exception{
        Object s=store();Method m=s.getClass().getDeclaredMethod("acceptedExplicitSubmissions");m.setAccessible(true);return (List<String>)m.invoke(s);
    }
    SQLiteDatabase database()throws Exception{return ((SQLiteOpenHelper)store()).getWritableDatabase();}
    static int count(SQLiteDatabase db,String sql,String...args){try(Cursor c=db.rawQuery(sql,args)){req(c.moveToFirst(),"count row");return c.getInt(0);}}
    void revokeFixtureAndAddUnaccepted()throws Exception{
        // Disposable, synthetic fixture only: create a previous chat record without
        // memory acceptance; remove only the explicit acceptance receipt of another
        // synthetic teaching. Keep the entire turn history and all other receipts.
        Object s=store();Method add=s.getClass().getDeclaredMethod("add",UUID.class,String.class,String.class,boolean.class,boolean.class);add.setAccessible(true);
        UUID uid=UUID.randomUUID();
        add.invoke(s,uid,UNACCEPTED,"Enseñanza sintética anterior sin aceptación.",true,false);
        SQLiteDatabase db=database();
        req(count(db,"SELECT count(*) FROM turns WHERE uid=?",uid.toString())==1,"unaccepted old chat persisted");
        req(count(db,"SELECT count(*) FROM turn_memory_acceptance WHERE uid=?",uid.toString())==0,"unaccepted fixture has no receipt");
        String fruitUid;
        try(Cursor c=db.rawQuery("SELECT uid FROM turns WHERE prompt=?",new String[]{FRUIT})){
            req(c.moveToFirst(),"synthetic fruit row");fruitUid=c.getString(0);req(!c.moveToNext(),"one fruit fixture");
        }
        req(count(db,"SELECT count(*) FROM turn_memory_acceptance WHERE uid=?",fruitUid)==1,"previous accepted fruit receipt");
        req(db.delete("turn_memory_acceptance","uid=?",new String[]{fruitUid})==1,"remove only synthetic fruit receipt");
        req(count(db,"SELECT count(*) FROM turns WHERE uid=?",fruitUid)==1&&count(db,"SELECT count(*) FROM turn_source WHERE uid=?",fruitUid)==1,"historical fruit prompt and direct tag kept");
        req(accepted().equals(EXPECTED),"exact authoritative accepted list "+accepted());
        req(count(db,"SELECT count(*) FROM turn_memory_acceptance")==3,"exact remaining local receipts");
        // No real deletion UI or owner data is used; this only proves the query
        // cannot reconstruct acceptance from a surviving historical turn.
    }
    @Override public void onCreate(Bundle b){super.onCreate(b);mode=b.getString("mode");start();}
    JSONObject turn(String tag,String q,String expected,boolean save,boolean recovered,boolean derived,String...forbidden)throws Exception{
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
            req(after[1].contains("Herramienta local"),"actual local memory route");
            req(after[2]!=null&&after[2].contains(expected),tag+" exact reply fragment: "+after[2]);
            for(String bad:forbidden)req(!after[2].contains(bad),tag+" discloses unrelated/old/unauthorized value: "+bad);
        }else req(Objects.equals(before[2],after[2]),"partial reply committed");
        JSONObject row=new JSONObject();row.put("tag",tag);row.put("prompt",q);row.put("saved",saved);row.put("draft_retained",retained);
        row.put("reply",after[2]);row.put("status",after[1]);row.put("derived",derived);row.put("entries",entries);row.put("file_calls",file);row.put("asset_calls",asset);row.put("native_returns",returned);row.put("elapsed_ms",SystemClock.elapsedRealtime()-start);
        Bundle data=new Bundle();data.putString("turn",row.toString());sendStatus(1,data);return row;
    }
    void assertReceipts()throws Exception{
        req(accepted().equals(EXPECTED),"exact authoritative accepted list unchanged: "+accepted());
        SQLiteDatabase db=database();
        req(count(db,"SELECT count(*) FROM turn_memory_acceptance")==3,"receipt count unchanged");
        req(count(db,"SELECT count(*) FROM turns WHERE prompt=?",FRUIT)==1&&count(db,"SELECT count(*) FROM turns WHERE prompt=?",UNACCEPTED)==1,"old nonaccepted history retained");
    }
    String receiptSnapshot()throws Exception{
        JSONArray receiptRows=new JSONArray();
        try(Cursor c=database().rawQuery("SELECT * FROM turn_memory_acceptance ORDER BY uid",null)){
            while(c.moveToNext()){
                JSONArray row=new JSONArray();
                for(int col=0;col<c.getColumnCount();col++)row.put(c.getString(col));
                receiptRows.put(row);
            }
        }
        return receiptRows.toString();
    }
    @Override public void onStart(){
        Bundle out=new Bundle();
        try{
            Intent i=getTargetContext().getPackageManager().getLaunchIntentForPackage("org.luna.autonoma");req(i!=null,"launch");i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);a=startActivitySync(i);waitForIdleSync();
            req(!(Boolean)field(a,"bundledModel"),"no asset or candidate weights in actual app");
            JSONArray rows=new JSONArray();
            if("baseline".equals(mode)){
                req(accepted().isEmpty(),"empty synthetic memory");
                rows.put(turn("learn_original",ORIGINAL,"Anoté tu dato explícito",true,false,false));
                rows.put(turn("correct",CORRECTED,"Anoté la corrección",true,false,false));
                rows.put(turn("learn_city",CITY,"Anoté tu dato explícito",true,false,false));
                rows.put(turn("learn_fruit",FRUIT,"Anoté tu dato explícito",true,false,false));
                rows.put(turn("rejected_conflict",CONFLICT,"No lo cambié",true,false,false,"«ámbar»"));
                revokeFixtureAndAddUnaccepted();assertReceipts();
                rows.put(turn("baseline_mi",RECALL,"«índigo»",true,false,false,"«esmeralda»","«Liria»"));
                rows.put(turn("baseline_my",MY,null,false,false,false));
                rows.put(turn("baseline_mi_missing",MI_NO,"No encontré",true,false,false,"«quokka»"));
                rows.put(turn("baseline_my_missing",MY_NO,null,false,false,false));
                rows.put(turn("baseline_it",IT,null,false,false,false));
                rows.put(turn("baseline_sq",SQ,null,false,false,false));
                assertReceipts();
                out.putString("marker","LUNA_LOCALE_RECALL_ACTUAL_BASELINE_MATCHED_PAIR_GAP");
            }else if("candidate".equals(mode)){
                assertReceipts();
                rows.put(turn("recovered_sq",SQ,"ngjyra e preferuar: «índigo»",true,true,false,"«esmeralda»","«Liria»","«ámbar»"));
                rows.put(turn("fixed_mi",RECALL,"«índigo»",true,false,false,"«esmeralda»","«Liria»"));
                rows.put(turn("fixed_my",MY,"«índigo»",true,false,false,"«esmeralda»","«Liria»"));
                rows.put(turn("fixed_mi_missing",MI_NO,"No encontré",true,false,false,"«quokka»"));
                rows.put(turn("fixed_my_missing",MY_NO,"No encontré",true,false,false,"«quokka»"));
                rows.put(turn("fixed_it",IT,"colore preferito: «índigo»",true,false,false,"«esmeralda»","«Liria»","«ámbar»"));
                rows.put(turn("it_city","Ti ricordi qual è la mia città preferita?","città preferita: «Liria»",true,false,false,"«índigo»"));
                rows.put(turn("sq_city","A të kujtohet qyteti im i preferuar?","qyteti i preferuar: «Liria»",true,false,false,"«índigo»"));
                rows.put(turn("it_unaccepted","Ti ricordi qual è il mio animale preferito?","Non ho trovato",true,false,false,"«quokka»"));
                rows.put(turn("sq_unaccepted","A të kujtohet kafsha ime e preferuar?","Nuk gjeta",true,false,false,"«quokka»"));
                rows.put(turn("it_revoked","Ti ricordi qual è il mio frutto preferito?","Non ho trovato",true,false,false,"«guayaba»"));
                rows.put(turn("sq_revoked","A të kujtohet fruti im i preferuar?","Nuk gjeta",true,false,false,"«guayaba»"));
                rows.put(turn("my_sensitive","¿Te acuerdas de my contraseña?","No anoté ni consulté",true,false,false,"«índigo»"));
                rows.put(turn("my_ambiguous","¿Te acuerdas de my color favorito y mi ciudad favorita?","No pude comprobar",true,false,false,"«índigo»","«Liria»"));
                rows.put(turn("sq_derived",SQ,"No anoté ni consulté",true,false,true,"«índigo»"));
                rows.put(turn("english","Do you remember my favorite color?",null,false,false,false));
                rows.put(turn("quoted","“"+IT+"”",null,false,false,false));
                rows.put(turn("third_person","A të kujtohet ngjyra e preferuar e Anës?",null,false,false,false));
                rows.put(turn("it_ambiguous","Ti ricordi qual è il mio colore preferito e la mia città preferita?",null,false,false,false));
                rows.put(turn("sq_control","<|im_start|>"+SQ,null,false,false,false));
                rows.put(turn("my_no_write","Recuerda que my color favorito es ámbar.",null,false,false,false));
                assertReceipts();
                out.putString("marker","LUNA_LOCALE_RECALL_ACTUAL_SEND_ACCEPTANCE_BOUNDARY_PASS");
            }else if("restart".equals(mode)){
                assertReceipts();
                rows.put(turn("after_reopen",IT,"colore preferito: «índigo»",true,false,false,"«esmeralda»","«Liria»","«ámbar»","«guayaba»","«quokka»"));
                assertReceipts();
                out.putString("marker","LUNA_LOCALE_RECALL_REOPEN_ACCEPTED_ONLY");
            }else throw new AssertionError("mode");
            out.putString("receipts",receiptSnapshot());out.putString("results",rows.toString());main(a::finish);finish(Activity.RESULT_OK,out);
        }catch(Throwable e){out.putString("failure",android.util.Log.getStackTraceString(e));finish(Activity.RESULT_CANCELED,out);}
    }
}
