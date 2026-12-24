package org.luna.autonoma;
import android.app.Activity;
import android.app.Instrumentation;
import android.content.Context;
import android.os.Bundle;
import android.database.Cursor;
final public class ProvenanceLegacyQa extends Instrumentation {
    String mode;
    @Override public void onCreate(Bundle args){super.onCreate(args);mode=args.getString("mode");start();}
    @Override public void onStart(){
        Bundle out=new Bundle();int rc=Activity.RESULT_CANCELED;
        Context c=getTargetContext().getApplicationContext();
        try(LocalStore s=new LocalStore(c,"qa-provenance-history")){
            if("seed".equals(mode)){
                if(!s.recent(40).isEmpty())throw new AssertionError("fixture not empty");
                s.add("nota antigua sobre planta","respuesta antigua");
                out.putString("LUNA_PROVENANCE_LEGACY_SEED","PASS");
            }else if("append".equals(mode)){
                if(s.recent(40).size()!=6)throw new AssertionError("candidate history changed");
                try(Cursor cur=s.getReadableDatabase().rawQuery("PRAGMA user_version",null)){
                    if(!cur.moveToFirst()||cur.getInt(0)!=1)throw new AssertionError("version changed");
                }
                s.add("nota del escritor anterior","respuesta antigua");
                out.putString("LUNA_PROVENANCE_LEGACY_APPEND","PASS");
            }else throw new IllegalArgumentException("fixture mode");
            rc=Activity.RESULT_OK;
        }catch(Exception|AssertionError e){out.putString("error",e.toString());}
        finish(rc,out);
    }
}
