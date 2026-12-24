package org.luna.autonoma;
import android.app.Activity;
import android.app.Instrumentation;
import android.content.Context;
import android.content.ContentValues;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import android.os.Bundle;
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.util.Arrays;
import java.util.List;
import java.util.UUID;

/** Exact source on disposable Android SQLite. Never on a user handset. */
public final class ProvenanceStoreQa extends Instrumentation {
    static final UUID ID=UUID.fromString("12345678-0000-4000-8000-000000000001");
    static final UUID ATTACH=UUID.fromString("12345678-0000-4000-8000-000000000002");
    static final String DB="qa-provenance-history";
    String mode;
    @Override public void onCreate(Bundle args){super.onCreate(args);mode=args.getString("mode");start();}
    static void req(boolean x,String t){if(!x)throw new AssertionError(t);}
    static int count(SQLiteDatabase db,String sql){try(Cursor c=db.rawQuery(sql,null)){req(c.moveToFirst(),"count result");return c.getInt(0);}}
    @Override public void onStart(){
        Bundle out=new Bundle();int rc=Activity.RESULT_CANCELED;
        Context c=getTargetContext().getApplicationContext();
        char[] password="SYNTHETIC-only-2026-password".toCharArray();
        try{
            if("candidate".equals(mode)){
                byte[] backup;
                try(LocalStore s=new LocalStore(c,DB)){
                    req(s.recent(40).size()==1,"legacy row before upgrade");
                    req(s.recentDirectSubmissions().isEmpty(),"legacy unknown");
                    s.add(ID,"La planta de prueba es verde.","respuesta sintética",true);
                    s.add(ATTACH,"La planta adjunta es roja.","respuesta sintética",false);
                    s.add(UUID.randomUUID(),"Lu\u200bna: planta violeta","respuesta sintética",true);
                    s.add(UUID.randomUUID(),"mi to\u200bken: prueba123","respuesta sintética",true);
                    s.add(UUID.randomUUID(),"¿Qué te dije sobre planta?","sin etiqueta de consulta",true);
                    req(s.recent(40).size()==6,"all primary rows kept");
                    req(s.recentDirectSubmissions().equals(List.of("La planta de prueba es verde.")),"only eligible direct");
                    req(count(s.getReadableDatabase(),"PRAGMA user_version")==1,"DB version");
                    req(count(s.getReadableDatabase(),"SELECT count(*) FROM turn_source")==1,"tag count");
                    req(count(s.getReadableDatabase(),"SELECT count(*) FROM pragma_table_info('turn_source')")==3,"metadata only");
                    try{s.add(ID,"conflicto","respuesta",true);throw new AssertionError("duplicate accepted");}
                    catch(IllegalStateException|android.database.sqlite.SQLiteException expected){}
                    req(s.recent(40).size()==6,"duplicate atomic");
                    ByteArrayOutputStream bytes=new ByteArrayOutputStream();s.exportEncrypted(bytes,password);backup=bytes.toByteArray();
                }
                try(LocalStore s=new LocalStore(c,DB)){
                    req(s.recentDirectSubmissions().equals(List.of("La planta de prueba es verde.")),"after reopen");
                    String a=LiteralEvidence.reply("planta",s.recentDirectSubmissions());
                    req(a.contains("verde")&&!a.contains("roja")&&!a.contains("violeta")&&a.contains("no verificación"),"literal only");
                    req(LiteralEvidence.topic("¿Qué te dije sobre planta?").equals("planta"),"topic");
                    req(LiteralEvidence.reply("montaña",s.recentDirectSubmissions()).contains("otros mensajes"),"subset caveat");
                    req(!LiteralEvidence.eligible("texto\u202eoculto")&&LiteralEvidence.eligible("سلام دنیا")&&LiteralEvidence.eligible("👩\u200d💻"),"present controls");
                    s.restoreEncrypted(new ByteArrayInputStream(backup),password);
                    req(s.recentDirectSubmissions().size()==1&&s.recent(40).size()==6,"import existing retains tag");
                }
                String imported="qa-import-"+UUID.randomUUID();
                try(LocalStore s=new LocalStore(c,imported)){
                    s.restoreEncrypted(new ByteArrayInputStream(backup),password);
                    req(s.recent(40).size()==6&&s.recentDirectSubmissions().isEmpty(),"v1 backup unknown not elevated");
                    req(count(s.getReadableDatabase(),"PRAGMA user_version")==1,"import version");
                } finally{c.deleteDatabase(imported);}
                String invalid="qa-invalid-"+UUID.randomUUID();
                try(LocalStore s=new LocalStore(c,invalid)){
                    s.add("original","respuesta");
                    s.getWritableDatabase().execSQL("CREATE TABLE turn_source(unrelated TEXT)");
                    try{s.add(ID,"nuevo","respuesta",true);throw new AssertionError("invalid accepted");}
                    catch(IllegalStateException expected){}
                    req(s.recent(40).size()==1&&s.recent(40).get(0).prompt.equals("original"),"bad schema no overwrite");
                    try{s.recentDirectSubmissions();throw new AssertionError("invalid read trusted");}
                    catch(IllegalStateException expected){}
                }finally{c.deleteDatabase(invalid);}
                String orphan="qa-orphan-"+UUID.randomUUID();
                try(LocalStore s=new LocalStore(c,orphan)){
                    s.add(ID,"La planta de prueba es verde.","respuesta sintética",true);
                    // Synthetic fixture deletion only, represents a prior writer outside the current app.
                    s.getWritableDatabase().delete("turns","uid=?",new String[]{ID.toString()});
                    try{s.restoreEncrypted(new ByteArrayInputStream(backup),password);throw new AssertionError("orphan elevated");}
                    catch(java.io.IOException expected){}
                    req(s.recent(40).isEmpty()&&s.recentDirectSubmissions().isEmpty(),"orphan merge transaction refused");
                    req(count(s.getReadableDatabase(),"SELECT count(*) FROM turn_source")==1,"orphan evidence preserved");
                }finally{c.deleteDatabase(orphan);}
                out.putString("LUNA_PROVENANCE_CANDIDATE","PASS");
            } else if("after-old".equals(mode)){
                try(LocalStore s=new LocalStore(c,DB)){
                    req(s.recent(40).size()==7,"old writer preserved history");
                    req(s.recentDirectSubmissions().equals(List.of("La planta de prueba es verde.")),"old writer unknown");
                    req(s.recent(40).get(6).prompt.equals("nota del escritor anterior"),"old writer latest");
                    req(count(s.getReadableDatabase(),"PRAGMA user_version")==1,"version preserved");
                    s.add(UUID.randomUUID(),"La planta sigue verde.","respuesta nueva",true);
                    req(s.recentDirectSubmissions().size()==2,"append after old");
                }
                out.putString("LUNA_PROVENANCE_AFTER_OLD","PASS");
            }else throw new IllegalArgumentException("fixture mode");
            rc=Activity.RESULT_OK;
        }catch(Exception|AssertionError e){out.putString("error",e.toString());}
        finally{Arrays.fill(password,'\0');}
        finish(rc,out);
    }
}
