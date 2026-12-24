package org.luna.qa.guard;
import android.app.Activity;
import android.os.Bundle;
import android.system.Os;
import android.util.Log;
import android.widget.TextView;
import java.io.*;
import java.util.concurrent.TimeUnit;
public final class GuardActivity extends Activity {
    private static final String TAG="LunaGuardQA";
    public void onCreate(Bundle b) {
        super.onCreate(b);
        TextView t=new TextView(this);
        t.setText("Disposable guard QA only");
        setContentView(t);
        new Thread(()->{
            try{ runTest(); Log.i(TAG,"APP_UID_QA_PASS"); }
            catch(Exception e){Log.e(TAG,"APP_UID_QA_FAIL "+e.getClass().getSimpleName());}
        },"guard-qa").start();
    }
    private Process start(File cwd,File home,File prefix,String...argv)throws IOException {
        ProcessBuilder p=new ProcessBuilder(argv);
        p.directory(cwd);p.redirectErrorStream(true);
        p.environment().clear();p.environment().put("HOME",home.getPath());
        p.environment().put("PREFIX",prefix.getPath());p.environment().put("PATH","/system/bin");
        return p.start();
    }
    private int observe(Process p)throws Exception {
        if(!p.waitFor(15,TimeUnit.SECONDS)){p.destroyForcibly();throw new IOException("fixture timeout");}
        try(BufferedReader r=new BufferedReader(new InputStreamReader(p.getInputStream()))){
            String ln;int count=0;while((ln=r.readLine())!=null&&count++<30)Log.i(TAG,ln);
        }
        return p.exitValue();
    }
    private void runTest()throws Exception {
        File root=new File(getFilesDir(),"fixture").getCanonicalFile();
        if(!root.mkdir())throw new IOException("fresh fixture expected");
        File home=new File(root,"home"),prefix=new File(root,"prefix"),cwd=new File(root,"service"),stage=new File(root,"stage");
        if(!home.mkdir()||!prefix.mkdir()||!cwd.mkdir()||!stage.mkdir())throw new IOException("fixture directories");
        File exe=new File(root,"guard").getCanonicalFile();
        try(InputStream in=getAssets().open("guard");OutputStream out=new FileOutputStream(exe)){
            byte[] buf=new byte[8192];int n;while((n=in.read(buf))>0)out.write(buf,0,n);
        }
        Os.chmod(exe.getPath(),0700);
        if(observe(start(cwd,home,prefix,exe.getPath(),"--guard",stage.getPath()))!=0)
            throw new IOException("app UID native primitives");
        Log.i(TAG,"APP_UID_PRIMITIVES_PASS");
        Process sup=start(cwd,home,prefix,exe.getPath(),"--supervise");
        try(BufferedReader r=new BufferedReader(new InputStreamReader(sup.getInputStream()))){
            String pid=r.readLine();
            if(pid==null||!pid.matches("[0-9]{1,10}"))throw new IOException("supervisor fixture");
            if(observe(start(cwd,home,prefix,exe.getPath(),"--probe",pid,cwd.getPath(),exe.getPath(),home.getPath(),prefix.getPath()))!=0)
                throw new IOException("same UID probe blocked");
        }finally{sup.destroyForcibly();sup.waitFor(5,TimeUnit.SECONDS);}
    }
}
