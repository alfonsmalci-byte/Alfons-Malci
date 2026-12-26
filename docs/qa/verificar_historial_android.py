#!/usr/bin/env python3
"""Working-copy Android backup acceptance test against host SQLite and JCE."""
from pathlib import Path
import subprocess
import sys
import tempfile

WORKER = r'''
import base64,sqlite3,sys
def dec(x): return None if x=="-" else base64.b64decode(x).decode()
def enc(x): return "-" if x is None else base64.b64encode(str(x).encode()).decode()
db=sqlite3.connect(sys.argv[1],isolation_level=None)
for line in sys.stdin:
    row=line.rstrip("\n").split("\t")
    try:
        c=db.execute(dec(row[0]),[dec(x) for x in row[1:]])
        for item in c:
            print("R\t"+"\t".join(map(enc,item)))
        print("OK",flush=True)
    except sqlite3.Error as exc:
        print("ERR\t"+enc(str(exc)),flush=True)
'''
JAVA = {
"android/content/Context.java": r'''
package android.content;
import java.nio.file.*;
public class Context {
    final Path root;
    public Context(Path root){this.root=root;}
    public Context getApplicationContext(){return this;}
    public Path db(String name){return root.resolve(name);}
    public void deleteDatabase(String name) throws Exception { Files.deleteIfExists(db(name)); }
}
''',
"android/content/ContentValues.java": r'''
package android.content;
import java.util.LinkedHashMap;
public class ContentValues extends LinkedHashMap<String,Object>{
    public void put(String k,String v){super.put(k,v);}
    public void put(String k,long v){super.put(k,v);}
}
''',
"android/database/Cursor.java": r'''
package android.database;
import java.util.List;
public class Cursor implements AutoCloseable {
    private final List<String[]> rows;
    private int pos=-1;
    public Cursor(List<String[]> rows){this.rows=rows;}
    public boolean moveToNext(){return ++pos<rows.size();}
    public boolean moveToFirst(){pos=0;return pos<rows.size();}
    public String getString(int n){return rows.get(pos)[n];}
    public long getLong(int n){return Long.parseLong(getString(n));}
    public boolean isNull(int n){return getString(n)==null;}
    public void close(){}
}
''',
"android/database/sqlite/SQLiteOpenHelper.java": r'''
package android.database.sqlite;
import android.content.Context;
public abstract class SQLiteOpenHelper implements AutoCloseable {
    private final Context context; private final String name; private SQLiteDatabase db;
    public SQLiteOpenHelper(Context context,String name,Object factory,int version){this.context=context;this.name=name;}
    public abstract void onCreate(SQLiteDatabase db);
    public abstract void onUpgrade(SQLiteDatabase db,int before,int after);
    public SQLiteDatabase getReadableDatabase(){return getWritableDatabase();}
    public SQLiteDatabase getWritableDatabase(){
        if(db==null){
            boolean exists=java.nio.file.Files.exists(context.db(name));
            db=new SQLiteDatabase(context.db(name));
            if(!exists)onCreate(db);
        }
        return db;
    }
    public void close(){if(db!=null){db.close();db=null;}}
}
''',
"android/database/sqlite/SQLiteDatabase.java": r'''
package android.database.sqlite;
import android.content.ContentValues;
import android.database.Cursor;
import java.io.*;
import java.nio.file.Path;
import java.nio.charset.StandardCharsets;
import java.util.*;

public class SQLiteDatabase implements AutoCloseable {
    private final Process worker;
    private final BufferedWriter input;
    private final BufferedReader output;
    private boolean ok;
    public SQLiteDatabase(Path path){
        try {
            worker=new ProcessBuilder("python3",System.getProperty("luna.sqlite.worker"),path.toString())
                .redirectError(ProcessBuilder.Redirect.INHERIT).start();
            input=new BufferedWriter(new OutputStreamWriter(worker.getOutputStream(),StandardCharsets.UTF_8));
            output=new BufferedReader(new InputStreamReader(worker.getInputStream(),StandardCharsets.UTF_8));
        } catch(IOException ex){throw new IllegalStateException(ex);}
    }
    static String enc(String x){return x==null?"-":Base64.getEncoder().encodeToString(x.getBytes(StandardCharsets.UTF_8));}
    static String dec(String x){return "-".equals(x)?null:new String(Base64.getDecoder().decode(x),StandardCharsets.UTF_8);}
    public Cursor rawQuery(String query,String[] args){
        try {
            input.write(enc(query));
            if(args!=null)for(String val:args){input.write("\t");input.write(enc(val));}
            input.write("\n");input.flush();
            List<String[]> rows=new ArrayList<>();
            for(String s;(s=output.readLine())!=null;){
                if(s.equals("OK"))return new Cursor(rows);
                if(s.startsWith("ERR\t"))throw new IllegalStateException(dec(s.substring(4)));
                if(!s.startsWith("R\t"))throw new IllegalStateException(s);
                rows.add(Arrays.stream(s.substring(2).split("\t",-1)).map(SQLiteDatabase::dec).toArray(String[]::new));
            }
            throw new IllegalStateException("SQLite worker terminated");
        } catch(IOException ex){throw new IllegalStateException(ex);}
    }
    public void execSQL(String sql){rawQuery(sql,null).close();}
    public Cursor query(String table,String[] cols,String sel,String[] args,String group,String having,String order){
        return query(table,cols,sel,args,group,having,order,null);
    }
    public Cursor query(String table,String[] cols,String sel,String[] args,String group,String having,String order,String limit){
        if(group!=null||having!=null)throw new UnsupportedOperationException();
        return rawQuery("SELECT "+String.join(",",cols)+" FROM "+table+(sel==null?"":" WHERE "+sel)
            +(order==null?"":" ORDER BY "+order)+(limit==null?"":" LIMIT "+limit),args);
    }
    public long insertOrThrow(String table,String ignored,ContentValues vals){
        rawQuery("INSERT INTO "+table+" ("+String.join(",",vals.keySet())+") VALUES ("
            +String.join(",",Collections.nCopies(vals.size(),"?"))+")",
            vals.values().stream().map(String::valueOf).toArray(String[]::new)).close();
        return 0L;
    }
    public void beginTransaction(){ok=false;execSQL("BEGIN");}
    public void setTransactionSuccessful(){ok=true;}
    public void endTransaction(){execSQL(ok?"COMMIT":"ROLLBACK");}
    public void close(){
        try {input.close();output.close();if(worker.waitFor()!=0)throw new IllegalStateException("SQLite worker failed");}
        catch(IOException|InterruptedException ex){throw new IllegalStateException(ex);}
    }
}
''',
"org/luna/autonoma/ParseJava.java": r'''
package org.luna.autonoma;
import java.io.File;
import java.util.*;
import javax.tools.*;
import com.sun.source.util.JavacTask;
public class ParseJava {
    public static void main(String[] args) throws Exception {
        JavaCompiler c=ToolProvider.getSystemJavaCompiler();
        var report=new DiagnosticCollector<JavaFileObject>();
        try(var mgr=c.getStandardFileManager(report,null,null)){
            var fs=mgr.getJavaFileObjectsFromFiles(Arrays.stream(args).map(File::new).toList());
            ((JavacTask)c.getTask(null,mgr,report,List.of("-proc:none"),null,fs)).parse().iterator().hasNext();
            for(var d:report.getDiagnostics())if(d.getKind()==Diagnostic.Kind.ERROR)throw new IllegalStateException(d.toString());
        }
    }
}
'''
}

def main():
    if len(sys.argv)!=2: raise SystemExit("Args: checkout nativo con parche aplicado")
    root=Path(sys.argv[1]).resolve(strict=True)
    src=root/"android-autonoma/app/src"
    local=src/"main/java/org/luna/autonoma/LocalStore.java"
    test=src/"androidTest/java/org/luna/autonoma/CognitiveStoreInstrumentation.java"
    actividad=src/"main/java/org/luna/autonoma/MainActivity.java"
    instrument=test.read_text()
    function=instrument[instrument.index("    private static void testOlderRestore("):instrument.index("    private void compareAssets()")]
    JAVA["org/luna/autonoma/HistoryHarness.java"]=r'''
package org.luna.autonoma;
import android.content.Context;
import java.nio.file.*;
import java.io.*;
import java.util.*;
import java.security.GeneralSecurityException;
public class HistoryHarness {
    private static void require(boolean valid,String label){if(!valid)throw new AssertionError(label);}
    public static void main(String[] a) throws Exception {
        char[] pass="SYNTHETIC-only-2026-password".toCharArray();
        testOlderRestore(new Context(Path.of(a[0])),pass);
        Arrays.fill(pass,'\0');
        System.out.println("LUNA_OLDER_HISTORY_HOST_SQLITE_PASS");
    }
'''+function+"}\n"
    with tempfile.TemporaryDirectory(prefix="luna-history-host-") as tmp:
        work=Path(tmp); out=work/"classes"; out.mkdir()
        worker=work/"sqlite_worker.py"; worker.write_text(WORKER)
        for file, text in JAVA.items():
            dest=work/file; dest.parent.mkdir(parents=True,exist_ok=True); dest.write_text(text)
        inputs=[str(work/p) for p in JAVA]+[str(local)]
        subprocess.run(["java","-m","jdk.compiler/com.sun.tools.javac.Main","-d",str(out),*inputs],check=True)
        subprocess.run(["java","-cp",str(out),"org.luna.autonoma.ParseJava",str(actividad),str(test)],check=True)
        subprocess.run(["java","-cp",str(out),f"-Dluna.sqlite.worker={worker}","org.luna.autonoma.HistoryHarness",str(work)],check=True)

if __name__=="__main__":
    main()
