package org.luna.autonoma;

import android.app.Activity;
import android.app.Instrumentation;
import android.content.Context;
import android.os.Bundle;
import android.os.Process;
import java.io.IOException;
import java.util.List;
import java.util.UUID;

/** Actual LocalStore SQLite and LunaBrain entry under a separate disposable package.
 * Stored conversations are synthetic fixtures, not generated responses. */
public final class LanguageStoreQa extends Instrumentation {
    private static final String DB="qa-language-restart";
    private static final String F="La tarjeta del juego está en la caja verde.";
    private static final String FA="Entendido.";
    private static final String A="Un cartel dice «Kutia e gjelbër». ¿Dónde está la tarjeta? Responde en español.";
    private static final String AA="No puedo determinarlo.";
    private static final String B="Ku është karta? Përgjigju vetëm në shqip.";
    private static final UUID FIRST=UUID.fromString("12345678-0000-4000-8000-000000000101");
    private static final UUID SECOND=UUID.fromString("12345678-0000-4000-8000-000000000102");
    private String mode;
    @Override public void onCreate(Bundle args){super.onCreate(args);mode=args.getString("mode");start();}
    private static final class Captured extends Exception {}
    static void req(boolean value,String label){if(!value)throw new AssertionError(label);}
    static void rows(LocalStore store,int count) {
        List<LocalStore.Turn> rows=store.recent(40);req(rows.size()==count,"row count");
        req(rows.get(0).uid.equals(FIRST.toString())&&rows.get(0).prompt.equals(F)&&rows.get(0).reply.equals(FA),"first exact row");
        if(count==2)req(rows.get(1).uid.equals(SECOND.toString())&&rows.get(1).prompt.equals(A)&&rows.get(1).reply.equals(AA),"second exact row");
    }
    static void capture(LocalStore store,String user,boolean spanish)throws Exception {
        List<String[]> recent=store.recentContext();
        int n=store.recent(40).size();
        int[] calls={0};
        String[] captured={null,null};
        try {
            LunaBrain.answer(user,recent,prompt->{
                int k=calls[0]++;
                req(k<2,"extra generation attempt");captured[k]=prompt;
                if(k==0)throw new LunaBrain.EmptyAnswer();
                throw new Captured();
            },prompt->{throw new AssertionError("external invoked");});
            throw new AssertionError("no local generation boundary");
        }catch(Captured done){}
        req(calls[0]==2,"first and retry capture");
        for(String p:captured){
            req(p!=null&&p.contains(F),"original prior fact omitted");
            req(spanish?p.contains("Kutia e gjelbër")&&p.contains("Responde en español."):
                    p.contains("Ku është karta?")&&p.contains("Përgjigju vetëm në shqip."),"explicit request lost");
        }
        rows(store,n); // no reply generated or inserted
    }
    @Override public void onStart(){
        Bundle out=new Bundle();int rc=Activity.RESULT_CANCELED;
        Context c=getTargetContext().getApplicationContext();
        try{
            req(c.getPackageName().equals("org.luna.qa.language"),"disposable package");
            req(android.os.Build.VERSION.SDK_INT==35,"Android version");
            req(Process.myUid()>=10000,"actual app UID");
            if("seed".equals(mode)){
                try(LocalStore s=new LocalStore(c,DB)){
                    req(s.recent(40).isEmpty(),"not a fresh fixture database");
                    s.add(FIRST,F,FA,LiteralEvidence.eligible(F));rows(s,1);
                    capture(s,A,true);rows(s,1);
                    // Deliberately seed a known prior synthetic acknowledgment.
                    // It is not output from the interrupted capture.
                    s.add(SECOND,A,AA,LiteralEvidence.eligible(A));rows(s,2);
                }
                out.putString("LUNA_LANGUAGE_SQLITE_SEED","PASS");
            }else if("resume".equals(mode)){
                try(LocalStore s=new LocalStore(c,DB)){
                    rows(s,2);capture(s,B,false);rows(s,2);
                    // No network access or generated output; both real rows intact.
                    try(android.database.Cursor row=s.getReadableDatabase().rawQuery("PRAGMA integrity_check",null)){
                        req(row.moveToFirst()&&row.getString(0).equals("ok"),"SQLite integrity");
                    }
                }
                out.putString("LUNA_LANGUAGE_SQLITE_REOPEN","PASS");
            }else throw new IllegalArgumentException("fixture mode");
            out.putString("pid",Integer.toString(Process.myPid()));
            out.putString("uid",Integer.toString(Process.myUid()));
            rc=Activity.RESULT_OK;
        }catch(Exception|AssertionError e){out.putString("error",e.getClass().getName()+": "+e.getMessage());}
        finish(rc,out);
    }
}
