package org.luna.rehearsal;

import android.app.Activity;
import android.app.Instrumentation;
import android.content.ContentValues;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import android.os.Bundle;
import java.io.File;
import java.lang.reflect.Constructor;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.security.GeneralSecurityException;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.UUID;
import javax.crypto.SecretKey;

/** Isolated two-device-key rehearsal. No production table, key, password, or data. */
public final class MemoryPortableRehearsal extends Instrumentation {
    private static final UUID SOURCE=UUID.fromString("1157af82-8885-42ec-849f-147fab5a0a4b");
    private static final UUID DEST=UUID.fromString("f1e7a1d6-2a11-48ba-b38c-cd362699bb8e");
    private static final UUID[] ROWS={
        UUID.fromString("85891d23-11a1-4ab8-b9e3-7d05fa9d9040"),
        UUID.fromString("4420ff17-d5db-415d-b853-79d9a1f2bb2c")
    };
    private static final String CANARY="LUNA_PORTABLE_QA_f962d3";
    private String mode;
    private Method newKey,openKey,sealField,openField,sealArchive,openArchive,idOf,promptOf,replyOf;
    private Constructor<?> entry;
    private Object promptField,replyField;

    @Override public void onCreate(Bundle args) {
        super.onCreate(args);
        mode=args.getString("mode","invalid");
        start();
    }

    @Override public void onStart() {
        Bundle report=new Bundle();
        try {
            bind();
            runMode();
            report.putString("luna_memory_"+mode,"PASS");
            finish(Activity.RESULT_OK,report);
        } catch(Exception | AssertionError e) {
            report.putString("failure",android.util.Log.getStackTraceString(e));
            finish(Activity.RESULT_CANCELED,report);
        }
    }

    private static Method method(Class<?> cls,String name,Class<?>... args) throws Exception {
        Method m=cls.getDeclaredMethod(name,args);
        m.setAccessible(true);
        return m;
    }

    private void bind() throws Exception {
        ClassLoader target=getTargetContext().getClassLoader();
        Class<?> device=target.loadClass("org.luna.autonoma.MemoryDeviceKey");
        Class<?> envelope=target.loadClass("org.luna.autonoma.MemoryEnvelope");
        Class<?> field=target.loadClass("org.luna.autonoma.MemoryEnvelope$Field");
        Class<?> archive=target.loadClass("org.luna.autonoma.MemoryPortableArchive");
        Class<?> row=target.loadClass("org.luna.autonoma.MemoryPortableArchive$Entry");
        for(Object value:field.getEnumConstants()) {
            if(value.toString().equals("PROMPT")) promptField=value;
            if(value.toString().equals("REPLY")) replyField=value;
        }
        check(promptField!=null&&replyField!=null,"missing field identifiers");
        newKey=method(device,"createForNewStore",UUID.class);
        openKey=method(device,"openExisting",UUID.class);
        sealField=method(envelope,"seal",SecretKey.class,UUID.class,UUID.class,field,byte[].class);
        openField=method(envelope,"open",SecretKey.class,UUID.class,UUID.class,field,byte[].class);
        sealArchive=method(archive,"seal",List.class,char[].class);
        openArchive=method(archive,"open",byte[].class,char[].class);
        entry=row.getDeclaredConstructor(UUID.class,byte[].class,byte[].class);
        entry.setAccessible(true);
        idOf=method(row,"id");
        promptOf=method(row,"prompt");
        replyOf=method(row,"reply");
    }

    private void runMode() throws Exception {
        File dir=new File(getTargetContext().getNoBackupFilesDir(),"qa-portable-only");
        File source=new File(dir,"source.sqlite"), dest=new File(dir,"target.sqlite"), archive=new File(dir,"sample.lunamem");
        char[] password="portable-qa-only-497826".toCharArray();
        try {
            if("portableSeed".equals(mode)) {
                check(!dir.exists()&&dir.mkdir(),"fresh rehearsal directory required");
                SecretKey key=key(newKey,SOURCE);
                List<Object> rows=new ArrayList<>();
                for(int i=0;i<ROWS.length;i++) rows.add(entry.newInstance(ROWS[i],sample("P",i),sample("R",i)));
                try(SQLiteDatabase db=create(source)) { write(db,key,SOURCE,rows,false); scan(dir); }
                byte[] original=Files.readAllBytes(source.toPath());
                Files.write(archive.toPath(),(byte[])sealArchive.invoke(null,read(source,key,SOURCE),password));
                check(Arrays.equals(original,Files.readAllBytes(source.toPath())),"export changed source data");
            } else if("portableRestore".equals(mode)) {
                check(source.isFile()&&archive.isFile()&&!dest.exists(),"unexpected restore starting state");
                byte[] original=Files.readAllBytes(source.toPath());
                byte[] blob=Files.readAllBytes(archive.toPath());
                byte[] damaged=blob.clone();
                damaged[damaged.length-1]^=1;
                try {
                    openArchive.invoke(null,damaged,password);
                    throw new AssertionError("altered archive was accepted");
                } catch(InvocationTargetException e) {
                    if(!(e.getCause() instanceof GeneralSecurityException)) throw e;
                }
                check(!dest.exists(),"bad archive touched destination");
                List<?> rows=(List<?>)openArchive.invoke(null,blob,password);
                checkRows(rows);
                SecretKey key=key(newKey,DEST);
                try(SQLiteDatabase db=create(dest)) {
                    write(db,key,DEST,rows,true);
                    try(Cursor cur=db.rawQuery("SELECT count(*) FROM sample",null)) {
                        check(cur.moveToFirst()&&cur.getInt(0)==0,"aborted transaction left partial rows");
                    }
                    write(db,key,DEST,rows,false);
                    scan(dir);
                }
                check(Arrays.equals(original,Files.readAllBytes(source.toPath())),"restore changed source data");
            } else if("portableReopen".equals(mode)) {
                checkRows(read(source,key(openKey,SOURCE),SOURCE));
                checkRows(read(dest,key(openKey,DEST),DEST));
            } else throw new AssertionError("unknown mode");
            scan(dir);
        } finally { Arrays.fill(password,'\0'); }
    }

    private SecretKey key(Method factory,UUID store) throws Exception {
        SecretKey k=(SecretKey)factory.invoke(null,store);
        check(k!=null&&k.getEncoded()==null,"expected non-exportable key");
        return k;
    }

    private static SQLiteDatabase create(File file) {
        SQLiteDatabase db=SQLiteDatabase.openOrCreateDatabase(file,null);
        check(db.enableWriteAheadLogging(),"WAL unavailable");
        db.execSQL("CREATE TABLE sample (position INTEGER PRIMARY KEY, id TEXT UNIQUE NOT NULL, p BLOB NOT NULL, r BLOB NOT NULL)");
        return db;
    }

    private void write(SQLiteDatabase db,SecretKey k,UUID store,List<?> rows,boolean abort) throws Exception {
        db.beginTransaction();
        try {
            for(int i=0;i<rows.size();i++) {
                Object item=rows.get(i);
                UUID id=(UUID)idOf.invoke(item);
                ContentValues field=new ContentValues();
                field.put("position",i);
                field.put("id",id.toString());
                field.put("p",(byte[])sealField.invoke(null,k,store,id,promptField,promptOf.invoke(item)));
                field.put("r",(byte[])sealField.invoke(null,k,store,id,replyField,replyOf.invoke(item)));
                db.insertOrThrow("sample",null,field);
                if(abort) return;
            }
            db.setTransactionSuccessful();
        } finally { db.endTransaction(); }
    }

    private List<?> read(File file,SecretKey k,UUID store) throws Exception {
        List<Object> rows=new ArrayList<>();
        try(SQLiteDatabase db=SQLiteDatabase.openDatabase(file.getPath(),null,SQLiteDatabase.OPEN_READONLY);
            Cursor result=db.rawQuery("SELECT position,id,p,r,typeof(p),typeof(r) FROM sample ORDER BY position",null)) {
            while(result.moveToNext()) {
                check(result.getInt(0)==rows.size()&&"blob".equals(result.getString(4))&&"blob".equals(result.getString(5)),
                    "wrong order or SQL types");
                UUID id=UUID.fromString(result.getString(1));
                rows.add(entry.newInstance(id,openField.invoke(null,k,store,id,promptField,result.getBlob(2)),
                    openField.invoke(null,k,store,id,replyField,result.getBlob(3))));
            }
        }
        return rows;
    }

    private void checkRows(List<?> rows) throws Exception {
        check(rows.size()==ROWS.length,"wrong row count");
        for(int i=0;i<ROWS.length;i++) {
            Object row=rows.get(i);
            check(ROWS[i].equals(idOf.invoke(row))&&Arrays.equals(sample("P",i),(byte[])promptOf.invoke(row))
                &&Arrays.equals(sample("R",i),(byte[])replyOf.invoke(row)),"wrong ordered row after recovery");
        }
    }

    private static byte[] sample(String field,int i) {
        return (CANARY+" "+field+i+" café përshëndetje").getBytes(StandardCharsets.UTF_8);
    }

    private static void scan(File dir) throws Exception {
        File[] files=dir.listFiles();
        check(files!=null&&files.length>0,"nothing to scan");
        byte[] word=CANARY.getBytes(StandardCharsets.UTF_8);
        for(File f:files) {
            byte[] data=Files.readAllBytes(f.toPath());
            for(int i=0;i<=data.length-word.length;i++)
                check(!Arrays.equals(data,i,i+word.length,word,0,word.length),"plaintext in "+f.getName());
        }
    }

    private static void check(boolean pass,String reason) {
        if(!pass) throw new AssertionError(reason);
    }
}
