package org.luna.qa.device;
import android.app.*;
import android.content.*;
import android.os.*;
import android.widget.*;
import java.io.*;
import java.nio.file.*;
import java.util.Arrays;
import java.lang.reflect.*;
import java.util.concurrent.atomic.AtomicInteger;
import org.json.*;

public final class GgufProductDeviceTest extends Instrumentation {
    private static final int SIZE=131072;
    private static final String FILE="qwen2.5-q4_k_m-74a4da8c.gguf";
    private static final String FAIL="Escribe una descripción de una aurora sobre el mar.";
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

    File modelRoot() {return new File(a.getFilesDir(),"luna-gguf");}
    byte[] corrupt(){byte[] b=new byte[SIZE];Arrays.fill(b,(byte)2);return b;}
    File model(){return new File(modelRoot(),FILE);}
    File canary(){return new File(a.getFilesDir(),"gguf-private-canary");}
    void verifyProtected()throws Exception{
        req(Arrays.equals(Files.readAllBytes(model().toPath()),corrupt()),"private corrupt candidate preserved");
        req(Arrays.equals(Files.readAllBytes(canary().toPath()),new byte[]{7,4,9}),"private canary preserved");
        req(Arrays.equals(modelRoot().list(),new String[]{FILE}),"no staging residue");
    }
    void fixtureGuard()throws Exception{
        Class<?> config=Class.forName("org.luna.autonoma.BuildConfig",true,a.getClassLoader());
        for(String name:new String[]{"LUNA_DIRECT_ASSET_QA","LUNA_DIRECT_ASSET_RELEASE_CANDIDATE"})
            req(!config.getDeclaredField(name).getBoolean(null),"direct asset path must be disabled");
        File nativeLib=new File(a.getApplicationInfo().nativeLibraryDir,"libluna_gguf_jni.so");
        req(!nativeLib.exists(),"fixture must not contain JNI");
        try(android.content.res.AssetFileDescriptor asset=a.getAssets().openFd("luna-cognitive/qwen2.5-0.5b-instruct-q4_k_m.gguf")){
            req(asset.getLength()==SIZE,"fixture asset length");
            try(InputStream input=asset.createInputStream()){java.security.MessageDigest d=java.security.MessageDigest.getInstance("SHA-256");byte[] b=new byte[8192];int n;while((n=input.read(b))!=-1)d.update(b,0,n);byte[] wrong=new byte[SIZE];Arrays.fill(wrong,(byte)1);req(Arrays.equals(d.digest(),java.security.MessageDigest.getInstance("SHA-256").digest(wrong)),"fixture asset invalid by design");}
        }
    }
    @Override public void onStart(){
        Bundle out=new Bundle();
        try{
            Intent i=getTargetContext().getPackageManager().getLaunchIntentForPackage("org.luna.autonoma");req(i!=null,"launch");i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);a=startActivitySync(i);waitForIdleSync();
            if("exact".equals(mode)){
                req(!(Boolean)field(a,"bundledModel"),"no weights exact APK");
                req(modelRoot().mkdir(),"create synthetic private root");
                Files.write(model().toPath(),corrupt());Files.write(canary().toPath(),new byte[]{7,4,9});
                verifyProtected();calc("13+7×3","= 34");
                out.putString("marker","EXACT_GGUF_PRODUCT_APK_COMPILED_AND_SEND_PASS");
            }else if("fixture".equals(mode)){
                req((Boolean)field(a,"bundledModel"),"fixture route present");
                fixtureGuard();verifyProtected();
                String[] after=submit(FAIL);
                req(after[1].equals("La copia no coincide con el GGUF incluido."),"actual hash failure message: "+after[1]);
                req(FAIL.equals(after[0]),"actual Send did not retain the exact draft");
                req("= 34".equals(after[2]),"prior receipt unchanged");
                verifyProtected();out.putString("marker","PRODUCT_SEND_BAD_ASSET_AND_COPY_REJECTED_BEFORE_NATIVE_PASS");
            }else if("resume".equals(mode)){
                fixtureGuard();verifyProtected();
                String[] before=ui();req(FAIL.equals(before[0])&&"= 34".equals(before[2]),"draft/history reopen");
                calc("12×3÷2","= 18");verifyProtected();
                out.putString("marker","PRODUCT_GGUF_ERROR_REOPEN_AND_CALC_PASS");
            }else throw new AssertionError("mode");
            main(a::finish);finish(Activity.RESULT_OK,out);
        }catch(Throwable e){out.putString("failure",android.util.Log.getStackTraceString(e));finish(Activity.RESULT_CANCELED,out);}
    }
}
