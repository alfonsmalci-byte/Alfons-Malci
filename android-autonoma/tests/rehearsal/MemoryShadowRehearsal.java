package org.luna.rehearsal;

import android.app.Activity;
import android.app.Instrumentation;
import android.content.ContentValues;
import android.content.Context;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import android.database.sqlite.SQLiteOpenHelper;
import android.os.Bundle;
import java.io.File;
import java.io.IOException;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.security.MessageDigest;
import java.util.Arrays;
import java.util.UUID;
import java.util.concurrent.CancellationException;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.function.BooleanSupplier;
import javax.crypto.SecretKey;

/** Tests an actual LocalStore on a fresh isolated emulator. Never install on a real phone. */
public final class MemoryShadowRehearsal extends Instrumentation {
    private static final UUID STORE=UUID.fromString("aa512d47-45b5-48de-8863-6eb5622da143");
    private static final long[] IDS={-7,1,29};
    private static final String CANARY="LUNA_SHADOW_QA_d38e1";
    private String mode;
    @Override public void onCreate(Bundle args) {
        super.onCreate(args);
        mode=args.getString("mode","invalid");
        start();
    }
    @Override public void onStart() {
        Bundle report=new Bundle();
        try {
            runMode();
            report.putString("luna_memory_"+mode,"PASS");
            finish(Activity.RESULT_OK,report);
        } catch(Exception | AssertionError e) {
            report.putString("failure",android.util.Log.getStackTraceString(e));
            finish(Activity.RESULT_CANCELED,report);
        }
    }

    private void runMode() throws Exception {
        Context ctx=getTargetContext();
        ClassLoader target=ctx.getClassLoader();
        Class<?> stageClass=target.loadClass("org.luna.autonoma.MemoryShadowCopy");
        Method stage=method(stageClass,"stage",SQLiteDatabase.class,SQLiteDatabase.class,
            UUID.class,SecretKey.class,BooleanSupplier.class);
        Class<?> device=target.loadClass("org.luna.autonoma.MemoryDeviceKey");
        File legacy=ctx.getDatabasePath("luna-local.db");
        File dir=new File(ctx.getNoBackupFilesDir(),"qa-shadow-only");
        File staged=new File(dir,"encrypted.db");
        File occupied=new File(dir,"occupied.db");
        File fingerprint=new File(dir,"original.sha256");
        if("shadowSeed".equals(mode)) {
            check(!legacy.exists()&&!dir.exists()&&dir.mkdir(),"fresh emulator storage required");
            Class<?> type=target.loadClass("org.luna.autonoma.LocalStore");
            SQLiteOpenHelper nativeStore=(SQLiteOpenHelper)type.getConstructor(Context.class).newInstance(ctx);
            try {
                SQLiteDatabase db=nativeStore.getWritableDatabase();
                check(db.getVersion()==1,"legacy version");
                for(int i=0;i<IDS.length;i++) {
                    ContentValues row=new ContentValues();
                    row.put("id",IDS[i]);
                    row.put("uid",id(i).toString());
                    row.put("prompt",text("P",i));
                    row.put("reply",text("R",i));
                    db.insertOrThrow("turns",null,row);
                }
            } finally { nativeStore.close(); }
            Files.write(fingerprint.toPath(),digest(legacy));
            return;
        }

        check(legacy.isFile()&&fingerprint.isFile(),"seed did not persist");
        check(Arrays.equals(digest(legacy),Files.readAllBytes(fingerprint.toPath())),"legacy file changed");
        if("shadowHold".equals(mode)) {
            check(!staged.exists()&&!occupied.exists(),"unexpected prior destination");
            SecretKey key=(SecretKey)method(device,"createForNewStore",UUID.class).invoke(null,STORE);
            try(SQLiteDatabase source=SQLiteDatabase.openDatabase(legacy.getPath(),null,SQLiteDatabase.OPEN_READONLY);
                SQLiteDatabase copy=SQLiteDatabase.openOrCreateDatabase(staged,null)) {
                check(copy.enableWriteAheadLogging(),"WAL unavailable in kill rehearsal");
                AtomicInteger checkpoints=new AtomicInteger();
                stage.invoke(null,source,copy,STORE,key,(BooleanSupplier)()->{
                    if(checkpoints.incrementAndGet()==3) {
                        // One row has been inserted and verified, but the transaction is not committed.
                        android.util.Log.i("LunaShadowQA","READY_AT_UNCOMMITTED_ROW "+android.os.Process.myPid());
                        android.os.SystemClock.sleep(45_000);
                        throw new AssertionError("emulator controller did not stop the process");
                    }
                    return false;
                });
                throw new AssertionError("uncommitted interruption did not happen");
            }
        } else if("shadowStage".equals(mode)) {
            check(staged.isFile()&&!occupied.exists(),"missing interrupted destination or unexpected prior fixture");
            SecretKey key=(SecretKey)method(device,"openExisting",UUID.class).invoke(null,STORE);
            check(key.getEncoded()==null,"expected non-exportable fixture key");
            try(SQLiteDatabase source=SQLiteDatabase.openDatabase(legacy.getPath(),null,SQLiteDatabase.OPEN_READONLY);
                SQLiteDatabase crowded=SQLiteDatabase.openOrCreateDatabase(occupied,null);
                SQLiteDatabase copy=SQLiteDatabase.openOrCreateDatabase(staged,null)) {
                check(scalar(copy,"SELECT count(*) FROM sqlite_master WHERE name='shadow_turns'")==0,
                    "abrupt process stop persisted an incomplete destination");
                crowded.execSQL("CREATE TABLE sqlitex_history (n INTEGER)");
                crowded.execSQL("INSERT INTO sqlitex_history VALUES (73)");
                reject(stage,source,crowded,key,()->false,IOException.class);
                check(scalar(crowded,"SELECT n FROM sqlitex_history")==73
                    && scalar(crowded,"SELECT count(*) FROM sqlite_master WHERE name='shadow_turns'")==0,
                    "rejected copy modified an occupied destination");
                check(copy.enableWriteAheadLogging(),"WAL unavailable");
                AtomicInteger checkpoints=new AtomicInteger();
                reject(stage,source,copy,key,()->checkpoints.incrementAndGet()==3,CancellationException.class);
                check(checkpoints.get()==3 && scalar(copy,"SELECT count(*) FROM sqlite_master WHERE name='shadow_turns'")==0,
                    "cancellation after one row left a partial destination");
                long count=(long)stage.invoke(null,source,copy,STORE,key,(BooleanSupplier)()->false);
                check(count==IDS.length && scalar(copy,"SELECT count(*) FROM shadow_turns")==IDS.length,
                    "wrong staged count");
                scan(staged);
                File wal=new File(staged.getPath()+"-wal");
                check(wal.isFile()&&wal.length()>0,"WAL contents not exercised");
                scan(wal);
                reject(stage,source,copy,key,()->false,IOException.class);
                check(scalar(copy,"SELECT count(*) FROM shadow_turns")==IDS.length,"repeat modified valid staged rows");
            }
        } else if("shadowReopen".equals(mode)) {
            SecretKey key=(SecretKey)method(device,"openExisting",UUID.class).invoke(null,STORE);
            Class<?> envelope=target.loadClass("org.luna.autonoma.MemoryEnvelope");
            Class<?> field=target.loadClass("org.luna.autonoma.MemoryEnvelope$Field");
            Method open=method(envelope,"open",SecretKey.class,UUID.class,UUID.class,field,byte[].class);
            Object p=null,r=null;
            for(Object f:field.getEnumConstants()) {
                if(f.toString().equals("PROMPT")) p=f;
                if(f.toString().equals("REPLY")) r=f;
            }
            check(p!=null&&r!=null,"missing field identifiers");
            try(SQLiteDatabase db=SQLiteDatabase.openDatabase(staged.getPath(),null,SQLiteDatabase.OPEN_READONLY);
                Cursor rows=db.rawQuery("SELECT id,uid,prompt,reply FROM shadow_turns ORDER BY id",null)) {
                for(int i=0;i<IDS.length;i++) {
                    check(rows.moveToNext()&&rows.getLong(0)==IDS[i]&&rows.getString(1).equals(id(i).toString()),
                        "wrong order, ID, or UUID");
                    check(rows.getType(2)==Cursor.FIELD_TYPE_BLOB&&rows.getType(3)==Cursor.FIELD_TYPE_BLOB,
                        "unencrypted field type");
                    check(Arrays.equals(bytes(text("P",i)),(byte[])open.invoke(null,key,STORE,id(i),p,rows.getBlob(2)))
                        &&Arrays.equals(bytes(text("R",i)),(byte[])open.invoke(null,key,STORE,id(i),r,rows.getBlob(3))),
                        "wrong restored bytes");
                }
                check(!rows.moveToNext(),"unexpected extra row");
            }
        } else throw new AssertionError("unknown mode");
        scan(staged);
        check(Arrays.equals(digest(legacy),Files.readAllBytes(fingerprint.toPath())),"legacy SQLite changed");
    }
    private static void reject(Method stage,SQLiteDatabase legacy,SQLiteDatabase dst,SecretKey key,
                               BooleanSupplier stop,Class<?> expected) throws Exception {
        try {
            stage.invoke(null,legacy,dst,STORE,key,stop);
            throw new AssertionError("unexpected accepted shadow copy");
        } catch(InvocationTargetException e) {
            if(!expected.isInstance(e.getCause())) throw e;
        }
    }
    private static Method method(Class<?> cls,String name,Class<?>... arg) throws Exception {
        Method m=cls.getDeclaredMethod(name,arg);
        m.setAccessible(true);
        return m;
    }
    private static long scalar(SQLiteDatabase db,String query) {
        try(Cursor row=db.rawQuery(query,null)) {
            check(row.moveToFirst(),"missing scalar");
            return row.getLong(0);
        }
    }
    private static byte[] digest(File file) throws Exception {
        return MessageDigest.getInstance("SHA-256").digest(Files.readAllBytes(file.toPath()));
    }
    private static void scan(File file) throws Exception {
        byte[] all=Files.readAllBytes(file.toPath()), needle=bytes(CANARY);
        for(int i=0;i<=all.length-needle.length;i++)
            check(!Arrays.equals(all,i,i+needle.length,needle,0,needle.length),"plain text in destination");
    }
    private static UUID id(int i) { return UUID.nameUUIDFromBytes(bytes(CANARY+"-row-"+i)); }
    private static String text(String field,int i) { return CANARY+" "+field+i+" café përshëndetje"; }
    private static byte[] bytes(String s) { return s.getBytes(StandardCharsets.UTF_8); }
    private static void check(boolean pass,String why) { if(!pass) throw new AssertionError(why); }
}
