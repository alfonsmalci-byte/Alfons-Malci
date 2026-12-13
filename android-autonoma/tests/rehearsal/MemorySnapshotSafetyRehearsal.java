package org.luna.rehearsal;

import android.app.Activity;
import android.app.Instrumentation;
import android.content.Context;
import android.content.Intent;
import android.os.SystemClock;
import android.view.accessibility.AccessibilityNodeInfo;
import android.database.sqlite.SQLiteDatabase;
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
        } catch(Exception | AssertionError | LinkageError e) {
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
            Throwable why=rejected(prepare,ctx);
            assertDamagedFamily(source);
            check(!snapshot.exists() && aliases().equals(before),"source error created a new snapshot or key");
            check("La base de datos se conservó para su recuperación".equals(why.getMessage()),
                "source open did not exercise the preserve handler");
            for(String suffix:SUFFIX)
                Files.move(member(source,suffix).toPath(),new File(hold,"damaged-source"+suffix).toPath());
        } else if("verifiedWithDamagedSource".equals(mode)) {
            check(!source.exists()&&hold.isDirectory()&&!snapshot.exists(),"expected preserved earlier fixture");
            seedSource(ctx);
            byte[] pristine=Files.readAllBytes(source.toPath());
            check((long)prepare.invoke(null,ctx)==2,"initial copy missing turns");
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
            Throwable why=rejected(prepare,ctx);
            assertDamagedFamily(snapshot);
            assertDamagedFamily(source);
            check(aliases().equals(before)&&Arrays.equals(sample,(byte[])open.invoke(null,
                openKey.invoke(null,store),store,row,prompt,tag)),"destination error rotated or removed its key");
            String branch="La base de datos se conservó para su recuperación".equals(why.getMessage())
                ? "preserve_handler" : "sqlite_readonly_error";
            android.util.Log.i("LunaSnapshotQA","destination="+branch);
        } else if("uiDamaged".equals(mode)) {
            assertDamagedFamily(snapshot);
            assertDamagedFamily(source);
            // Restore the healthy synthetic original before checking the error UI.
            for(String suffix:SUFFIX)
                Files.move(member(source,suffix).toPath(),new File(hold,"second-damaged-source"+suffix).toPath());
            Files.move(new File(hold,"original-synthetic.db").toPath(),source.toPath());
            Activity app=launch(ctx);
            try {
                openSheet();
                clickDialogButton("button1","Preparar");
                waitForText("No se pudo preparar la copia cifrada.",false);
                check(find("Copia cifrada local comprobada:",false)==null,"damaged destination showed success");
                assertDamagedFamily(snapshot);
            } finally { runOnMainSync(app::finish); }
        } else if("uiFresh".equals(mode)) {
            check(!source.exists()&&!snapshot.exists(),"fresh emulator app data required");
            seedSource(ctx);
            byte[] pristine=Files.readAllBytes(source.toPath());
            TreeSet<String> keys=aliases();
            Activity app=launch(ctx);
            try {
                openSheet();
                clickDialogButton("button2","Cancelar");
                waitForText("Opciones",true);
                check(!snapshot.exists()&&aliases().equals(keys),"cancel created a copy or key");
                openSheet();
                clickDialogButton("button1","Preparar");
                waitForText("Copia cifrada local comprobada: 2 turnos.",false);
                check(snapshot.isFile(),"UI success without a copy");
                check(Arrays.equals(pristine,Files.readAllBytes(source.toPath())),"UI changed source bytes");
            } finally { runOnMainSync(app::finish); }
        } else if("integrity".equals(mode)) {
            check(source.isFile()&&snapshot.isFile(),"expected healthy synthetic fixture");
            byte[] pristineSource=Files.readAllBytes(source.toPath());
            byte[] pristineSnapshot=Files.readAllBytes(snapshot.toPath());
            check((long)prepare.invoke(null,ctx)==2,"healthy snapshot did not survive process restart");

            String id=ctx.getSharedPreferences("memory_snapshot_preview_v1",Context.MODE_PRIVATE)
                .getString("reserved_store_uuid",null);
            check(id!=null,"missing destination UUID");
            UUID store=UUID.fromString(id);
            Method openKey=method(target.loadClass("org.luna.autonoma.MemoryDeviceKey"),"openExisting",UUID.class);
            SecretKey key=(SecretKey)openKey.invoke(null,store);
            Method verify=method(target.loadClass("org.luna.autonoma.MemorySnapshotIntegrity"),"verify",
                SQLiteDatabase.class,UUID.class,SecretKey.class);
            String[] changes={
                "DELETE FROM shadow_turns WHERE id=(SELECT MAX(id) FROM shadow_turns)",
                "UPDATE shadow_turns SET id=-20 WHERE id=(SELECT MAX(id) FROM shadow_turns)",
                "DROP TABLE shadow_integrity"
            };
            for(int i=0;i<changes.length;i++) {
                File damaged=new File(ctx.getNoBackupFilesDir(),"qa-integrity-"+i+".db");
                Files.copy(snapshot.toPath(),damaged.toPath());
                try(SQLiteDatabase writable=SQLiteDatabase.openDatabase(damaged.getPath(),null,SQLiteDatabase.OPEN_READWRITE)) {
                    writable.execSQL(changes[i]);
                }
                byte[] afterMutation=Files.readAllBytes(damaged.toPath());
                try(SQLiteDatabase read=SQLiteDatabase.openDatabase(damaged.getPath(),null,SQLiteDatabase.OPEN_READONLY)) {
                    try {
                        verify.invoke(null,read,store,key);
                        throw new AssertionError("mutated snapshot accepted: "+i);
                    } catch(InvocationTargetException ex) {
                        String expected=i==2?"La copia no tiene verificación de integridad"
                            :"La copia no conserva todos los turnos en su orden";
                        check(ex.getCause() instanceof java.io.IOException && expected.equals(ex.getCause().getMessage()),
                            "mutation rejected for the wrong cause: "+i+" "+ex.getCause());
                    }
                }
                check(Arrays.equals(afterMutation,Files.readAllBytes(damaged.toPath())),"verification rewrote test mutation");
                android.util.Log.i("LunaSnapshotQA","integrity_case_"+i+"=PASS");
            }
            check(Arrays.equals(pristineSnapshot,Files.readAllBytes(snapshot.toPath()))
                && Arrays.equals(pristineSource,Files.readAllBytes(source.toPath())),"tests changed the originals");
        } else if("inventoryUi".equals(mode)) {
            check(!new File(ctx.getFilesDir(),"qwen2-05b.litertlm").exists(),"no model may be staged for this test");
            byte[] pristine=Files.readAllBytes(source.toPath());
            Activity app=launch(ctx);
            try {
                click("Opciones");
                click("Calcular material pendiente");
                setField("Material","Cinta de ensayo");
                setField("Cantidad pedida","9");
                setField("Cantidad entregada","7");
                selectUnit("Unidad pedida","rollos");
                selectUnit("Unidad entregada","rollos");
                clickDialogButton("button1","Calcular");
                waitForText("Material | Cantidad pendiente | Unidad\nCinta de ensayo | 2 | rollos",false);
                setField("Cantidad pedida","8");
                check(find("Material | Cantidad pendiente | Unidad",false)==null,"stale result survived an edit");
                clickDialogButton("button1","Calcular");
                waitForText("Material | Cantidad pendiente | Unidad\nCinta de ensayo | 1 | rollos",false);
                selectUnit("Unidad entregada","unidades");
                clickDialogButton("button1","Calcular");
                waitForText("Las dos unidades deben coincidir.",false);
                selectUnit("Unidad entregada","rollos");
                setField("Cantidad entregada","9");
                clickDialogButton("button1","Calcular");
                waitForText("Diferencia en Cinta de ensayo: se entregó de más (1 rollos).",false);
                clickDialogButton("button2","Cerrar");
                check(Arrays.equals(pristine,Files.readAllBytes(source.toPath())),"tool modified chat storage");
            } finally { runOnMainSync(app::finish); }
        } else if(mode.startsWith("facts")) {
            check(!new File(ctx.getFilesDir(),"qwen2-05b.litertlm").exists(),"no model may be staged");
            if("factsWrite".equals(mode)){
                Class<?> type=target.loadClass("org.luna.autonoma.LocalStore");
                SQLiteOpenHelper live=(SQLiteOpenHelper)type.getConstructor(Context.class).newInstance(ctx);
                try{type.getMethod("add",String.class,String.class).invoke(live,
                    "La referencia de ensayo era JUNCO41.","He anotado la referencia anterior JUNCO41.");}
                finally{live.close();}
            }
            byte[] pristine=Files.readAllBytes(source.toPath());
            File record=new File(ctx.getNoBackupFilesDir(),"luna-confirmed-facts.v1");
            String label="Referencia de ensayo", first="JUNCO41", corrected="FARO82";
            Activity app=launch(ctx);
            try {
                if("factsQuestion".equals(mode)||"factsQuestionForgotten".equals(mode)){
                    waitForText("He anotado la referencia anterior JUNCO41.",false);
                    String ordinary="Borrador normal de ensayo";
                    setField("Escribe a Luna",ordinary);
                    click("Consultar dato privado");
                    setField("Etiqueta o pregunta privada","¿Qué tienes guardado como «Referencia de ensayo»?");
                    clickDialogButton("button1","Consultar");
                    waitForText("factsQuestion".equals(mode)?label+": "+corrected:
                        "No hay un dato guardado con esa etiqueta.",false);
                    check(find(label+": "+first,false)==null,"older chat overrode the private record");
                    setField("Etiqueta o pregunta privada","¿Cuál es mi referencia?");
                    clickDialogButton("button1","Consultar");
                    waitForText("No hay un dato guardado con esa etiqueta.",false);
                    setField("Etiqueta o pregunta privada","¿Qué tienes guardado como «?");
                    check(find("No hay un dato guardado con esa etiqueta.",false)==null,"previous result visible after field edit");
                    clickDialogButton("button1","Consultar");
                    waitForText("Usa solo una etiqueta para consultar un dato.",false);
                    clickDialogButton("button2","Cerrar");
                    waitForText(ordinary,true);
                    click("Consultar dato privado");
                    var reopenedField=waitForAttribute("Etiqueta o pregunta privada",true);
                    check(reopenedField.isShowingHintText()||reopenedField.getText()==null,
                        "private input retained after dismissal");
                    clickDialogButton("button2","Cerrar");
                    waitForText(ordinary,true);
                    check(Arrays.equals(pristine,Files.readAllBytes(source.toPath())),"private input or answer leaked to chat storage");
                    return;
                }
                click("Opciones");
                click("Datos privados confirmados");
                setField("Etiqueta del dato",label);
                if("factsWrite".equals(mode)){
                    check(!record.exists(),"fresh record required");
                    clickDialogButton("button3","Consultar");
                    waitForText("No hay un dato guardado con esa etiqueta.",false);
                    setField("Dato que quieres guardar",first);
                    clickDialogButton("button1","Guardar");
                    waitForText("Guardar dato nuevo",false);
                    clickDialogButton("button1","Confirmar");
                    waitForText("Dato cifrado guardado en este móvil.",false);
                    byte[] initial=Files.readAllBytes(record.toPath());
                    setField("Dato que quieres guardar",corrected);
                    clickDialogButton("button1","Guardar");
                    waitForText("Corregir dato guardado",false);
                    clickDialogButton("button2","Cancelar");
                    check(Arrays.equals(initial,Files.readAllBytes(record.toPath())),"cancel touched register");
                    clickDialogButton("button1","Guardar");
                    waitForText("Corregir dato guardado",false);
                    clickDialogButton("button1","Confirmar");
                    waitForText("Dato cifrado guardado en este móvil.",false);
                    byte[] changed=Files.readAllBytes(record.toPath());
                    long deadline=SystemClock.elapsedRealtime()+5000;
                    while(Arrays.equals(initial,changed)&&SystemClock.elapsedRealtime()<deadline){
                        Thread.sleep(100);
                        changed=Files.readAllBytes(record.toPath());
                    }
                    check(!Arrays.equals(initial,changed)&&Arrays.equals(Arrays.copyOf(initial,16),Arrays.copyOf(changed,16)),
                        "correction failed or replaced store identity");
                }else if("factsReopen".equals(mode)){
                    byte[] bytes=Files.readAllBytes(record.toPath());
                    String disk=new String(bytes,StandardCharsets.ISO_8859_1);
                    check(!disk.contains(first)&&!disk.contains(corrected)&&!disk.contains("Referencia"),"plaintext detected");
                    clickDialogButton("button3","Consultar");
                    waitForText(label+": "+corrected,false);
                    setField("Etiqueta del dato","Referencia inexistente");
                    clickDialogButton("button3","Consultar");
                    waitForText("No hay un dato guardado con esa etiqueta.",false);
                    check(Arrays.equals(bytes,Files.readAllBytes(record.toPath())),"reading changed stored record");
                }else if("factsForget".equals(mode)){
                    setField("Etiqueta del dato","Referencia que se conserva");
                    setField("Dato que quieres guardar","NIEBLA59");
                    clickDialogButton("button1","Guardar");
                    waitForText("Guardar dato nuevo",false);
                    clickDialogButton("button1","Confirmar");
                    waitForText("Dato cifrado guardado en este móvil.",false);
                    clickDialogButton("button3","Consultar");
                    waitForText("Referencia que se conserva: NIEBLA59",false);
                    setField("Etiqueta del dato",label);
                    byte[] initial=Files.readAllBytes(record.toPath());
                    clickLabeledButton("Olvidar dato");
                    waitForText("Olvidar este dato",false);
                    clickDialogButton("button2","Cancelar");
                    check(Arrays.equals(initial,Files.readAllBytes(record.toPath())),"cancel changed private register");
                    clickDialogButton("button3","Consultar");
                    waitForText(label+": "+corrected,false);
                    clickLabeledButton("Olvidar dato");
                    waitForText("Olvidar este dato",false);
                    clickDialogButton("button1","Confirmar");
                    waitForText("Dato quitado del registro privado.",false);
                    byte[] after=Files.readAllBytes(record.toPath());
                    check(!Arrays.equals(initial,after)&&Arrays.equals(Arrays.copyOf(initial,16),Arrays.copyOf(after,16)),
                        "fact removal changed store identity or made no change");
                }else if("factsForgetReopen".equals(mode)){
                    clickDialogButton("button3","Consultar");
                    waitForText("No hay un dato guardado con esa etiqueta.",false);
                    setField("Etiqueta del dato","Referencia que se conserva");
                    clickDialogButton("button3","Consultar");
                    waitForText("Referencia que se conserva: NIEBLA59",false);
                }else if("factsDamaged".equals(mode)){
                    byte[] corrupt=Files.readAllBytes(record.toPath());
                    corrupt[corrupt.length-1]^=1;
                    Files.write(record.toPath(),corrupt);
                    TreeSet<String> keys=aliases();
                    clickDialogButton("button3","Consultar");
                    waitForText("No se pudo leer el registro privado. No se modificó.",false);
                    setField("Dato que quieres guardar","INVALID99");
                    clickDialogButton("button1","Guardar");
                    waitForText("No se pudo leer el registro privado. No se modificó.",false);
                    check(find("Confirmar",false)==null,"damaged register allowed overwrite confirmation");
                    check(keys.equals(aliases())&&Arrays.equals(corrupt,Files.readAllBytes(record.toPath())),
                        "failure altered record or keys");
                }else throw new AssertionError("unknown facts mode");
                check(Arrays.equals(pristine,Files.readAllBytes(source.toPath())),"facts modified chat database");
            }finally{runOnMainSync(app::finish);}
        } else if(mode.startsWith("work")) {
            Method read=method(target.loadClass("org.luna.autonoma.WorkPreference"),"read",Context.class);
            var prefs=ctx.getSharedPreferences("luna_work_preference_v1",Context.MODE_PRIVATE);
            if("workSet".equals(mode)||"workCorrect".equals(mode)){
                boolean first="workSet".equals(mode);
                check(((Enum<?>)read.invoke(null,ctx)).name().equals(first?"NONE":"BULLETS"),"unexpected initial preference");
                String oldId=prefs.getString("store_id",null);
                String oldCipher=prefs.getString("format_sealed",null);
                Activity app=launch(ctx);
                try {
                    click("Opciones");
                    click("Formato de listas de materiales");
                    check(((Enum<?>)read.invoke(null,ctx)).name().equals(first?"NONE":"BULLETS"),"opening changed preference");
                    click(first?"Lista breve":"Tabla: material, cantidad, unidad");
                    clickDialogButton("button1","Guardar");
                    waitForText("Preferencia cifrada guardada en este móvil.",false);
                } finally { runOnMainSync(app::finish); }
                check(((Enum<?>)read.invoke(null,ctx)).name().equals(first?"BULLETS":"TABLE"),"wrong stored preference");
                String id=prefs.getString("store_id",null), cipher=prefs.getString("format_sealed",null);
                check(id!=null&&cipher!=null&&!cipher.equals(oldCipher),"no new ciphertext");
                check(first||id.equals(oldId),"correction changed key identity");
            } else if("workReopen".equals(mode)) {
                check(((Enum<?>)read.invoke(null,ctx)).name().equals("TABLE"),"correction lost after force stop");
                File xml=new File(ctx.getApplicationInfo().dataDir,"shared_prefs/luna_work_preference_v1.xml");
                String raw=new String(Files.readAllBytes(xml.toPath()),StandardCharsets.UTF_8);
                check(!raw.contains(">TABLE<")&&!raw.contains(">BULLETS<"),"preference stored as plaintext");
                Class<?> format=target.loadClass("org.luna.autonoma.WorkFormat");
                Class<?> router=target.loadClass("org.luna.autonoma.LunaContext");
                Method input=method(router,"inferenceInput",String.class,java.util.List.class,String.class,format);
                String job="Prepara una lista de materiales: 4 metros de cuerda y 3 cajas.";
                Object saved=input.invoke(null,job,java.util.List.of(),null,read.invoke(null,ctx));
                Object control=input.invoke(null,job,java.util.List.of(),null,null);
                Method system=method(saved.getClass(),"system");
                String hint="tabla con las columnas material, cantidad y unidad";
                check(((String)system.invoke(saved)).contains(hint)&&!((String)system.invoke(control)).contains(hint),
                    "preference did not change ordinary local model input");
            } else throw new AssertionError("unknown work mode");
        } else throw new AssertionError("unknown mode");
    }

    private void clickLabeledButton(String expected) throws Exception {
        long until=SystemClock.elapsedRealtime()+10_000;
        int scrolled=0;
        do {
            AccessibilityNodeInfo root=getUiAutomation().getRootInActiveWindow();
            AccessibilityNodeInfo node=buttonIn(root,expected);
            if(node!=null && node.isVisibleToUser() && node.isEnabled() && node.isClickable()){
                android.util.Log.i("LunaSnapshotQA","button="+node.getText()+" scroll_actions="+scrolled);
                check(node.performAction(AccessibilityNodeInfo.ACTION_CLICK),"unable to click named button");
                return;
            }
            AccessibilityNodeInfo pane=scrollable(root);
            if(pane!=null && pane.performAction(AccessibilityNodeInfo.ACTION_SCROLL_FORWARD))scrolled++;
            Thread.sleep(150);
        }while(SystemClock.elapsedRealtime()<until);
        throw new AssertionError("button unavailable after scroll attempts: "+expected+" scroll_actions="+scrolled);
    }
    private static AccessibilityNodeInfo buttonIn(AccessibilityNodeInfo node,String expected){
        if(node==null)return null;
        if("android.widget.Button".equals(String.valueOf(node.getClassName()))
                && node.getText()!=null && expected.equalsIgnoreCase(node.getText().toString())) return node;
        for(int i=0;i<node.getChildCount();i++){
            var hit=buttonIn(node.getChild(i),expected);
            if(hit!=null)return hit;
        }
        return null;
    }

    private void setField(String hint,String value) throws Exception {
        AccessibilityNodeInfo field=waitForAttribute(hint,true);
        Bundle args=new Bundle();
        args.putCharSequence(AccessibilityNodeInfo.ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE,value);
        check(field.performAction(AccessibilityNodeInfo.ACTION_SET_TEXT,args),"could not edit: "+hint);
        waitForIdleSync();
    }

    private void selectUnit(String label,String unit) throws Exception {
        AccessibilityNodeInfo spinner=waitForAttribute(label,false);
        check(spinner.performAction(AccessibilityNodeInfo.ACTION_CLICK),"could not open units: "+label);
        click(unit);
        waitForIdleSync();
    }

    private AccessibilityNodeInfo waitForAttribute(String value,boolean hint) throws Exception {
        long until=SystemClock.elapsedRealtime()+5_000;
        do {
            AccessibilityNodeInfo root=getUiAutomation().getRootInActiveWindow();
            AccessibilityNodeInfo found=attribute(root,value,hint);
            if(found!=null&&found.isVisibleToUser())return found;
            if(root!=null){
                AccessibilityNodeInfo scroll=scrollable(root);
                if(scroll!=null)scroll.performAction(AccessibilityNodeInfo.ACTION_SCROLL_FORWARD);
            }
            Thread.sleep(150);
        } while(SystemClock.elapsedRealtime()<until);
        throw new AssertionError("inventory control not found: "+value);
    }

    private static AccessibilityNodeInfo scrollable(AccessibilityNodeInfo node){
        if(node==null)return null;
        if(node.isScrollable())return node;
        for(int i=0;i<node.getChildCount();i++){
            AccessibilityNodeInfo hit=scrollable(node.getChild(i));
            if(hit!=null)return hit;
        }
        return null;
    }

    private static AccessibilityNodeInfo attribute(AccessibilityNodeInfo node,String value,boolean hint){
        if(node==null)return null;
        CharSequence actual=hint?node.getHintText():node.getContentDescription();
        if(actual!=null&&value.contentEquals(actual))return node;
        for(int i=0;i<node.getChildCount();i++){
            AccessibilityNodeInfo hit=attribute(node.getChild(i),value,hint);
            if(hit!=null)return hit;
        }
        return null;
    }

    private void seedSource(Context ctx) throws Exception {
        Class<?> type=ctx.getClassLoader().loadClass("org.luna.autonoma.LocalStore");
        SQLiteOpenHelper live=(SQLiteOpenHelper)type.getConstructor(Context.class).newInstance(ctx);
        try {
            type.getMethod("add",String.class,String.class).invoke(live,"QA source first","QA response");
            type.getMethod("add",String.class,String.class).invoke(live,"QA source second","QA response two");
        } finally { live.close(); }
    }

    private Activity launch(Context ctx) {
        android.accessibilityservice.AccessibilityServiceInfo info=getUiAutomation().getServiceInfo();
        info.flags |= android.accessibilityservice.AccessibilityServiceInfo.FLAG_REPORT_VIEW_IDS;
        getUiAutomation().setServiceInfo(info);
        return startActivitySync(new Intent().setClassName(ctx.getPackageName(),"org.luna.autonoma.MainActivity")
            .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
    }
    private void openSheet() throws Exception {
        click("Opciones");
        click("Preparar copia cifrada local");
        waitForText("La copia quedará solo en este móvil.",false);
    }
    private void clickDialogButton(String id,String expectedLabel) throws Exception {
        long until=SystemClock.elapsedRealtime()+10_000;
        do {
            AccessibilityNodeInfo root=getUiAutomation().getRootInActiveWindow();
            if(root!=null) {
                for(AccessibilityNodeInfo node:root.findAccessibilityNodeInfosByViewId("android:id/"+id)) {
                    CharSequence label=node.getText();
                    check(label!=null&&expectedLabel.equalsIgnoreCase(label.toString()),"unexpected dialog control label: "+label);
                    check(node.isClickable()&&node.performAction(AccessibilityNodeInfo.ACTION_CLICK),
                        "dialog control not clickable: "+id);
                    return;
                }
            }
            Thread.sleep(150);
        } while(SystemClock.elapsedRealtime()<until);
        throw new AssertionError("dialog control not found: "+id);
    }
    private void click(String text) throws Exception {
        AccessibilityNodeInfo node=waitForText(text,true);
        while(node!=null&&!node.isClickable()) node=node.getParent();
        check(node!=null&&node.performAction(AccessibilityNodeInfo.ACTION_CLICK),"control was not clickable: "+text);
    }
    private AccessibilityNodeInfo waitForText(String text,boolean exact) throws Exception {
        long until=SystemClock.elapsedRealtime()+10_000;
        do {
            AccessibilityNodeInfo node=find(text,exact);
            if(node!=null)return node;
            Thread.sleep(150);
        } while(SystemClock.elapsedRealtime()<until);
        throw new AssertionError("visible text not found: "+text);
    }
    private AccessibilityNodeInfo find(String text,boolean exact) {
        AccessibilityNodeInfo root=getUiAutomation().getRootInActiveWindow();
        if(root==null)return null;
        for(AccessibilityNodeInfo node:root.findAccessibilityNodeInfosByText(text)){
            CharSequence actual=node.getText();
            if(actual!=null&&(exact?text.contentEquals(actual):actual.toString().startsWith(text)))return node;
        }
        return null;
    }
    private static Throwable rejected(Method prepare,Context ctx) throws Exception {
        try {
            prepare.invoke(null,ctx);
            throw new AssertionError("damaged database reported success");
        } catch(InvocationTargetException e) {
            if(!(e.getCause() instanceof SQLiteDatabaseCorruptException)) throw e;
            return e.getCause();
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
