package org.luna.rehearsal;

import android.app.Activity;
import android.app.Instrumentation;
import android.content.Context;
import android.database.sqlite.SQLiteDatabaseCorruptException;
import android.database.sqlite.SQLiteOpenHelper;
import android.os.Bundle;
import java.io.File;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.security.KeyStore;
import java.util.Arrays;
import java.util.TreeSet;
import java.util.UUID;
import javax.crypto.SecretKey;

/** Isolated synthetic corruption fixtures. Entry points are production code, not Android defaults. */
public final class MemorySnapshotSafetyRehearsal extends Instrumentation {
    private static final String[] SUFFIX={"","-wal","-shm"};
    private static final byte[] INVALID="NOT A DATABASE - LUNA QA ONLY".repeat(256).getBytes(StandardCharsets.US_ASCII);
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
        Class<?> preview=target.loadClass("org.luna.autonoma.MemorySnapshotPreview");
        Method prepare=method(preview,"prepare",Context.class);
        File source=ctx.getDatabasePath("luna-local.db");
        File snapshot=new File(ctx.getNoBackupFilesDir(),"memory-snapshot-v1/snapshot.db");
        File hold=new File(ctx.getNoBackupFilesDir(),"qa-retained-inputs");
        if("damagedSource".equals(mode)) {
            check(!source.exists()&&!snapshot.exists()&&hold.mkdir(),"fresh emulator required");
            check(source.getParentFile().isDirectory()||source.getParentFile().mkdirs(),"no database parent");
            writeDamagedFamily(source);
            TreeSet<String> before=aliases();
            rejected(prepare,ctx);
            assertDamagedFamily(source);
            check(!snapshot.exists() && aliases().equals(before),"source error created a new snapshot or key");
            for(String suffix:SUFFIX)
                Files.move(member(source,suffix).toPath(),new File(hold,"damaged-source"+suffix).toPath());
        } else if("verifiedWithDamagedSource".equals(mode)) {
            check(!source.exists()&&hold.isDirectory()&&!snapshot.exists(),"expected preserved earlier fixture");
            Class<?> type=target.loadClass("org.luna.autonoma.LocalStore");
            SQLiteOpenHelper live=(SQLiteOpenHelper)type.getConstructor(Context.class).newInstance(ctx);
            try {
                type.getMethod("add",String.class,String.class).invoke(live,"QA source first","QA response");
                type.getMethod("add",String.class,String.class).invoke(live,"QA source second","QA response two");
            } finally { live.close(); }
            byte[] pristine=Files.readAllBytes(source.toPath());
            check((long)prepare.invoke(null,ctx)==2,"initial copy");
            check(Arrays.equals(pristine,Files.readAllBytes(source.toPath())),"snapshot changed source bytes");
            check(snapshot.isFile(),"snapshot missing");
            Files.move(source.toPath(),new File(hold,"original-synthetic.db").toPath());
            writeDamagedFamily(source);
            byte[] before=Files.readAllBytes(snapshot.toPath());
            TreeSet<String> keys=aliases();
            check((long)prepare.invoke(null,ctx)==2,"finished copy depends on original");
            assertDamagedFamily(source);
            check(Arrays.equals(before,Files.readAllBytes(snapshot.toPath())) && aliases().equals(keys),
                "verification changed finished copy or key");
        } else if("damagedDestination".equals(mode)) {
            check(snapshot.isFile()&&hold.isDirectory(),"expected existing snapshot fixture");
            String id=ctx.getSharedPreferences("memory_snapshot_preview_v1",Context.MODE_PRIVATE)
                .getString("reserved_store_uuid",null);
            check(id!=null,"missing destination UUID");
            UUID store=UUID.fromString(id), row=UUID.fromString("86c13a31-4c62-433c-a2e4-9266f3a5dbb9");
            Class<?> device=target.loadClass("org.luna.autonoma.MemoryDeviceKey");
            Method openKey=method(device,"openExisting",UUID.class);
            Class<?> envelope=target.loadClass("org.luna.autonoma.MemoryEnvelope");
            Class<?> field=target.loadClass("org.luna.autonoma.MemoryEnvelope$Field");
            Object prompt=field.getEnumConstants()[0];
            Method seal=method(envelope,"seal",SecretKey.class,UUID.class,UUID.class,field,byte[].class);
            Method open=method(envelope,"open",SecretKey.class,UUID.class,UUID.class,field,byte[].class);
            byte[] sample="QA key continuity".getBytes(StandardCharsets.UTF_8);
            byte[] tag=(byte[])seal.invoke(null,openKey.invoke(null,store),store,row,prompt,sample);
            for(String suffix:SUFFIX) {
                File existing=member(snapshot,suffix);
                if(existing.exists())
                    Files.move(existing.toPath(),new File(hold,"original-snapshot"+suffix).toPath());
            }
            writeDamagedFamily(snapshot);
            TreeSet<String> before=aliases();
            rejected(prepare,ctx);
            assertDamagedFamily(snapshot);
            assertDamagedFamily(source);
            check(aliases().equals(before)&&Arrays.equals(sample,(byte[])open.invoke(null,
                openKey.invoke(null,store),store,row,prompt,tag)),"destination error rotated or removed its key");
        } else throw new AssertionError("unknown mode");
    }

    private static void rejected(Method prepare,Context ctx) throws Exception {
        try {
            prepare.invoke(null,ctx);
            throw new AssertionError("damaged database reported success");
        } catch(InvocationTargetException e) {
            if(!(e.getCause() instanceof SQLiteDatabaseCorruptException)) throw e;
            check("La base de datos se conservó para su recuperación".equals(e.getCause().getMessage()),
                "preserve handler was not exercised");
        }
    }
    private static TreeSet<String> aliases() throws Exception {
        KeyStore keys=KeyStore.getInstance("AndroidKeyStore");
        keys.load(null);
        return new TreeSet<>(java.util.Collections.list(keys.aliases()));
    }
    private static File member(File db,String suffix) { return new File(db.getPath()+suffix); }
    private static void writeDamagedFamily(File db) throws Exception {
        for(String suffix:SUFFIX) {
            File f=member(db,suffix);
            check(!f.exists(),"fixture would overwrite a path");
            Files.write(f.toPath(),suffix.isEmpty()?INVALID:new byte[0]);
        }
    }
    private static void assertDamagedFamily(File db) throws Exception {
        for(String suffix:SUFFIX) {
            File f=member(db,suffix);
            check(f.isFile()&&Arrays.equals(Files.readAllBytes(f.toPath()),suffix.isEmpty()?INVALID:new byte[0]),
                "database or sidecar changed or disappeared");
        }
    }
    private static Method method(Class<?> cls,String name,Class<?>... arg) throws Exception {
        Method m=cls.getDeclaredMethod(name,arg);
        m.setAccessible(true);
        return m;
    }
    private static void check(boolean pass,String why) { if(!pass) throw new AssertionError(why); }
}
