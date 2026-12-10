package org.luna.autonoma;

import android.Manifest;
import android.app.Activity;
import android.app.ActivityManager;
import android.app.AlertDialog;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.content.res.ColorStateList;
import android.graphics.Typeface;
import android.graphics.Bitmap;
import android.provider.MediaStore;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.PowerManager;
import android.speech.tts.TextToSpeech;
import android.speech.tts.Voice;
import android.text.InputFilter;
import android.text.InputType;
import android.view.Gravity;
import android.view.View;
import android.view.WindowInsets;
import android.widget.*;
import java.io.*;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.StandardCopyOption;
import java.security.MessageDigest;
import java.util.Arrays;
import java.util.List;
import java.util.Locale;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public final class MainActivity extends Activity {
    private static final int BG=0xff111815, CARD=0xff212c27, USER=0xff26493a, WHITE=0xffedf5f0, DIM=0xffaac2b5, ACCENT=0xffa4efcf;
    private static final int MODEL=10, TXT=11, BACKUP=12, RESTORE=13, MIC=14, PDF=15, IMAGE=16, CAMERA=17;
    private static final String MODEL_FILENAME="Qwen2_0.5B_Instruct.litertlm";
    private static final String MODEL_DOWNLOAD="https://huggingface.co/litert-community/Qwen2-0.5B-Instruct/resolve/6412f2b6afabca3cc299dcac80740dc856ef298d/" + MODEL_FILENAME;
    private static final long QWEN_WEIGHT_BYTES=647377840L;
    private static final byte[] MODEL_HASH=hex("0f01cc004b8eb62b92ba6be85ed05a248ba0d2f78af94c4949b313eccfb4c157");
    private static final ExecutorService WORK=Executors.newSingleThreadExecutor();
    private LinearLayout conversation;
    private ScrollView scroll;
    private TextView status;
    private EditText prompt;
    private Button send, menu, dictationButton, modelSetup;
    private LocalStore store;
    private LocalEngine engine;
    private LunaDictation dictation;
    private TextToSpeech tts;
    private boolean voiceReady, busy;
    private String lastAnswer="";
    private char[] backupPassword;

    @Override public void onCreate(Bundle saved) {
        super.onCreate(saved);
        store=new LocalStore(getApplicationContext());
        engine=new LocalEngine(getApplicationContext());
        LinearLayout root=column();
        root.setBackgroundColor(BG);
        root.setOnApplyWindowInsetsListener((view,insets)->{
            android.graphics.Insets edges=insets.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout() | WindowInsets.Type.ime());
            view.setPadding(edges.left+px(14),edges.top+px(8),edges.right+px(14),edges.bottom+px(8));
            return insets;
        });
        setContentView(root);
        LinearLayout header=new LinearLayout(this);
        header.setGravity(Gravity.CENTER_VERTICAL);
        TextView title=label("LUNA  •  AUTÓNOMA",21,WHITE);
        title.setTypeface(Typeface.DEFAULT,Typeface.BOLD);
        header.addView(title,new LinearLayout.LayoutParams(0,-2,1));
        menu=button("Opciones",this::options);
        header.addView(menu);
        root.addView(header);
        status=label("Privada · Android · Sin conexión",13,DIM);
        status.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
        root.addView(status);
        modelSetup=button("Preparar el modelo (647 MB)",this::showModelSetup);
        modelSetup.setVisibility(modelFile().isFile()?View.GONE:View.VISIBLE);
        root.addView(modelSetup);
        scroll=new ScrollView(this);
        conversation=column();
        scroll.addView(conversation);
        root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
        prompt=new EditText(this);
        prompt.setHint("Escribe a Luna");
        prompt.setTextColor(WHITE);
        prompt.setHintTextColor(DIM);
        prompt.setTextSize(17);
        prompt.setBackground(round(CARD));
        prompt.setPadding(px(12),px(9),px(12),px(9));
        prompt.setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_FLAG_MULTI_LINE|InputType.TYPE_TEXT_FLAG_CAP_SENTENCES);
        prompt.setMaxLines(5);
        prompt.setFilters(new InputFilter[]{new InputFilter.LengthFilter(1600)});
        root.addView(prompt,new LinearLayout.LayoutParams(-1,-2));
        LinearLayout row=new LinearLayout(this);
        dictation=new LunaDictation(this,status::setText,this::appendDraft);
        dictationButton=button("Dictar",this::startDictation);
        addAction(row,dictationButton);
        addAction(row,button("Leer",this::speak));
        addAction(row,button("Adjuntar",this::attachments));
        send=button("Enviar",this::submit);
        addAction(row,send);
        root.addView(row);
        tts=new TextToSpeech(this,result->runOnUiThread(()->voiceReady=result==TextToSpeech.SUCCESS));
        runTask(()->loadHistory("Privada · Android · Sin conexión"));
    }

    private void addAction(LinearLayout row,Button item) {
        row.addView(item,new LinearLayout.LayoutParams(0,-2,1));
    }
    private LinearLayout column() {
        LinearLayout view=new LinearLayout(this);
        view.setOrientation(LinearLayout.VERTICAL);
        return view;
    }
    private TextView label(String s,int size,int tint) {
        TextView view=new TextView(this);
        view.setText(s); view.setTextSize(size); view.setTextColor(tint); return view;
    }
    private GradientDrawable round(int fill) {
        GradientDrawable bg=new GradientDrawable();
        bg.setColor(fill); bg.setCornerRadius(px(16)); return bg;
    }
    private Button button(String text,Runnable action) {
        Button b=new Button(this);
        b.setText(text); b.setAllCaps(false); b.setTextColor(ACCENT);
        b.setBackgroundTintList(ColorStateList.valueOf(CARD));
        b.setMinWidth(0); b.setOnClickListener(v->action.run()); return b;
    }
    private int px(float dp){return Math.round(dp*getResources().getDisplayMetrics().density);}

    private void bubble(String body,boolean user) {
        TextView t=label(body,17,WHITE);
        t.setTextIsSelectable(true);
        t.setPadding(px(13),px(9),px(13),px(9));
        t.setBackground(round(user?USER:CARD));
        LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(-2,-2);
        p.gravity=user?Gravity.END:Gravity.START;
        p.setMargins(user?px(35):0,px(6),user?0:px(35),px(3));
        conversation.addView(t,p);
    }

    private void loadHistory(String detail) {
        List<LocalStore.Turn> turns=store.recent(40);
        runOnUiThread(()->{
            if(isDestroyed()) return;
            conversation.removeAllViews();
            if(turns.isEmpty()) bubble("Hola. Soy Luna. El historial de esta app se guarda solo en tu móvil.",false);
            for(LocalStore.Turn t:turns){bubble(t.prompt,true); bubble(t.reply,false); lastAnswer=t.reply;}
            status.setText(detail);
            scroll.post(()->scroll.fullScroll(View.FOCUS_DOWN));
        });
    }

    private interface Job { void run() throws Exception; }
    private void runTask(Job work) {
        if(busy) return;
        busy=true;
        send.setEnabled(false); menu.setEnabled(false); dictationButton.setEnabled(false); modelSetup.setEnabled(false);
        WORK.execute(()->{
            try { work.run(); }
            catch(Exception|LinkageError failure) {
                String safe=failure instanceof LocalProblem ? failure.getMessage() :
                    "No se completó la operación. Revisa el archivo, el modelo o los recursos del teléfono.";
                runOnUiThread(()->{if(!isDestroyed()){status.setText(safe);}});
            } finally {runOnUiThread(()->{
                if(!isDestroyed()){busy=false; send.setEnabled(true); menu.setEnabled(true); dictationButton.setEnabled(true); modelSetup.setEnabled(true);}
            });}
        });
    }
    private static final class LocalProblem extends IOException {
        LocalProblem(String message){super(message);}
    }

    private void submit() {
        if(busy) return;
        String text=prompt.getText().toString().strip();
        if(text.isEmpty()) return;
        dictation.stop();
        status.setText("Procesando en el móvil…");
        runTask(()->{
            String reply=LocalTools.route(text);
            if(reply==null){
                File model=modelFile();
                if(!model.isFile()) throw new LocalProblem("Pulsa «Preparar el modelo» para descargarlo e importar el archivo.");
                checkBudget(model);
                List<LocalStore.Turn> recent=store.recent(2);
                StringBuilder context=new StringBuilder("Responde en el idioma de la persona. Si no sabes algo, dilo. No inventes búsquedas ni acciones.\n");
                for(LocalStore.Turn t:recent){
                    context.append("Anterior usuario: ").append(tail(t.prompt,110)).append('\n');
                    context.append("Anterior Luna: ").append(tail(t.reply,140)).append('\n');
                }
                context.append("Pregunta actual: ").append(text);
                reply=engine.generate(model,context.toString());
                if(reply==null||reply.isBlank()) throw new LocalProblem("El modelo no devolvió texto. Conservé tu borrador.");
            }
            store.add(text,reply);
            runOnUiThread(()->{if(!isDestroyed()&&prompt.getText().toString().strip().equals(text))prompt.setText("");});
            loadHistory("Guardado en este móvil");
        });
    }
    private static String tail(String s,int limit) {
        int count=s.codePointCount(0,s.length());
        return count<=limit?s:s.substring(s.offsetByCodePoints(0,count-limit));
    }
    private File modelFile(){return new File(getFilesDir(),"qwen2-05b.litertlm");}
    private ActivityManager.MemoryInfo memory(){
        ActivityManager.MemoryInfo info=new ActivityManager.MemoryInfo();
        getSystemService(ActivityManager.class).getMemoryInfo(info);
        return info;
    }
    private void checkBudget(File model) throws LocalProblem {
        ActivityManager.MemoryInfo m=memory();
        long needed=LocalEngine.minimumFreeBytes(model.length(),m.threshold);
        if(m.lowMemory||m.availMem<needed)
            throw new LocalProblem("Para abrir el modelo hacen falta " + asMiB(needed) +
                " MiB libres. Android informa " + (m.availMem/1048576) + " MiB.");

        PowerManager p=getSystemService(PowerManager.class);
        if(p.getCurrentThermalStatus()>=PowerManager.THERMAL_STATUS_SEVERE)
            throw new LocalProblem("El móvil está demasiado caliente. Espera a que se enfríe.");
        android.os.BatteryManager battery=getSystemService(android.os.BatteryManager.class);
        int level=battery.getIntProperty(android.os.BatteryManager.BATTERY_PROPERTY_CAPACITY);
        if(level>=0&&level<=8&&!battery.isCharging())
            throw new LocalProblem("Batería muy baja. Carga el móvil antes de iniciar el modelo.");
    }

    private static long asMiB(long bytes) { return (bytes+1048575L)/1048576L; }
    private void options() {
        CharSequence[] actions={"Modelos", "Aplicaciones y herramientas", "Diagnóstico", "Exportar copia cifrada", "Restaurar copia cifrada"};
        new AlertDialog.Builder(this).setTitle("Luna").setItems(actions,(dlg,which)->{
            if(which==0) showModelSetup();
            if(which==1) new AlertDialog.Builder(this).setTitle("Aplicaciones y herramientas")
                .setMessage(LocalTools.summary()+"\n\nNo hay servicios externos conectados ni permisos de red en esta versión.")
                .setPositiveButton("Cerrar",null).show();
            if(which==2){
                ActivityManager.MemoryInfo m=memory();
                int temp=getSystemService(PowerManager.class).getCurrentThermalStatus();
                new AlertDialog.Builder(this).setTitle("Diagnóstico local")
                    .setMessage("Android "+Build.VERSION.RELEASE+" · "+String.join(", ",Build.SUPPORTED_ABIS)+"\nRAM física visible: "+
                        (m.totalMem/1048576)+" MiB\nRAM disponible: "+(m.availMem/1048576)+" MiB\nEstado térmico: "+temp+
                        "\nRAM libre mínima para Qwen: "+asMiB(LocalEngine.minimumFreeBytes(QWEN_WEIGHT_BYTES,m.threshold))+
                        " MiB\nModelo: "+(modelFile().isFile()?"importado":"sin importar")+"\nNo se han consultado servicios remotos.")
                    .setPositiveButton("Cerrar",null).show();
            }
            if(which==3) askPassword(BACKUP);
            if(which==4) askPassword(RESTORE);
        }).show();
    }

    private void showModelSetup() {
        if(busy) return;
        boolean installed=modelFile().isFile();
        AlertDialog.Builder dialog=new AlertDialog.Builder(this).setTitle("Modelo local")
            .setMessage(installed ? "Qwen2 0.5B está importado. Puedes chatear sin Internet." :
                "1. Descarga una sola vez (647 MB; mejor por Wi-Fi).\n" +
                "2. Vuelve a Luna, pulsa Importar y elige en Descargas:\n" + MODEL_FILENAME +
                "\n\nLos archivos GGUF no son compatibles. No hay que reinstalar la app.")
            .setNeutralButton("Cerrar",null)
            .setPositiveButton("Importar",(d,w)->pick(MODEL,"*/*",false));
        if(!installed)dialog.setNegativeButton("Descargar",(d,w)->openModelDownload());
        dialog.show();
    }

    private void openModelDownload() {
        // User-tapped external download only; Luna never obtains network permission.
        Intent open=new Intent(Intent.ACTION_VIEW,Uri.parse(MODEL_DOWNLOAD)).addCategory(Intent.CATEGORY_BROWSABLE);
        try {
            startActivity(open);
        } catch(android.content.ActivityNotFoundException | SecurityException e) {
            status.setText("Android no encontró una aplicación para abrir la descarga.");
        }
    }

    private void pick(int request,String type,boolean create) {
        if(busy) return;
        Intent intent=new Intent(create?Intent.ACTION_CREATE_DOCUMENT:Intent.ACTION_OPEN_DOCUMENT)
            .addCategory(Intent.CATEGORY_OPENABLE).setType(type).putExtra(Intent.EXTRA_LOCAL_ONLY,true);
        if(create) intent.putExtra(Intent.EXTRA_TITLE,"luna-historial-cifrado.luna");
        try {startActivityForResult(intent,request);}
        catch(android.content.ActivityNotFoundException e){clearPassword();status.setText("Android no tiene selector de archivos disponible.");}
    }
    private void askPassword(int operation) {
        EditText password=new EditText(this);
        password.setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_PASSWORD);
        password.setFilters(new InputFilter[]{new InputFilter.LengthFilter(256)});
        new AlertDialog.Builder(this).setTitle(operation==BACKUP?"Cifrar copia":"Restaurar sin borrar datos")
            .setMessage("Usa una contraseña de al menos 10 caracteres. Luna no la guardará.")
            .setView(password).setNegativeButton("Cancelar",null).setPositiveButton("Continuar",(dlg,which)->{
                if(password.length()<10){status.setText("La contraseña es demasiado corta.");return;}
                clearPassword();
                backupPassword=new char[password.length()];
                password.getText().getChars(0,password.length(),backupPassword,0);
                password.setText("");
                pick(operation,"application/octet-stream",operation==BACKUP);
            }).show();
    }
    private void clearPassword(){if(backupPassword!=null){Arrays.fill(backupPassword,'\0');backupPassword=null;}}

    private void attachments() {
        if(busy) return;
        dictation.stop();
        new AlertDialog.Builder(this).setTitle("Añadir texto al borrador")
            .setItems(new String[]{"Archivo TXT", "PDF con texto", "Leer texto de una imagen", "Leer texto con la cámara"},
                (dlg,which)->{
                    if(which==0) pick(TXT,"text/plain",false);
                    if(which==1) new AlertDialog.Builder(this).setTitle("Abrir PDF local")
                        .setMessage("Solo elige un PDF de confianza. Luna leerá el texto de las primeras páginas, no páginas escaneadas.")
                        .setNegativeButton("Cancelar",null)
                        .setPositiveButton("Elegir PDF",(d,w)->pick(PDF,"application/pdf",false)).show();
                    if(which==2) pick(IMAGE,"image/*",false);
                    if(which==3){
                        try {startActivityForResult(new Intent(MediaStore.ACTION_IMAGE_CAPTURE),CAMERA);}
                        catch(android.content.ActivityNotFoundException e){status.setText("No hay cámara disponible.");}
                    }
                }).show();
    }

    private void showMedia(LocalMedia.ReadResult result) {
        runOnUiThread(()->{
            if(isDestroyed()) return;
            if(result.text.isBlank()){status.setText("No se encontró texto legible. Conservé el borrador.");return;}
            String draft=prompt.getText().toString();
            int capacity=1600-(draft.isBlank()?0:draft.length()+2);
            if(capacity<=0){status.setText("No hay espacio en el borrador. Conservé el texto actual.");return;}
            int end=Math.min(capacity,result.text.length());
            if(end<result.text.length()&&Character.isHighSurrogate(result.text.charAt(end-1)))end--;
            if(end<=0){status.setText("No hay espacio para adjuntar texto.");return;}
            appendDraft(result.text.substring(0,end));
            if(result.clipped||end<result.text.length())status.setText("Añadí solo un fragmento. Revísalo antes de enviar.");
        });
    }

    @Override protected void onActivityResult(int request,int result,Intent data) {
        super.onActivityResult(request,result,data);
        if(request==CAMERA){
            if(result==RESULT_OK&&data!=null&&!busy&&data.getExtras()!=null){
                Bitmap photo=data.getExtras().getParcelable("data",Bitmap.class);
                if(photo==null){status.setText("La cámara no devolvió una imagen.");return;}
                status.setText("Leyendo texto de la foto en el móvil…");
                runTask(()->{try{showMedia(LocalMedia.readBitmap(photo));}finally{photo.recycle();}});
            }
            return;
        }
        if(result!=RESULT_OK||data==null||data.getData()==null||busy){clearPassword();return;}
        Uri uri=data.getData();
        if(!"content".equals(uri.getScheme())){clearPassword();return;}
        char[] password=backupPassword; backupPassword=null;
        if(request==MODEL) {status.setText("Verificando y copiando el modelo…");runTask(()->importModel(uri));}
        else if(request==PDF||request==IMAGE) {
            status.setText("Leyendo texto en el móvil…");
            runTask(()->showMedia(request==PDF?LocalMedia.readPdf(getApplicationContext(),uri):
                                                   LocalMedia.readImage(getApplicationContext(),uri)));
        }
        else if(request==TXT) runTask(()->{
            byte[] dataBytes;
            try(InputStream in=getContentResolver().openInputStream(uri)){
                if(in==null)throw new IOException();
                dataBytes=new byte[6001];
                int used=0,n;
                while(used<dataBytes.length && (n=in.read(dataBytes,used,dataBytes.length-used))>0)used+=n;
                if(used>6000)throw new LocalProblem("El documento es demasiado largo.");
                dataBytes=Arrays.copyOf(dataBytes,used);
            }
            String document=StandardCharsets.UTF_8.newDecoder().decode(ByteBuffer.wrap(dataBytes)).toString().strip();
            if(document.isBlank()||document.indexOf('\0')>=0)throw new LocalProblem("El archivo no es texto UTF-8 breve.");
            runOnUiThread(()->{if(!isDestroyed())appendDraft(document);});
        });
        else if((request==BACKUP||request==RESTORE)&&password!=null) runTask(()->{
            try {
                if(request==BACKUP) {
                    try(OutputStream out=getContentResolver().openOutputStream(uri,"wt")){
                        if(out==null)throw new IOException();
                        store.exportEncrypted(out,password);
                    }
                    runOnUiThread(()->{if(!isDestroyed())status.setText("Copia cifrada guardada.");});
                } else {
                    try(InputStream in=getContentResolver().openInputStream(uri)){
                        if(in==null)throw new IOException();
                        store.restoreEncrypted(in,password);
                    }
                    loadHistory("Copia autenticada y combinada con el historial local");
                }
            } finally {Arrays.fill(password,'\0');}
        });
        else if(password!=null) Arrays.fill(password,'\0');
    }

    private void importModel(Uri uri)throws Exception {
        if(getFilesDir().getUsableSpace()<QWEN_WEIGHT_BYTES+128L*1024*1024)
            throw new LocalProblem("No hay espacio suficiente para copiar el modelo sin tocar el anterior.");
        File candidate=File.createTempFile("luna-model-",".partial",getFilesDir());
        try {
            MessageDigest digest=MessageDigest.getInstance("SHA-256");
            long count=0;
            InputStream selected=getContentResolver().openInputStream(uri);
            if(selected==null) throw new LocalProblem("No se pudo abrir el archivo de Descargas.");
            try(BufferedInputStream in=new BufferedInputStream(selected);
                FileOutputStream out=new FileOutputStream(candidate)){
                in.mark(4);
                byte[] header=in.readNBytes(4);
                if(Arrays.equals(header,new byte[]{'G','G','U','F'}))
                    throw new LocalProblem("Este archivo es GGUF y no es compatible. Elige " + MODEL_FILENAME + ".");
                in.reset();
                byte[] buffer=new byte[128*1024]; int n;
                while((n=in.read(buffer))!=-1) {
                    if(Thread.currentThread().isInterrupted()) throw new InterruptedIOException();
                    count+=n;
                    if(count>QWEN_WEIGHT_BYTES)throw new LocalProblem("Este archivo no coincide con " + MODEL_FILENAME + ".");
                    digest.update(buffer,0,n); out.write(buffer,0,n);
                }
                if(count<QWEN_WEIGHT_BYTES)
                    throw new LocalProblem("La descarga no está completa o elegiste otro archivo. Busca " + MODEL_FILENAME + ".");
                if(!MessageDigest.isEqual(digest.digest(),MODEL_HASH))
                    throw new LocalProblem("El archivo no coincide con el modelo oficial. Conservé el modelo anterior.");
                out.getFD().sync();
            }
            Files.move(candidate.toPath(),modelFile().toPath(),StandardCopyOption.ATOMIC_MOVE,StandardCopyOption.REPLACE_EXISTING);
            runOnUiThread(()->{if(!isDestroyed()){
                modelSetup.setVisibility(View.GONE);
                status.setText("Modelo verificado y guardado. Ya puedes iniciar una conversación.");
            }});
        } finally { Files.deleteIfExists(candidate.toPath()); }
    }
    private static byte[] hex(String s){
        byte[] out=new byte[s.length()/2];
        for(int i=0;i<out.length;i++)out[i]=(byte)Integer.parseInt(s.substring(i*2,i*2+2),16);
        return out;
    }
    private void appendDraft(String text) {
        String draft=prompt.getText().toString();
        String full=draft.isBlank()?text:draft+"\n\n"+text;
        if(full.length()>1600){status.setText("No cabe en el borrador. Conservé el texto actual.");return;}
        prompt.setText(full); prompt.setSelection(full.length());
        status.setText("Añadido al borrador. Revísalo antes de enviar.");
    }
    private void startDictation(){
        if(dictation.active()){dictation.stop();status.setText("Dictado cancelado.");return;}
        if(!dictation.available()){status.setText("Android no ofrece dictado local en este dispositivo.");return;}
        if(checkSelfPermission(Manifest.permission.RECORD_AUDIO)!=PackageManager.PERMISSION_GRANTED){
            requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO},MIC); return;
        }
        if(tts!=null)tts.stop();
        dictation.start();
    }
    @Override public void onRequestPermissionsResult(int code,String[] requested,int[] grants){
        super.onRequestPermissionsResult(code,requested,grants);
        if(code==MIC) status.setText(grants.length>0&&grants[0]==PackageManager.PERMISSION_GRANTED?
            "Micrófono habilitado. Pulsa Dictar para empezar.":"No se activó el micrófono.");
    }
    private void speak(){
        if(lastAnswer.isBlank()||!voiceReady||tts==null){status.setText("Aún no hay respuesta o voz disponible.");return;}
        for(Voice voice:tts.getVoices()==null?java.util.Collections.<Voice>emptySet():tts.getVoices()){
            if(!voice.isNetworkConnectionRequired()&&voice.getLocale().getLanguage().equals("es")&&
                (voice.getFeatures()==null||!voice.getFeatures().contains(TextToSpeech.Engine.KEY_FEATURE_NOT_INSTALLED)) &&
                tts.setVoice(voice)==TextToSpeech.SUCCESS){
                String fragment=tail(lastAnswer,Math.min(3900,TextToSpeech.getMaxSpeechInputLength()/2));
                if(tts.speak(fragment,TextToSpeech.QUEUE_FLUSH,null,"luna-local")!=TextToSpeech.SUCCESS)
                    status.setText("Android no pudo iniciar la voz.");
                return;
            }
        }
        status.setText("No hay una voz española instalada sin Internet.");
    }
    @Override protected void onSaveInstanceState(Bundle out){
        // No escribir borradores privados en el estado de actividad del sistema.
        super.onSaveInstanceState(out);
    }
    @Override protected void onStop(){dictation.stop();if(tts!=null)tts.stop();super.onStop();}
    @Override protected void onDestroy(){
        clearPassword();
        if(tts!=null)tts.shutdown();
        WORK.execute(()->{engine.close();store.close();});
        super.onDestroy();
    }
}
