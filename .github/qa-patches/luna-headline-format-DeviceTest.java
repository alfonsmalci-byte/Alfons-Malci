package org.luna.qa.device;
import android.app.*;
import android.content.*;
import android.os.*;
import android.widget.*;
import java.lang.reflect.*;
import java.util.*;
public final class DeviceTest extends Instrumentation {
    Activity a;String mode;
    static final String LONG=longRequest(), SHORT="Redacta un titular de hasta 5 palabras sobre un lago. Incluye Lago y termina exactamente con LISTO.", ORDINARY="¿Cuál es la capital italiana?";
    static final String OK="El tren llega a Roma FIN", SHORT_OK="Lago sereno al amanecer LISTO";
    static String longRequest(){
        String base="Un tren parte de Florencia. Durante el viaje pasan campos, puentes y pueblos. El destino final del tren es Roma. ";
        String context=base+"En el cuaderno se registran observaciones del paisaje. Se dejan notas breves para el visitante. ";
        String tail=" Escribe un titular de hasta ocho palabras sobre el destino final. Incluye Roma y termina exactamente con FIN.";
        StringBuilder b=new StringBuilder("Lee la nota y sigue la ultima instruccion. ");
        while(b.length()+context.length()+tail.length()<=1600)b.append(context);
        while(b.length()+base.length()+tail.length()<=1600)b.append(base);
        return b.append(tail).toString();
    }
    static void req(boolean value,String what){if(!value)throw new AssertionError(what);}
    static Object field(Object o,String n)throws Exception{
        Field f=o.getClass().getDeclaredField(n);f.setAccessible(true);return f.get(o);
    }
    Field probe(String n)throws Exception{
        Class<?> c=Class.forName("org.luna.autonoma.ContextRouteFixture",true,a.getClassLoader());
        Field f=c.getDeclaredField(n);f.setAccessible(true);return f;
    }
    interface Task{void run()throws Exception;}
    void main(Task task)throws Exception{
        Throwable[] errors={null};runOnMainSync(()->{try{task.run();}catch(Throwable e){errors[0]=e;}});
        if(errors[0]!=null)throw new AssertionError(errors[0]);
    }
    String[] ui()throws Exception{
        String[] result={null,null,null,null};
        main(()->{
            result[0]=((EditText)field(a,"prompt")).getText().toString();
            result[1]=((TextView)field(a,"status")).getText().toString();
            result[2]=(String)field(a,"lastAnswer");
            result[3]=String.valueOf(field(a,"busy"));
        });return result;
    }
    String[] ready()throws Exception{
        for(int i=0;i<200;i++){String[] s=ui();if("false".equals(s[3]))return s;Thread.sleep(100);}
        throw new AssertionError("busy timeout");
    }
    String[] click(String q,boolean recovered)throws Exception{
        main(()->{
            EditText p=(EditText)field(a,"prompt");
            req(!((Boolean)field(a,"busy")),"not busy before click");
            req(Boolean.FALSE.equals(field(a,"draftHasAttachment")),"direct draft flag");
            if(recovered)req(q.equals(p.getText().toString()),"exact durable recovered draft");
            else {req(p.getText().toString().isEmpty(),"empty editor before click");p.setText(q);}
            req(q.equals(p.getText().toString()),"exact draft");
            req(((Button)field(a,"send")).performClick(),"actual Send");
        });return ready();
    }
    void fixture(String one,String two)throws Exception{
        req("false".equals(ready()[3]),"idle before fixture configuration");
        probe("calls").setInt(null,0);probe("firstPrompt").set(null,null);probe("lastPrompt").set(null,null);
        probe("firstResponse").set(null,one);probe("secondResponse").set(null,two);
    }
    void verifyCalls(String q,int count,boolean repaired)throws Exception{
        req(probe("calls").getInt(null)==count,"exact callback count");
        req(((String)probe("firstPrompt").get(null)).endsWith(q),"first exact user literal");
        String last=(String)probe("lastPrompt").get(null);
        req(last.endsWith(q),"retry exact user literal");
        req(last.contains("Respeta las condiciones literales")==repaired,"repair guidance bound to retry only");
    }
    void history(int count)throws Exception{
        String[] qs={LONG,LONG,SHORT,ORDINARY},as={"Roma",OK,SHORT_OK,"Roma"};
        for(int retry=0;retry<100;retry++){
            boolean[] loaded={false};
            main(()->{
                LinearLayout c=(LinearLayout)field(a,"conversation");
                if(c.getChildCount()!=count*2)return;
                for(int i=0;i<count;i++){
                    req(qs[i].contentEquals(((TextView)c.getChildAt(i*2)).getText()),"exact prompt "+i);
                    req(as[i].contentEquals(((TextView)c.getChildAt(i*2+1)).getText()),"exact response "+i);
                }
                req(as[count-1].equals(field(a,"lastAnswer")),"restored last answer");loaded[0]=true;
            });
            if(loaded[0])return;Thread.sleep(100);
        }
        throw new AssertionError("history not restored");
    }
    @Override public void onCreate(Bundle b){super.onCreate(b);mode=b.getString("mode");start();}
    @Override public void onStart(){
        Bundle out=new Bundle();
        try{
            req(LONG.length()==1520,"exact previous synthetic length");
            Intent i=getTargetContext().getPackageManager().getLaunchIntentForPackage("org.luna.autonoma");
            req(i!=null,"launch");i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);a=startActivitySync(i);waitForIdleSync();ready();
            req(Boolean.TRUE.equals(field(a,"bundledModel")),"fixture bundled probe route, NO weights");
            if("baseline".equals(mode)){
                fixture("Roma","unexpected");String[] s=click(LONG,false);
                req(s[0].isEmpty()&&"Roma".equals(s[2]),"known wrong format persisted on baseline");verifyCalls(LONG,1,false);history(1);
                out.putString("result","LUNA_HEADLINE_NATIVE_BASELINE_1520_BAD_FORMAT_SAVED");
            }else if("candidate".equals(mode)){
                history(1);fixture("Roma","Roma");String[] s=click(LONG,false);
                req(LONG.equals(s[0])&&"Roma".equals(s[2])&&s[1].contains("El modelo no completó el formato pedido. Conservé tu borrador."),"failed format retained draft and old answer: "+Arrays.toString(s));
                verifyCalls(LONG,2,true);history(1);
                out.putString("result","LUNA_HEADLINE_NATIVE_BAD_FORMAT_REJECTED_2_CALLS_DRAFT_RETAINED");
            }else if("recover".equals(mode)){
                history(1);fixture("Roma",OK);String[] s=click(LONG,true);
                req(s[0].isEmpty()&&OK.equals(s[2]),"exact valid second output saved, no suffix fabricated");verifyCalls(LONG,2,true);history(2);
                fixture(SHORT_OK,"unexpected");s=click(SHORT,false);
                req(s[0].isEmpty()&&SHORT_OK.equals(s[2]),"first valid alternate shape no retry");verifyCalls(SHORT,1,false);history(3);
                fixture("Roma","unexpected");s=click(ORDINARY,false);
                req(s[0].isEmpty()&&"Roma".equals(s[2]),"ordinary answer unchanged");verifyCalls(ORDINARY,1,false);history(4);
                out.putString("result","LUNA_HEADLINE_NATIVE_RECOVERED_EXACT_DRAFT_VALID_RETRY_FIRST_VALID_ORDINARY");
            }else{
                history(4);req(ready()[0].isEmpty(),"no duplicated draft");
                out.putString("result","LUNA_HEADLINE_NATIVE_REOPEN_8_EXACT_BUBBLES");
            }
            main(a::finish);finish(Activity.RESULT_OK,out);
        }catch(Throwable e){out.putString("failure",android.util.Log.getStackTraceString(e));finish(Activity.RESULT_CANCELED,out);}
    }
}
