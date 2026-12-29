package org.luna.autonoma;

import android.Manifest;
import android.app.Activity;
import android.app.ActivityManager;
import android.app.AlertDialog;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.content.res.ColorStateList;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.PowerManager;
import android.speech.tts.TextToSpeech;
import android.speech.tts.UtteranceProgressListener;
import android.speech.tts.Voice;
import android.text.InputFilter;
import android.text.InputType;
import android.view.Gravity;
import android.view.View;
import android.view.WindowInsets;
import android.widget.*;
import java.io.*;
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
    private static final int MODEL=10, TXT=11, BACKUP=12, RESTORE=13, MIC=14, PDF=15, IMAGE=16, CAMERA=17, VIEW_TXT=18, VIEW_PDF=19, VIEW_IMAGE=20, VIEW_DOCX=21;
    private static final String CAMERA_PENDING="camera_pending_file";
    private static final String RESTORE_PROMPT_INTERRUPTED="restore_prompt_interrupted";
    private CameraOutput pendingCamera;
    private static final String MODEL_FILENAME="Qwen2_0.5B_Instruct.litertlm";
    private static final long QWEN_WEIGHT_BYTES=647377840L;
    private static final byte[] MODEL_HASH=hex("0f01cc004b8eb62b92ba6be85ed05a248ba0d2f78af94c4949b313eccfb4c157");
    private static final ExecutorService WORK=Executors.newSingleThreadExecutor();
    private static final ExecutorService MODEL_WORK=Executors.newSingleThreadExecutor();
    private static final String CONNECTIONS_PREF="luna_connections_v1";
    private static final String FREE_OPT_IN="allow_openrouter_free";
    // A user checkbox alone cannot prove absence of organization-level paid plugins or BYOK.
    private static final boolean FREE_ACCOUNT_POLICY_VERIFIED=false;
    private final Handler modelUi=new Handler(Looper.getMainLooper());
    private boolean modelForeground, modelPollRunning, verificationPaused, draftHasAttachment;
    private final Runnable modelTick=this::refreshDownload;
    private ModelDownloads downloads;
    private ModelDownloads.State downloadState;
    private CredentialVault vault;
    private LinearLayout conversation;
    private ScrollView scroll;
    private TextView status;
    private EditText prompt;
    private Button send, menu, dictationButton, modelSetup, stopInference;
    private InferenceStop submitStop;
    private LocalStore store;
    private SubmittedDraft submittedDraft;
    private Button draftRecovery;
    private LocalEngine engine;
    private LunaDictation dictation;
    private TextToSpeech tts;
    private boolean voiceReady, busy, bundledModel;
    private final Handler voiceUi=new Handler(Looper.getMainLooper());
    private final LunaPlayback playback=new LunaPlayback();
    private Runnable voiceDeadline;
    private String lastAnswer="";
    private static final String BACKUP_INTERRUPTED="backup_interrupted";
    private static final String BACKUP_RETRY="Exportación interrumpida. Vuelve a iniciar la copia.";
    private LocalStore.PreparedBackup pendingBackup;
    private Uri pendingBackupFile;
    private boolean backupPickerOpen;
    private AlertDialog archivePasswordDialog;
    private AlertDialog restorePasswordDialog;
    private AlertDialog localReadPreview;
    private AlertDialog localLineCheck;
    private long localPreviewGeneration;
    private Uri pendingRestoreFile;
    private boolean restoreForeground;

    @Override public void onCreate(Bundle saved) {
        super.onCreate(saved);
        if(saved!=null) pendingCamera=CameraOutput.restore(this,saved.getString(CAMERA_PENDING));
        store=new LocalStore(getApplicationContext());
        submittedDraft=new SubmittedDraft(getApplicationContext());
        engine=new LocalEngine(getApplicationContext());
        bundledModel=engine.hasBundledModel();
        downloads=new ModelDownloads(getApplicationContext());
        vault=new CredentialVault(getApplicationContext());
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
        status=label(initialStatus(),13,DIM);
        status.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
        root.addView(status);
        draftRecovery=button("Recuperación de borrador",this::confirmDraftIsolation);
        draftRecovery.setVisibility(View.GONE);
        root.addView(draftRecovery);
        modelSetup=button(expectsBundledModel()&&!bundledModel?"Modelo incluido no disponible":"Descargar modelo local (647 MB)",this::showModelSetup);
        modelSetup.setVisibility(bundledModel||(!expectsBundledModel()&&modelFile().isFile())?View.GONE:View.VISIBLE);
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
        prompt.setSaveEnabled(false);
        prompt.setFilters(new InputFilter[]{new InputFilter.LengthFilter(SubmittedDraft.MAX_CHARS)});
        root.addView(prompt,new LinearLayout.LayoutParams(-1,-2));
        LinearLayout row=new LinearLayout(this);
        dictation=new LunaDictation(this,status::setText,this::appendPrivateDraft);
        dictationButton=button("Dictar",this::startDictation);
        addAction(row,dictationButton);
        addAction(row,button("Leer",this::speak));
        addAction(row,button("Adjuntar",this::attachments));
        send=button("Enviar",this::submit);
        addAction(row,send);
        root.addView(row);
        stopInference=button("Detener respuesta local",this::stopCurrentInference);
        stopInference.setVisibility(View.GONE);
        root.addView(stopInference,new LinearLayout.LayoutParams(-1,-2));
        tts=new TextToSpeech(this,result->voiceUi.post(()->{
            if(!isDestroyed()&&tts!=null&&result==TextToSpeech.SUCCESS){
                voiceReady=tts.setOnUtteranceProgressListener(voiceListener())==TextToSpeech.SUCCESS;
            }
        }));
        boolean interrupted=saved!=null&&saved.getBoolean(RESTORE_PROMPT_INTERRUPTED);
        boolean exportInterrupted=saved!=null&&saved.getBoolean(BACKUP_INTERRUPTED);
        prompt.setEnabled(false);
        runTask(()->{
            try {
                loadHistory(interrupted ?
                    "Restauración interrumpida. Vuelve a elegir la copia. Luna no guardó la contraseña." :
                    exportInterrupted ? BACKUP_RETRY : initialStatus());
                restoreSubmittedDraft();
            } finally {
                runOnUiThread(()->{if(!isDestroyed())prompt.setEnabled(true);});
            }
        });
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
        List<LocalStore.Turn> turns=store.recent(LocalStore.VISIBLE_HISTORY_TURNS);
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
    private void runTask(Job work) {runTask(work,null);}

    private void runTask(Job work,Runnable afterSuccess) {
        if(busy) return;
        busy=true;
        send.setEnabled(false); menu.setEnabled(false); dictationButton.setEnabled(false); modelSetup.setEnabled(false);
        WORK.execute(()->{
            boolean succeeded=false;
            try { work.run(); succeeded=true; }
            catch(Exception|LinkageError failure) {
                String safe=failure instanceof InferenceStop.Stopped ?
                    "Respuesta local detenida. El borrador sigue aquí." :
                    failure instanceof android.database.sqlite.SQLiteDatabaseCorruptException ?
                    "Historial dañado. Luna no lo borró." :
                    failure instanceof LocalProblem ? failure.getMessage() :
                    "No se completó la operación. Revisa el archivo, el modelo o los recursos del teléfono.";
                runOnUiThread(()->{if(!isDestroyed()){status.setText(safe);}});
            } finally {
                boolean finished=succeeded;
                runOnUiThread(()->{
                    if(!isDestroyed()){
                        submitStop=null;stopInference.setVisibility(View.GONE);
                        busy=false;send.setEnabled(true);menu.setEnabled(true);
                        dictationButton.setEnabled(true);modelSetup.setEnabled(true);
                        if(finished&&afterSuccess!=null)afterSuccess.run();
                        showPendingRestore();
                        advanceBackup();
                    }
                });
            }
        });
    }
    private static final class LocalProblem extends IOException {
        LocalProblem(String message){super(message);}
    }

    private static boolean expectsBundledModel(){return BuildConfig.LUNA_COGNITIVE;}
    private static final String BUNDLE_UNAVAILABLE="El modelo incluido no está disponible o no es compatible. Luna no usará otro modelo automáticamente.";

    private String initialStatus() {
        return bundledModel ? "Modelo incluido · sin Internet" : expectsBundledModel()? BUNDLE_UNAVAILABLE : "Privada · Android · Sin conexión";
    }

    private void showInferenceStage(LocalEngine.Stage stage) {
        runOnUiThread(()->{
            if(!isDestroyed()&&busy) status.setText(switch(stage){
                case OPENING -> "Preparando el modelo local…";
                case GENERATING -> "Generando con el modelo local…";
                case CLOSING -> "Liberando el modelo local…";
            });
        });
    }

    private void showStoppableStage(InferenceStop stop,LocalEngine.Stage stage) {
        stop.check();
        runOnUiThread(()->{
            if(isDestroyed()||submitStop!=stop||!busy||!stop.pending())return;
            stopInference.setEnabled(true);
            stopInference.setVisibility(View.VISIBLE);
            status.setText(switch(stage){
                case OPENING -> "Preparando el modelo local…";
                case GENERATING -> "Generando con el modelo local…";
                case CLOSING -> "Liberando el modelo local…";
            });
        });
    }

    private void stopCurrentInference() {
        InferenceStop stop=submitStop;
        if(stop==null||!stop.request())return;
        // Only the bundled native path is cancellable here. cancel() uses its
        // existing JNI atomic flag; no network or LiteRT invocation is introduced.
        engine.cancel();
        stopInference.setEnabled(false);
        status.setText("Deteniendo la respuesta local…");
    }

    private void restoreSubmittedDraft() throws LocalProblem {
        final SubmittedDraft.Entry draft;
        try { draft=submittedDraft.read(); }
        catch(IOException|java.security.GeneralSecurityException failure){
            showDraftRecovery();
            throw new LocalProblem("No se pudo leer el borrador protegido. Luna no lo sobrescribió.");
        }
        if(draft==null||store.containsTurn(draft.id.toString()))return;
        runOnUiThread(()->{
            if(isDestroyed())return;
            prompt.setText(draft.text);
            prompt.setSelection(draft.text.length());
            draftHasAttachment=draft.attachment;
            status.setText("Recuperé el borrador enviado. Revísalo antes de volver a enviarlo.");
        });
    }

    private void showDraftRecovery() {
        runOnUiThread(()->{if(!isDestroyed())draftRecovery.setVisibility(View.VISIBLE);});
    }

    private void confirmDraftIsolation() {
        if(busy)return;
        new AlertDialog.Builder(this).setTitle("Borrador protegido ilegible")
            .setMessage("Puedes conservar el archivo aparte y volver a conversar. Esto no recupera su texto ni cambia tus chats.")
            .setNegativeButton("Cancelar",null)
            .setPositiveButton("Conservar aparte",(dialog,which)->runTask(()->{
                final boolean setAside;
                try { setAside=submittedDraft.isolateInvalid(); }
                catch(IOException|java.security.GeneralSecurityException failure){
                    throw new LocalProblem("No se pudo apartar el borrador. Luna no borró ningún archivo.");
                }
                if(!setAside)throw new LocalProblem("No se confirmó daño en el borrador. Luna no lo movió.");
                runOnUiThread(()->{
                    if(isDestroyed())return;
                    draftRecovery.setVisibility(View.GONE);
                    status.setText("Conservé el archivo aparte. Puedes volver a enviar.");
                });
            })).show();
    }

    private void submit() {
        if(busy) return;
        final String rawText=prompt.getText().toString();
        final String text=rawText.strip();
        if(text.isEmpty()) return;
        dictation.stop();
        status.setText("Procesando en el móvil…");
        final boolean containsAttachment=draftHasAttachment;
        final InferenceStop stop=bundledModel?new InferenceStop():null;
        final InferenceResourcePolicy.TurnBudget turn=bundledModel?
            new InferenceResourcePolicy.TurnBudget(android.os.SystemClock::elapsedRealtime):null;
        submitStop=stop;
        final boolean allowExternal=!expectsBundledModel()&&!bundledModel&&FREE_ACCOUNT_POLICY_VERIFIED&&!containsAttachment&&pref().getBoolean(FREE_OPT_IN,false)
            && vault.has("openrouter");
        runTask(()->{
            final SubmittedDraft.Entry draft;
            String previousLocalInput=null;
            String[] verifiedOrdinalPrior=null;
            try {
                String earlyCapability=CapabilityDialogue.intent(rawText);
                if((LunaContext.ordinalContextIntent(rawText)||LunaContext.shortSocialContinuation(rawText)
                        ||LocalTools.doubleIntent(rawText)
                        ||"seleccion".equals(earlyCapability)||"alternativa".equals(earlyCapability))
                        &&!containsAttachment&&LiteralEvidence.eligible(rawText)){
                    SubmittedDraft.Entry previous=submittedDraft.read();
                    if(previous!=null&&!previous.attachment)
                        verifiedOrdinalPrior=store.acknowledgedOrdinalPrior(previous.id.toString(),previous.text.strip());
                }
                if((SpeedConversion.distanceIntent(text)||BudgetDialogue.intent(text)!=null)&&!containsAttachment&&LiteralEvidence.eligible(text)){
                    SubmittedDraft.Entry previous=submittedDraft.read();
                    if(previous!=null&&!previous.attachment){
              List<LocalStore.Turn> last=store.recent(1);
              if(last.size()==1&&last.get(0).uid.equals(previous.id.toString())
                      &&last.get(0).prompt.equals(previous.text.strip())
                      &&LiteralEvidence.eligible(previous.text.strip()))
                  previousLocalInput=previous.text.strip();
                    }
                }
                draft=submittedDraft.save(rawText,containsAttachment);
            }
            catch(IOException|java.security.GeneralSecurityException failure){
                showDraftRecovery();
                throw new LocalProblem("No se pudo proteger el borrador. Luna no inició la respuesta.");
            }
            File model=modelFile();
            List<String[]> recent=store.recentContext();
            // The embedded route is local-only, including first run. A local failure
            // never sends the prompt, attachments or conversation history to another route.
            LunaBrain.Answerer local=null;
            if(bundledModel) {
                local=input->{
                    stop.check();
                    turn.check();
                    checkBattery();
                    return engine.generateBundled(input,turn,stage->showStoppableStage(stop,stage));
                };
            } else if(!expectsBundledModel()&&model.isFile()) {
                local=input->{
                    checkBudget(model);
                    return engine.generate(model,input,this::showInferenceStage);
                };
            }
            LunaBrain.Answerer external=allowExternal?(input)->{
                String secret=vault.get("openrouter");
                if(secret==null)throw new LocalProblem("Conecta una clave de OpenRouter en Aplicaciones y herramientas.");
                return HybridProviders.respond(HybridProviders.OPENROUTER_FREE,secret,input,FREE_ACCOUNT_POLICY_VERIFIED);
            }:null;
            android.content.SharedPreferences profile=getSharedPreferences("luna_profile_v1",MODE_PRIVATE);
            String legacy=profile.getString("display_name",null);
            LocalStore.ProfileName identity;
            try{identity=store.profileName(legacy);}
            catch(IllegalStateException bad){throw new LocalProblem("No pude comprobar el nombre guardado. Conservé el borrador y el historial.");}
            String known=identity.name();
            // Stored history has no attachment provenance. Learn only from the current typed draft.
            String introduced=LunaContext.introducedNameFromDraft(text,containsAttachment);
            String simple=LunaContext.profileReplyFromDraft(text,known,introduced,containsAttachment);
            if(identity.legacyConflict()&&introduced==null&&simple!=null)
                simple="El perfil antiguo y el nuevo no coinciden. No elegí un nombre. Escribe «Me llamo …» para confirmarlo.";
            String topic=LiteralEvidence.topic(text);
            String status=LiteralEvidence.statusQuestion(text);
            ExplicitMemory.Intent memory=ExplicitMemory.detect(text);
            Boolean actorNote=ActorEvidence.teaching(text);
            boolean scopeNote=HistoricalScope.note(text);
            ActorEvidence.Intent actorQuery=ActorEvidence.query(text);
            String actorSelf=ActorEvidence.selfQuestion(text);
            boolean actorSelfAmbiguous=ActorEvidence.selfAmbiguous(text);
            String capabilityDialogue=CapabilityDialogue.intent(text);
            BudgetDialogue.Intent budgetDialogue=BudgetDialogue.intent(text);
            boolean budgetEvidence=true;
            DeviceStatus.Kind deviceHealth=DeviceStatus.intent(text);
            String speedResult=SpeedConversion.route(text);
            boolean speedDistance=SpeedConversion.distanceIntent(text);
            boolean memorySource=false;
            String literal=null;
            if(speedDistance){
            literal=containsAttachment||!LiteralEvidence.eligible(text)
                ?"No hice el cálculo. Escribe la pregunta directamente, sin adjuntos ni dictado."
                :SpeedConversion.distance(text,previousLocalInput);
        }else if(speedResult!=null){
                literal=containsAttachment||!LiteralEvidence.eligible(text)
                    ?"No hice la conversión. Escribe la pregunta directamente, sin adjuntos ni dictado."
                    :speedResult;
            }else if(deviceHealth!=null){
                literal=containsAttachment||!LiteralEvidence.eligible(text)
                    ?"No consulté el estado del móvil. Escribe la pregunta directamente, sin adjuntos ni dictado."
                    :DeviceStatus.read(getApplicationContext(),deviceHealth);
            }else if(actorNote!=null){
                if((!actorNote&&!scopeNote)||containsAttachment||!LiteralEvidence.eligible(text))
                    literal="No anoté la acción: necesito un relato directo, inequívoco y sin datos sensibles. Para otros recuerdos puedes escribir «Recuerda que …».";
                else literal=scopeNote?"Anoté tu texto como registro histórico de alcance. No cambia permisos vigentes ni ejecuta ninguna acción.":"Anoté tu mensaje en el historial local para poder consultar quién realizó esa acción. Es tu relato, no una comprobación de que ocurrió.";
            }else if(memory!=null){
                if(containsAttachment || !LiteralEvidence.eligible(text))
                    literal="No anoté ni consulté ese dato: necesito un texto directo sin adjuntos, citas ni datos sensibles.";
                else {
                    try {
                        ExplicitMemory.Result result=ExplicitMemory.answerForNewSubmission(memory,store.acceptedExplicitSubmissions(),known);
                        literal=result.reply();memorySource=result.directSource();
                    }catch(IllegalStateException issue){literal="No pude comprobar la procedencia local. Conservé el historial.";}
                }
            }else if(topic!=null||status!=null){
                if(containsAttachment || !LiteralEvidence.eligible(text))
                    literal="No consulté la memoria: necesito una pregunta directa sin adjuntos ni citas.";
                else {
                    try {literal=status!=null?LiteralEvidence.statusReply(status,store.recentDirectSubmissions()):LiteralEvidence.reply(topic,store.recentDirectSubmissions());}
                    catch(IllegalStateException issue){literal="No pude comprobar la procedencia local. Conservé el historial.";}
                }
            }else if(actorSelfAmbiguous){
                if(containsAttachment||!LiteralEvidence.eligible(text))
                    literal="No consulté la atribución: necesito una pregunta directa sin adjuntos ni citas.";
                else literal="¿Te refieres a lo que hiciste en el pasado, o a lo que deberías hacer ahora? No asumiré una acción ni la ejecutaré.";
            }else if(actorSelf!=null){
                if(containsAttachment||!LiteralEvidence.eligible(text))
                    literal="No consulté la atribución: necesito una pregunta directa sin adjuntos ni citas.";
                else {
                    try {literal=ActorEvidence.selfReply(actorSelf,store.recentDirectSubmissions());}
                    catch(IllegalStateException issue){literal="No pude comprobar la procedencia local. Conservé el historial.";}
                }
            }else if(actorQuery!=null){
                if(containsAttachment||!LiteralEvidence.eligible(text))
                    literal="No consulté la atribución: necesito una pregunta directa sin adjuntos ni citas.";
                else {
                    try {literal=ActorEvidence.reply(actorQuery,store.recentDirectSubmissions());}
                    catch(IllegalStateException issue){literal="No pude comprobar la procedencia local. Conservé el historial.";}
                }
            }else if(budgetDialogue!=null){
                if(containsAttachment||!LiteralEvidence.eligible(text)){
                    literal="No consulté el cálculo: necesito un texto directo sin adjuntos, citas ni datos sensibles.";
                    budgetEvidence=false;
                }else {
                    try {
                        boolean initial=budgetDialogue.kind().equals("initial");
                        List<String> previous=List.of();
                        if(!initial&&previousLocalInput!=null){
                            List<String> direct=store.recentDirectBudgetSubmissions();
                            if(!direct.isEmpty()&&direct.get(direct.size()-1).equals(previousLocalInput))previous=direct;
                        }
                        literal=BudgetDialogue.reply(text,previous);
                        if(literal==null){
                            literal="Indica de nuevo la cantidad, el precio por unidad y el presupuesto; no voy a suponerlos.";
                            budgetEvidence=false; // Clarification is a barrier, never a new anchor.
                        }
                    }catch(IllegalStateException issue){
                        literal="No pude comprobar el contexto guardado. Indica cantidad, precio por unidad y presupuesto; conservé el historial.";
                        budgetEvidence=false;
                    }
                }
            }else if(capabilityDialogue!=null&&!containsAttachment){
                if(!LiteralEvidence.eligible(text))literal="No consulté el contexto: necesito un texto directo sin citas ni datos sensibles.";
                else {
                    try {
                        // Use the latest acknowledged direct submitted draft, not a row
                        // left by an earlier turn when a newer draft failed.
                        String prior=capabilityDialogue.equals("comparacion")||verifiedOrdinalPrior==null
                            ?null:verifiedOrdinalPrior[0];
                        literal=CapabilityDialogue.reply(text,prior);
                        if(literal==null)literal="No pude comprobar a qué herramienta te refieres. Dime si hablas del OCR o del detector; no analicé ninguna foto con esta consulta.";
                    }catch(IllegalStateException issue){literal="No pude comprobar el contexto guardado. Dime si te refieres al OCR o al detector; conservé el historial.";}
                }
            }
            LunaBrain.Result answer;
            try{answer=literal!=null?new LunaBrain.Result(literal,LunaBrain.Route.TOOL):
                    simple!=null?new LunaBrain.Result(simple,LunaBrain.Route.IDENTITY):
                    LunaBrain.answer(text,recent,local,external,verifiedOrdinalPrior);}
            catch(IOException issue){
                if(stop!=null)stop.check();
                if(expectsBundledModel()&&!bundledModel&&issue instanceof LunaBrain.NoModelAvailable)
                    throw new LocalProblem(BUNDLE_UNAVAILABLE+" Conservé tu borrador.");
                throw new LocalProblem(issue.getMessage()==null?"No se pudo responder. Conservé el borrador.":issue.getMessage());
            }catch(java.util.concurrent.CancellationException issue){
                if(stop!=null)stop.check();
                throw issue;
            }
            if(turn!=null&&answer.route==LunaBrain.Route.LOCAL){
                try{turn.check();}
                catch(java.io.InterruptedIOException expired){stop.check();throw new LocalProblem(expired.getMessage());}
            }
            if(stop!=null)stop.claimSave();
            store.add(draft.id,text,answer.text,!draft.attachment && !LunaContext.ordinalContextIntent(text) && budgetEvidence && !speedDistance && speedResult==null && deviceHealth==null && topic==null && status==null && actorQuery==null && actorSelf==null && !actorSelfAmbiguous && (!Boolean.FALSE.equals(actorNote)||scopeNote) && (memory==null||memorySource) && LiteralEvidence.eligible(text),memorySource,introduced,legacy);
            runOnUiThread(()->{
                if(!isDestroyed()&&prompt.getText().toString().equals(rawText)&&draftHasAttachment==containsAttachment){
                    prompt.setText("");draftHasAttachment=false;
                }
            });
            String route=switch(answer.route){
                case TOOL -> "Herramienta local";
                case OFFLINE_CAPITAL -> OfflineCapitals.STATUS;
                case IDENTITY -> "Identidad de Luna";
                case LOCAL -> "Modelo en este móvil";
                case FREE_EXTERNAL -> "OpenRouter Free · solo este mensaje";
            };
            loadHistory(route+" · guardado en este móvil");
        });
    }
    private File modelFile(){return downloads.modelFile();}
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
        checkBattery();
    }

    private void checkBattery() throws LocalProblem {
        android.os.BatteryManager battery=getSystemService(android.os.BatteryManager.class);
        if(battery==null)return;
        int level=battery.getIntProperty(android.os.BatteryManager.BATTERY_PROPERTY_CAPACITY);
        if(level>=0&&level<=8&&!battery.isCharging())
            throw new LocalProblem("Batería muy baja. Carga el móvil antes de iniciar el modelo.");
    }

    private static long asMiB(long bytes) { return (bytes+1048575L)/1048576L; }
    private void options() {
        CharSequence[] actions={"Modelos", "Aplicaciones y herramientas", "Diagnóstico", "Exportar copia de chats", "Restaurar copia de chats", "Probar voz sin conexión", "Datos privados confirmados", "Encargos privados", "Historial anterior"};
        new AlertDialog.Builder(this).setTitle("Luna").setItems(actions,(dlg,which)->{
            if(which==0) showModelSetup();
            if(which==1) connectionsMenu();
            if(which==2){
                ActivityManager.MemoryInfo m=memory();
                int temp=getSystemService(PowerManager.class).getCurrentThermalStatus();
                new AlertDialog.Builder(this).setTitle("Diagnóstico local")
                    .setMessage("Android "+Build.VERSION.RELEASE+" · "+String.join(", ",Build.SUPPORTED_ABIS)+"\nRAM física visible: "+
                        (m.totalMem/1048576)+" MiB\nRAM disponible: "+(m.availMem/1048576)+" MiB\nEstado térmico: "+temp+
                        (bundledModel ? "\nModelo: incluido, verificado por Luna al abrirlo. No usa Internet." :
                            expectsBundledModel()?"\nModelo: incluido no disponible o incompatible. Luna no usará otro modelo automáticamente.":"\nRAM libre mínima para Qwen: "+asMiB(LocalEngine.minimumFreeBytes(QWEN_WEIGHT_BYTES,m.threshold))+
                            " MiB\nModelo: "+(modelFile().isFile()?"importado":"sin importar"))+
                        "\nEl modelo y los datos de chat se guardan en este móvil.")
                    .setPositiveButton("Cerrar",null).show();
            }
            if(which==3) chooseBackupFormat();
            if(which==4) pick(RESTORE,"application/octet-stream",false);
            if(which==5) playVoice("Prueba de voz: siete.",true);
            if(which==6) openConfirmedFacts();
            if(which==7) openPrivateJobs();
            if(which==8) openOlderHistory(null);
        }).show();
    }

    private void openOlderHistory(Long beforeId) {
        runTask(()->{
            LocalStore.HistoryPage page=store.olderHistory(beforeId);
            runOnUiThread(()->{
                if(isDestroyed()||isFinishing())return;
                AlertDialog.Builder history=new AlertDialog.Builder(this).setTitle("Historial anterior")
                    .setPositiveButton("Cerrar",null);
                if(page.turns.isEmpty())history.setMessage("No hay más conversaciones antiguas.");
                else {
                    LinearLayout list=column();
                    list.setPadding(px(20),px(8),px(20),px(8));
                    for(LocalStore.Turn turn:page.turns) {
                        TextView entry=new TextView(this);
                        entry.setText("Tú: "+turn.prompt+"\nLuna: "+turn.reply);
                        entry.setTextIsSelectable(true);
                        entry.setPadding(0,px(6),0,px(6));
                        list.addView(entry);
                    }
                    ScrollView window=new ScrollView(this);
                    window.addView(list);
                    history.setView(window);
                    if(page.olderThan!=null)history.setNeutralButton("Más antiguos",(d,w)->openOlderHistory(page.olderThan));
                }
                history.show();
            });
        });
    }

    private static void privateFactInput(EditText field){
        field.setSingleLine(true);
        field.setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);
        field.setImeOptions(android.view.inputmethod.EditorInfo.IME_FLAG_NO_PERSONALIZED_LEARNING);
        field.setImportantForAutofill(View.IMPORTANT_FOR_AUTOFILL_NO);
        field.setSaveEnabled(false);
    }

    private static void showPrivateFactDialog(AlertDialog dialog){
        if(dialog.getWindow()!=null)
            dialog.getWindow().addFlags(android.view.WindowManager.LayoutParams.FLAG_SECURE);
        dialog.show();
    }

    private void openConfirmedFacts(){
        if(busy)return;
        var form=new android.widget.LinearLayout(this);
        form.setOrientation(android.widget.LinearLayout.VERTICAL);
        int padding=(int)(20*getResources().getDisplayMetrics().density);
        form.setPadding(padding,0,padding,padding);
        var label=new android.widget.EditText(this);
        var data=new android.widget.EditText(this);
        label.setHint("Etiqueta del dato");
        data.setHint("Dato que quieres guardar");
        for(var field:new android.widget.EditText[]{label,data}){
            privateFactInput(field);
            form.addView(field);
        }
        label.setFilters(new android.text.InputFilter[]{new android.text.InputFilter.LengthFilter(ConfirmedFacts.LABEL)});
        data.setFilters(new android.text.InputFilter[]{new android.text.InputFilter.LengthFilter(ConfirmedFacts.VALUE)});
        var sheet=new android.widget.Button(this);
        sheet.setText("Consultar ficha privada");
        form.addView(sheet);
        var forget=new android.widget.Button(this);
        forget.setText("Olvidar dato");
        form.addView(forget);
        var result=new android.widget.TextView(this);
        result.setText("Solo se guardan datos que confirmes. No se envían a ningún modelo ni se incluyen en la copia del chat. No guardes contraseñas.");
        result.setAccessibilityLiveRegion(android.view.View.ACCESSIBILITY_LIVE_REGION_POLITE);
        result.setTextIsSelectable(true);
        form.addView(result);
        var scroll=new android.widget.ScrollView(this);
        scroll.addView(form);
        var dialog=new AlertDialog.Builder(this).setTitle("Datos privados confirmados")
            .setView(scroll).setNegativeButton("Cerrar",null).setNeutralButton("Consultar",null)
            .setPositiveButton("Guardar",null).create();
        sheet.setOnClickListener(v->{if(!busy)openConfirmedFactSheet();});
        dialog.setOnShowListener(ignored->{
            var lookup=dialog.getButton(AlertDialog.BUTTON_NEUTRAL);
            var save=dialog.getButton(AlertDialog.BUTTON_POSITIVE);
            lookup.setOnClickListener(v->{
                String name;
                try{name=ConfirmedFacts.label(label.getText().toString());}
                catch(IllegalArgumentException bad){label.setError(bad.getMessage());return;}
                if(busy)return;
                lookup.setEnabled(false);save.setEnabled(false);
                runTask(()->{
                    String message;
                    try{
                        String found=ConfirmedFactStore.find(getApplicationContext(),name);
                        message=found==null?"No hay un dato guardado con esa etiqueta.":name+": "+found;
                    }catch(Exception fail){message="No se pudo leer el registro privado. No se modificó.";
                    }
                    String shown=message;
                    runOnUiThread(()->{
                        if(!isDestroyed()&&dialog.isShowing()){
                            result.setText(shown);lookup.setEnabled(true);save.setEnabled(true);
                        }
                    });
                });
            });
            forget.setOnClickListener(v->{
                String name;
                try{name=ConfirmedFacts.label(label.getText().toString());}
                catch(IllegalArgumentException bad){label.setError(bad.getMessage());return;}
                if(busy)return;
                lookup.setEnabled(false);save.setEnabled(false);forget.setEnabled(false);
                runTask(()->{
                    String current;
                    try{current=ConfirmedFactStore.find(getApplicationContext(),name);}
                    catch(Exception unreadable){
                        runOnUiThread(()->{if(!isDestroyed()&&dialog.isShowing()){
                            result.setText("No se pudo leer el registro privado. No se modificó.");
                            lookup.setEnabled(true);save.setEnabled(true);forget.setEnabled(true);
                        }});
                        return;
                    }
                    runOnUiThread(()->{
                        if(isDestroyed()||!dialog.isShowing())return;
                        lookup.setEnabled(true);save.setEnabled(true);forget.setEnabled(true);
                        if(current==null){
                            result.setText("No hay un dato guardado con esa etiqueta.");
                            return;
                        }
                        var confirmationDialog=new AlertDialog.Builder(this).setTitle("Olvidar este dato")
                            .setMessage("Se quitará «"+name+"» solo de este registro local. No cambia el historial ni los demás datos.")
                            .setNegativeButton("Cancelar",null).setPositiveButton("Confirmar",(confirm,button)->{
                                if(busy||!dialog.isShowing())return;
                                lookup.setEnabled(false);save.setEnabled(false);forget.setEnabled(false);
                                runTask(()->{
                                    String message;
                                    try{
                                        ConfirmedFactStore.forget(getApplicationContext(),name,current);
                                        message="Dato quitado del registro privado.";
                                    }catch(Exception failure){message="No se pudo confirmar. Consulta la etiqueta antes de reintentar.";}
                                    String shown=message;
                                    runOnUiThread(()->{if(!isDestroyed()&&dialog.isShowing()){
                                        result.setText(shown);lookup.setEnabled(true);save.setEnabled(true);forget.setEnabled(true);
                                    }});
                                });
                            }).create();
                        showPrivateFactDialog(confirmationDialog);
                    });
                });
            });
            save.setOnClickListener(v->{
                String name,value;
                try{name=ConfirmedFacts.label(label.getText().toString());}
                catch(IllegalArgumentException bad){label.setError(bad.getMessage());return;}
                try{value=ConfirmedFacts.value(data.getText().toString());}
                catch(IllegalArgumentException bad){data.setError(bad.getMessage());return;}
                if(busy)return;
                lookup.setEnabled(false);save.setEnabled(false);
                runTask(()->{
                    String previous;
                    try{previous=ConfirmedFactStore.find(getApplicationContext(),name);}
                    catch(Exception unreadable){
                        runOnUiThread(()->{if(!isDestroyed()&&dialog.isShowing()){
                            result.setText("No se pudo leer el registro privado. No se modificó.");
                            lookup.setEnabled(true);save.setEnabled(true);
                        }});
                        return;
                    }
                    runOnUiThread(()->{
                        if(isDestroyed()||!dialog.isShowing())return;
                        lookup.setEnabled(true);save.setEnabled(true);
                        var confirmationDialog=new AlertDialog.Builder(this)
                            .setTitle(previous==null?"Guardar dato nuevo":"Corregir dato guardado")
                            .setMessage(name+"\n\n"+value+(previous==null?"":"\n\nSustituye el valor anterior de esa etiqueta."))
                            .setNegativeButton("Cancelar",null).setPositiveButton("Confirmar",(confirmation,button)->{
                                if(busy||!dialog.isShowing())return;
                                lookup.setEnabled(false);save.setEnabled(false);
                                runTask(()->{
                                    String message;
                                    try{
                                        ConfirmedFactStore.save(getApplicationContext(),name,value,previous);
                                        message="Dato cifrado guardado en este móvil.";
                                    }catch(Exception failure){message="No se pudo confirmar el guardado. Consulta el dato antes de reintentar.";}
                                    String shown=message;
                                    runOnUiThread(()->{if(!isDestroyed()&&dialog.isShowing()){
                                        result.setText(shown);lookup.setEnabled(true);save.setEnabled(true);
                                    }});
                                });
                            }).create();
                        showPrivateFactDialog(confirmationDialog);
                    });
                });
            });
        });
        showPrivateFactDialog(dialog);
    }

    private void openConfirmedFactSheet(){
        if(busy)return;
        var form=new android.widget.LinearLayout(this);
        form.setOrientation(android.widget.LinearLayout.VERTICAL);
        int padding=(int)(20*getResources().getDisplayMetrics().density);
        form.setPadding(padding,0,padding,padding);
        var labels=new EditText(this);
        privateFactInput(labels);
        labels.setSingleLine(false);
        labels.setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_FLAG_MULTI_LINE
            |InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);
        labels.setFilters(new android.text.InputFilter[]{
            // The extra code unit detects an over-limit paste rather than
            // accepting its silently truncated prefix as a valid query.
            new android.text.InputFilter.LengthFilter(ConfirmedFactSheet.MAX_INPUT+1)});
        labels.setHint("Una etiqueta por línea, hasta seis");
        labels.setMinLines(2);
        labels.setMaxLines(6);
        form.addView(labels);
        var output=new TextView(this);
        output.setSaveEnabled(false);
        output.setText("Solo muestra datos confirmados. No los añade al chat ni los envía a un modelo.");
        output.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
        form.addView(output);
        var scroll=new android.widget.ScrollView(this);
        scroll.addView(form);
        var dialog=new AlertDialog.Builder(this).setTitle("Ficha privada")
            .setView(scroll).setNegativeButton("Cerrar",null).setPositiveButton("Consultar ficha",null).create();
        dialog.setOnShowListener(ignore->{
            var go=dialog.getButton(AlertDialog.BUTTON_POSITIVE);
            go.setOnClickListener(button->{
                if(busy)return;
                String input=labels.getText().toString();
                try{ConfirmedFactSheet.parse(input);}
                catch(IllegalArgumentException bad){
                    output.setText("");
                    labels.setError(bad.getMessage());return;
                }
                output.setText("Consultando datos confirmados…");
                labels.setEnabled(false);go.setEnabled(false);
                runTask(()->{
                    String message;
                    try{message=ConfirmedFactStore.sheet(getApplicationContext(),input);}
                    catch(Exception failure){message="No se pudo leer el registro privado. No se modificó.";}
                    String shown=message;
                    runOnUiThread(()->{
                        if(!isDestroyed()&&dialog.isShowing()){
                            output.setText(shown);labels.setEnabled(true);go.setEnabled(true);
                        }
                    });
                });
            });
        });
        dialog.setOnDismissListener(ignore->{labels.setText("");output.setText("");});
        showPrivateFactDialog(dialog);
    }


    private void privateJobError(String text){
        if(!isDestroyed())showPrivateFactDialog(new AlertDialog.Builder(this).setTitle("Encargos privados")
            .setMessage(text).setPositiveButton("Cerrar",null).create());
    }

    private void openPrivateJobs(){
        if(busy)return;
        runTask(()->{
            try{
                var jobs=AndroidPrivateJobs.open(getApplicationContext()).list();
                runOnUiThread(()->{
                    if(isDestroyed())return;
                    CharSequence[] rows=new CharSequence[jobs.size()+(jobs.size()<PrivateJobBook.LIMIT?1:0)];
                    for(int i=0;i<jobs.size();i++)rows[i]="Encargo "+(i+1)+" · "+jobs.get(i).title();
                    if(rows.length>jobs.size())rows[jobs.size()]="Nuevo encargo";
                    showPrivateFactDialog(new AlertDialog.Builder(this).setTitle("Encargos privados")
                        .setItems(rows,(dialog,selected)->{
                            if(selected==jobs.size())newPrivateJob();
                            else openPrivateJob(jobs.get(selected).id(),selected+1);
                        }).setNegativeButton("Cerrar",null).create());
                });
            }catch(Exception bad){runOnUiThread(()->privateJobError("No se pudo leer el registro. No se modificó."));}
        });
    }

    private void newPrivateJob(){
        if(busy)return;
        var title=new EditText(this);
        privateFactInput(title);
        title.setFilters(new android.text.InputFilter[]{
            new android.text.InputFilter.LengthFilter(ConfirmedFacts.LABEL+1)});
        title.setHint("Nombre del encargo");
        var dialog=new AlertDialog.Builder(this).setTitle("Nuevo encargo").setView(title)
            .setNegativeButton("Cancelar",null).setPositiveButton("Crear encargo",null).create();
        dialog.setOnShowListener(ignore->dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener(v->{
            if(busy)return;
            String name;
            try{name=ConfirmedFacts.label(title.getText().toString());}
            catch(IllegalArgumentException bad){title.setError(bad.getMessage());return;}
            dialog.dismiss();
            runTask(()->{
                try{
                    AndroidPrivateJobs.open(getApplicationContext()).create(name);
                }catch(Exception bad){throw new LocalProblem("No se pudo crear el encargo.");}
            },this::openPrivateJobs);
        }));
        dialog.setOnDismissListener(ignore->title.setText(""));
        showPrivateFactDialog(dialog);
    }

    private void openPrivateJob(java.util.UUID id,int number){
        if(busy)return;
        runTask(()->{
            try{
                var job=AndroidPrivateJobs.open(getApplicationContext()).get(id);
                runOnUiThread(()->{
                    if(isDestroyed())return;
                    if(job==null){privateJobError("No se encontró el encargo seleccionado.");return;}
                    var fields=PrivateJobBook.Field.values();
                    CharSequence[] values=new CharSequence[fields.length];
                    for(int i=0;i<fields.length;i++){
                        String value=job.get(fields[i]);
                        values[i]=PrivateJobBook.label(fields[i])+": "+(value==null?"Sin confirmar":value);
                    }
                    var title="Encargo "+number+" · "+job.title();
                    showPrivateFactDialog(new AlertDialog.Builder(this).setTitle(title)
                        .setItems(values,(dialog,selected)->editPrivateJob(job,fields[selected],number))
                        .setNeutralButton("Ver resumen",(dialog,v)->showPrivateJobSummary(job,number))
                        .setNegativeButton("Volver",(dialog,v)->openPrivateJobs()).create());
                });
            }catch(Exception bad){runOnUiThread(()->privateJobError("No se pudo leer el encargo. No se modificó."));}
        });
    }

    private void showPrivateJobSummary(PrivateJobBook.Job job,int number){
        showPrivateFactDialog(new AlertDialog.Builder(this).setTitle("Resumen del encargo "+number)
            .setMessage(PrivateJobBook.internalSummary(job))
            .setNeutralButton("Guardar ficha",(d,w)->confirmPrivateJobSheet(job,number))
            .setPositiveButton("Cerrar resumen",(d,w)->openPrivateJob(job.id(),number)).create());
    }

    private void confirmPrivateJobSheet(PrivateJobBook.Job job,int number){
        final String preview;
        try{preview=PrivateJobBook.workSheet(job);}
        catch(IllegalArgumentException incomplete){privateJobError(incomplete.getMessage());return;}
        showPrivateFactDialog(new AlertDialog.Builder(this).setTitle("Guardar ficha en Descargas")
            .setMessage("Se guardará un TXT sin cifrar en Descargas/Luna. Luna no lo subirá ni lo enviará. "
                +"La ficha no incluye notas privadas.\n\n"+preview)
            .setNegativeButton("Cancelar",(d,w)->showPrivateJobSummary(job,number))
            .setPositiveButton("Guardar en el móvil",(d,w)->{
                runTask(()->{
                    var current=AndroidPrivateJobs.open(getApplicationContext()).get(job.id());
                    if(current==null||current.revision()!=job.revision()||!preview.equals(PrivateJobBook.workSheet(current)))
                        throw new LocalProblem("El encargo cambió. Abre otra vez el resumen antes de guardar.");
                    String name=PrivateJobSheetFile.write(getContentResolver(),preview);
                    runOnUiThread(()->{
                        if(!isDestroyed())showPrivateFactDialog(new AlertDialog.Builder(this).setTitle("Ficha guardada")
                            .setMessage("Descargas/Luna/"+name)
                            .setPositiveButton("Volver al resumen",(dialog,which)->showPrivateJobSummary(job,number)).create());
                    });
                });
            }).create());
    }

    private void editPrivateJob(PrivateJobBook.Job job,PrivateJobBook.Field field,int number){
        if(busy)return;
        var editor=new EditText(this);
        privateFactInput(editor);
        editor.setFilters(new android.text.InputFilter[]{
            new android.text.InputFilter.LengthFilter(ConfirmedFacts.VALUE+1)});
        var label=PrivateJobBook.label(field);
        if(field==PrivateJobBook.Field.DATE)editor.setHint("AAAA-MM-DD");
        else if(field==PrivateJobBook.Field.PRICE)editor.setHint("Importe y moneda, por ejemplo 80 EUR");
        else if(field==PrivateJobBook.Field.STATUS)editor.setHint("Pendiente, En curso o Completado");
        else editor.setHint(label);
        String previous=job.get(field);
        if(previous!=null)editor.setText(previous);
        var dialog=new AlertDialog.Builder(this).setTitle("Editar "+label).setView(editor)
            .setNegativeButton("Cancelar",(d,w)->openPrivateJob(job.id(),number))
            .setPositiveButton("Revisar cambio",null).create();
        dialog.setOnShowListener(ignored->dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener(v->{
            if(busy)return;
            String confirmed;
            try{confirmed=PrivateJobBook.validated(field,editor.getText().toString());}
            catch(IllegalArgumentException bad){editor.setError(bad.getMessage());return;}
            dialog.dismiss();
            var confirmation=new AlertDialog.Builder(this).setTitle("Confirmar dato del encargo")
                .setMessage("Encargo "+number+" · "+job.title()+"\n\n"+label+": "+
                    (previous==null?"Sin confirmar":previous)+" → "+confirmed)
                .setNegativeButton("Cancelar",(d,w)->openPrivateJob(job.id(),number))
                .setPositiveButton("Confirmar",(d,w)->{
                    if(busy)return;
                    runTask(()->{
                        try{
                            AndroidPrivateJobs.open(getApplicationContext())
                                .put(job.id(),job.revision(),field,confirmed);
                        }catch(Exception bad){throw new LocalProblem(
                            "No se pudo guardar. Vuelve a abrir el encargo antes de reintentar.");}
                    },()->openPrivateJob(job.id(),number));
                }).create();
            showPrivateFactDialog(confirmation);
        }));
        dialog.setOnDismissListener(ignore->editor.setText(""));
        showPrivateFactDialog(dialog);
    }

    private android.content.SharedPreferences pref(){
        return getSharedPreferences(CONNECTIONS_PREF,MODE_PRIVATE);
    }

    private void connectionsMenu(){
        String[] options=new String[CredentialVault.IDS.length+2];
        for(int i=0;i<CredentialVault.IDS.length;i++){
            boolean saved=vault.has(CredentialVault.IDS[i]);
            options[i]=CredentialVault.NAMES[i]+(saved?" · clave guardada":" · sin clave");
            if(i!=0)options[i]+=" · sin ruta gratuita verificada";
        }
        options[CredentialVault.IDS.length]="Comprobar clave OpenRouter (solo lectura)";
        options[options.length-1]="Buscar en Internet sin clave (Tavily)";
        new AlertDialog.Builder(this).setTitle("Aplicaciones y herramientas")
            .setItems(options,(dialog,index)->{
                if(index==CredentialVault.IDS.length) configureFallback();
                else if(index==CredentialVault.IDS.length+1) askSearch();
                else configureKey(index);
            }).setNeutralButton("Herramientas locales",(d,w)->new AlertDialog.Builder(this)
                .setTitle("Herramientas locales").setMessage(LocalTools.summary())
                .setPositiveButton("Cerrar",null).show())
            .setNegativeButton("Cerrar",null).show();
    }

    private void askSearch(){
        EditText query=new EditText(this);
        query.setSingleLine(true);
        query.setInputType(InputType.TYPE_CLASS_TEXT);
        query.setFilters(new InputFilter[]{new InputFilter.LengthFilter(TavilySearch.QUERY_LIMIT)});
        query.setImportantForAutofill(View.IMPORTANT_FOR_AUTOFILL_NO);
        query.setSaveEnabled(false);
        query.setHint("Consulta pública");
        AlertDialog dialog=new AlertDialog.Builder(this).setTitle("Buscar en Internet sin clave")
            .setMessage("Tavily solo recibirá lo que escribas aquí. No incluyas datos privados.")
            .setView(query).setNegativeButton("Cancelar",null).setPositiveButton("Revisar",null).create();
        dialog.setOnShowListener(ignored->dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener(v->{
            final String exact;
            try {exact=TavilySearch.preview(query.getText().toString());}
            catch(IllegalArgumentException ex){query.setError(ex.getMessage());return;}
            new AlertDialog.Builder(this).setTitle("¿Enviar esta consulta a Tavily?")
                .setMessage(exact).setNegativeButton("Volver",null).setPositiveButton("Buscar",(d,w)->{
                    dialog.dismiss();
                    searchWeb(exact);
                }).show();
        }));
        dialog.show();
    }

    private void searchWeb(String confirmed){
        if(busy)return;
        status.setText("Buscando en Internet sin cuenta…");
        runTask(()->{
            final List<TavilySearch.Result> results;
            try {results=TavilySearch.search(confirmed);}
            catch(TavilySearch.Unavailable ex){throw new LocalProblem(ex.getMessage());}
            catch(IOException|org.json.JSONException ex){
                throw new LocalProblem("No se pudo completar la búsqueda gratuita. No se usó otra cuenta ni servicio.");
            }
            runOnUiThread(()->{
                if(isDestroyed()||isFinishing())return;
                status.setText("Búsqueda finalizada · sin guardar en el historial");
                StringBuilder summary=new StringBuilder();
                for(TavilySearch.Result item:results){
                    if(summary.length()>0)summary.append("\n\n");
                    summary.append(item.title()).append("\n").append(item.url());
                    if(!item.snippet().isEmpty())summary.append("\n").append(item.snippet());
                }
                TextView text=new TextView(this);
                text.setText(summary.length()==0?"No se encontraron fuentes válidas.":summary.toString());
                text.setTextIsSelectable(true);
                int pad=px(18);
                text.setPadding(pad,pad,pad,pad);
                ScrollView resultView=new ScrollView(this);
                resultView.addView(text);
                new AlertDialog.Builder(this).setTitle("Fuentes web · Tavily sin clave")
                    .setView(resultView).setPositiveButton("Cerrar",null).show();
            });
        });
    }

    private void configureKey(int index){
        String id=CredentialVault.IDS[index];
        EditText keyEntry=new EditText(this);
        keyEntry.setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_PASSWORD);
        keyEntry.setImportantForAutofill(View.IMPORTANT_FOR_AUTOFILL_NO);
        keyEntry.setFilters(new InputFilter[]{new InputFilter.LengthFilter(512)});
        keyEntry.setHint("Clave API (no se muestra)");
        AlertDialog.Builder builder=new AlertDialog.Builder(this).setTitle(CredentialVault.NAMES[index])
            .setMessage(index==0 ? "La clave se cifra en tu móvil. Guardarla no activa la conexión." :
                "La clave se cifra en tu móvil. La conexión queda bloqueada: todavía no hay una ruta con coste cero comprobable.")
            .setView(keyEntry).setNegativeButton("Cancelar",null).setPositiveButton("Guardar",(d,w)->{
                int len=keyEntry.length();
                if(len<8){status.setText("La clave no tiene una longitud válida.");return;}
                char[] value=new char[len];
                keyEntry.getText().getChars(0,len,value,0);
                keyEntry.setText("");
                runTask(()->{
                    try{vault.put(id,value);}
                    finally{Arrays.fill(value,'\0');}
                    runOnUiThread(()->{if(!isDestroyed())status.setText("Clave cifrada y guardada; guardar no envía datos.");});
                });
            });
        if(vault.has(id))builder.setNeutralButton("Desconectar",(d,w)->new AlertDialog.Builder(this)
            .setTitle("Quitar clave guardada")
            .setMessage("Se elimina la copia cifrada de este servicio, no su cuenta ni tu historial.")
            .setNegativeButton("Cancelar",null).setPositiveButton("Quitar",(da,wa)->runTask(()->{
                if(id.equals("openrouter"))pref().edit().putBoolean(FREE_OPT_IN,false).commit();
                vault.remove(id);
                runOnUiThread(()->{if(!isDestroyed())status.setText("Servicio desconectado en este móvil.");});
            })).show());
        AlertDialog dialog=builder.create();
        dialog.getWindow().addFlags(android.view.WindowManager.LayoutParams.FLAG_SECURE);
        dialog.setOnDismissListener(d->keyEntry.setText(""));
        dialog.show();
    }

    private void configureFallback(){
        if(!vault.has("openrouter")){
            status.setText("Guarda primero tu clave en Aplicaciones y herramientas → OpenRouter.");return;
        }
        new AlertDialog.Builder(this).setTitle("Comprobar clave OpenRouter")
            .setMessage("Se enviará la clave solo al servidor oficial para consultar su límite. No se envían mensajes ni documentos. Comprobar la clave no habilita modelos externos.")
            .setNegativeButton("Cancelar",null).setPositiveButton("Comprobar",(d,w)->runTask(()->{
                try {HybridProviders.checkKeyEligibility(vault.get("openrouter"));}
                catch(IOException issue){throw new LocalProblem(issue.getMessage());}
                runOnUiThread(()->{
                    if(!isDestroyed())status.setText("La clave declara límite cero. La generación externa sigue desactivada hasta verificar la cuenta.");
                });
            })).show();
    }

    private void showModelSetup() {
        if(busy) return;
        if(bundledModel||expectsBundledModel()){
            new AlertDialog.Builder(this).setTitle("Modelo local incluido")
                .setMessage(bundledModel?"Puedes conversar sin descargar un modelo ni conectarte. La primera respuesta puede tardar mientras Luna comprueba y prepara el modelo.":BUNDLE_UNAVAILABLE)
                .setPositiveButton("Cerrar",null).show();
            return;
        }
        boolean installed=modelFile().isFile();
        boolean active=downloadState!=null && switch(downloadState.kind){
            case QUEUED,DOWNLOADING,PAUSED,READY -> true;
            default -> false;
        };
        AlertDialog.Builder dialog=new AlertDialog.Builder(this).setTitle("Modelo local")
            .setMessage(installed ? "Qwen2 0.5B está importado. Puedes chatear sin Internet." :
                (active?downloadState.message+"\n\n":"") +
                "Qwen2 0.5B pesa 647 MB. Android descarga solo en una conexión sin medición. Luna lo verifica y lo prepara automáticamente.")
            .setNeutralButton("Importar desde archivo",(d,w)->pick(MODEL,"*/*",false));
        if(installed)dialog.setPositiveButton("Cerrar",null);
        else if(active){
            dialog.setNegativeButton("Cancelar descarga",(d,w)->{
                MODEL_WORK.execute(()->{
                    downloads.cancel();
                    runOnUiThread(()->{if(!isDestroyed())refreshDownload();});
                });
            });
            if(downloadState.kind==ModelDownloads.Kind.READY)
                dialog.setPositiveButton("Verificar ahora",(d,w)->{verificationPaused=false;refreshDownload();});
            else dialog.setPositiveButton("Continuar",null);
        }else dialog.setNegativeButton("Cerrar",null)
            .setPositiveButton("Descargar modelo",(d,w)->prepareDownload());
        dialog.show();
    }

    private void prepareDownload(){
        if(expectsBundledModel())return;
        modelSetup.setText("Preparando descarga…");
        verificationPaused=false;
        MODEL_WORK.execute(()->{
            try{
                downloads.enqueue();
                runOnUiThread(()->{if(!isDestroyed())refreshDownload();});
            }catch(IOException issue){
                runOnUiThread(()->{if(!isDestroyed()){
                    modelSetup.setText("Descargar modelo local (647 MB)");
                    status.setText(issue.getMessage());
                }});
            }
        });
    }

    private void refreshDownload(){
        modelUi.removeCallbacks(modelTick);
        if(expectsBundledModel()||bundledModel||!modelForeground||modelPollRunning||isDestroyed())return;
        modelPollRunning=true;
        boolean canVerify=!verificationPaused;
        MODEL_WORK.execute(()->{
            ModelDownloads.State state=downloads.poll();
            String error=null;
            if(state.kind==ModelDownloads.Kind.READY&&canVerify){
                runOnUiThread(()->{if(!isDestroyed()&&modelForeground)modelSetup.setText("Comprobando el archivo…");});
                try{downloads.install();}
                catch(IOException issue){error=issue.getMessage();}
                state=downloads.poll();
            }
            ModelDownloads.State latest=state;
            String modelError=error;
            runOnUiThread(()->{
                modelPollRunning=false;
                if(isDestroyed()||!modelForeground)return;
                downloadState=latest;
                modelSetup.setVisibility(latest.kind==ModelDownloads.Kind.INSTALLED?View.GONE:View.VISIBLE);
                if(modelError!=null){verificationPaused=true;status.setText(modelError);}
                switch(latest.kind){
                    case IDLE -> modelSetup.setText("Descargar modelo local (647 MB)");
                    case FAILED -> {modelSetup.setText("Reintentar descarga del modelo"); if(modelError==null)status.setText(latest.message);}
                    case READY -> modelSetup.setText("Verificar descarga del modelo");
                    case PAUSED -> {modelSetup.setText("Esperando Wi-Fi sin medición");modelUi.postDelayed(modelTick,2500);}
                    case QUEUED -> {modelSetup.setText("Modelo en cola");modelUi.postDelayed(modelTick,1500);}
                    case DOWNLOADING -> {
                        long percent=Math.min(100,100L*Math.max(0,latest.downloadedBytes)/ModelDownloads.MODEL_BYTES);
                        modelSetup.setText("Descargando modelo · "+percent+"%");
                        modelUi.postDelayed(modelTick,1500);
                    }
                    case INSTALLED -> {
                        if(canVerify&&!busy&&latest.downloadedBytes>0)status.setText("Modelo local listo para usar sin Internet.");
                    }
                }
            });
        });
    }

    private void pick(int request,String type,boolean create) {
        if(request==MODEL&&expectsBundledModel())return;
        if(busy) return;
        Intent intent=new Intent(create?Intent.ACTION_CREATE_DOCUMENT:Intent.ACTION_OPEN_DOCUMENT)
            .addCategory(Intent.CATEGORY_OPENABLE).setType(type).putExtra(Intent.EXTRA_LOCAL_ONLY,true);
        if(create) intent.putExtra(Intent.EXTRA_TITLE,"luna-historial-cifrado.luna");
        try {startActivityForResult(intent,request);}
        catch(android.content.ActivityNotFoundException|SecurityException e){
            if(request==BACKUP) clearBackup();
            status.setText("Android no tiene un selector de archivos disponible.");
        }
    }
    private void chooseBackupFormat() {
        new AlertDialog.Builder(this).setTitle("Copia cifrada")
            .setItems(new String[]{"Chats y enseñanzas aceptadas (v2)","Solo chats (compatible con versiones anteriores, v1)"},
                (dlg,which)->askArchivePassword(null,which==0))
            .setNegativeButton("Cancelar",null).show();
    }
    /** Restore asks only after Android has handed back a readable document URI. */
    private void askArchivePassword(Uri restoreFile,boolean complete) {
        if(busy||isFinishing()||isDestroyed()) return;
        boolean restoring=restoreFile!=null;
        EditText password=new EditText(this);
        password.setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_PASSWORD);
        password.setSaveEnabled(false);
        password.setFilters(new InputFilter[]{new InputFilter.LengthFilter(256)});
        AlertDialog dialog=new AlertDialog.Builder(this).setTitle(restoring?"Contraseña de la copia":"Cifrar copia de chats")
            .setMessage((restoring?"Los chats se combinan sin borrar los que ya tienes. Si eliges una copia v2, las enseñanzas comprobables se recuperan como datos de esa copia, no como mensajes nuevos ni autorización. Si contradice un recuerdo existente, no se modifica nada.":complete?
                "La copia v2 incluye chats y enseñanzas aceptadas. Las versiones anteriores solo pueden leer v1.":
                "La copia v1 solo incluye los chats; no recupera las enseñanzas ni marcas de procedencia.")
                +" La copia no restaura la aceptación del nombre de perfil ni cambia el nombre ya guardado. Si te falta tras restaurar, escribe «Me llamo …» en el chat para confirmarlo."
                +" La copia contiene el texto guardado de tus chats de Luna, que puede incluir información privada. Queda dentro de la copia cifrada. No incluye encargos, los registros separados de «Datos privados confirmados», las claves configuradas, modelos ni ajustes. Usa una contraseña de al menos 10 caracteres. Luna no la guardará.")
            .setView(password).setNegativeButton("Cancelar",null).setPositiveButton("Continuar",null).create();
        archivePasswordDialog=dialog;
        if(restoring)restorePasswordDialog=dialog;
        dialog.setOnDismissListener(ignored->{
            password.setText("");
            if(restorePasswordDialog==dialog)restorePasswordDialog=null;
            if(archivePasswordDialog==dialog)archivePasswordDialog=null;
        });
        dialog.show();
        dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener(v->{
            if(busy||isFinishing()||isDestroyed())return;
            if(password.length()<10){password.setError("Escribe al menos 10 caracteres.");return;}
            char[] chars=new char[password.length()];
            password.getText().getChars(0,password.length(),chars,0);
            password.setText("");
            dialog.dismiss();
            if(restoring) restoreArchive(restoreFile,chars);
            else prepareBackup(chars,complete);
        });
    }

    private void showPendingRestore() {
        if(pendingRestoreFile==null||busy||!restoreForeground||isFinishing()||isDestroyed())return;
        Uri uri=pendingRestoreFile;
        pendingRestoreFile=null;
        askArchivePassword(uri,false);
    }

    private void restoreArchive(Uri uri,char[] password) {
        runTask(()->{
            try {
                LocalStore.RestoreResult counts;
                try(InputStream in=getContentResolver().openInputStream(uri)){
                    if(in==null)throw new IOException();
                    try {counts=store.restoreEncrypted(in,password);}
                    catch(javax.crypto.AEADBadTagException invalid){
                        throw new LocalProblem("Contraseña incorrecta o copia de chats dañada. No se modificó el historial.");
                    }
                }
                loadHistory("Copia autenticada y combinada con el historial local · Añadidos: "+counts.added+
                    " · Ya guardados: "+counts.existing+" · Enseñanzas recuperadas: "+counts.restoredTeaching+" · Menú: Historial anterior");
            } finally {Arrays.fill(password,'\0');}
        });
    }
    private void prepareBackup(char[] password,boolean complete) {
        clearBackup();
        status.setText("Preparando la copia cifrada…");
        runTask(()->{
            LocalStore.PreparedBackup backup;
            try { backup=store.prepareEncryptedBackup(password,complete); }
            catch(LocalStore.BackupLimit limit) {
                throw new LocalProblem("El historial supera el límite de la copia. No se creó ningún archivo.");
            } finally { Arrays.fill(password,'\0'); }
            runOnUiThread(()->{
                if(isDestroyed()||isFinishing()) backup.close();
                else pendingBackup=backup;
            });
        });
    }

    private void advanceBackup() {
        if(pendingBackup==null||busy||!restoreForeground||isFinishing()||isDestroyed()) return;
        if(pendingBackupFile!=null){
            Uri uri=pendingBackupFile;
            LocalStore.PreparedBackup backup=pendingBackup;
            pendingBackup=null; pendingBackupFile=null;
            runTask(()->{
                try(LocalStore.PreparedBackup prepared=backup;
                    OutputStream out=getContentResolver().openOutputStream(uri,"wt")){
                    if(out==null)throw new IOException();
                    prepared.writeTo(out);
                } catch(IOException|SecurityException failure){
                    // Providers may leave a partial document; never delete user documents automatically.
                    throw new LocalProblem("No se guardó la copia cifrada. El archivo elegido puede estar incompleto.");
                }
                runOnUiThread(()->{if(!isDestroyed())status.setText("Copia cifrada guardada.");});
            });
        } else if(!backupPickerOpen){
            backupPickerOpen=true;
            pick(BACKUP,"application/octet-stream",true);
        }
    }

    private void clearBackup(){
        if(pendingBackup!=null)pendingBackup.close();
        pendingBackup=null; pendingBackupFile=null; backupPickerOpen=false;
    }

    private void attachments() {
        if(busy) return;
        dictation.stop();
        new AlertDialog.Builder(this).setTitle("Añadir texto al borrador")
            .setItems(new String[]{"Archivo TXT", "PDF con texto", "Leer texto de una imagen", "Leer texto con la cámara", "Leer sin añadir al chat"},
                (dlg,which)->{
                    if(which==0) pick(TXT,"text/plain",false);
                    if(which==1) new AlertDialog.Builder(this).setTitle("Abrir PDF local")
                        .setMessage("Solo elige un PDF de confianza. Luna leerá el texto de las primeras páginas, no páginas escaneadas.")
                        .setNegativeButton("Cancelar",null)
                        .setPositiveButton("Elegir PDF",(d,w)->pick(PDF,"application/pdf",false)).show();
                    if(which==2) pick(IMAGE,"image/*",false);
                    if(which==3) captureTextPhoto();
                    if(which==4) openLocalReader();
                }).show();
    }

    private void openLocalReader() {
        if(busy)return;
        new AlertDialog.Builder(this).setTitle("Lectura local sin chat")
            .setItems(new String[]{"Ver TXT local", "Ver PDF con texto local", "Ver texto de imagen local", "Ver Word DOCX local"},(d,which)->{
                if(which==0)pick(VIEW_TXT,"text/plain",false);
                if(which==1)new AlertDialog.Builder(this).setTitle("Abrir PDF local")
                    .setMessage("Elige un PDF de confianza. Solo se leerá el texto de las primeras páginas, no páginas escaneadas.")
                    .setNegativeButton("Cancelar",null)
                    .setPositiveButton("Elegir PDF",(dlg,w)->pick(VIEW_PDF,"application/pdf",false)).show();
                if(which==2)pick(VIEW_IMAGE,"image/*",false);
                if(which==3)pick(VIEW_DOCX,"application/vnd.openxmlformats-officedocument.wordprocessingml.document",false);
            }).show();
    }

    /** Read-only preview: no history, no draft, no model, no saved instance state. */
    private void readLocalPreview(int request,Uri uri) {
        status.setText("Leyendo archivo en el móvil…");
        final long generation=++localPreviewGeneration;
        var result=new java.util.concurrent.atomic.AtomicReference<LocalMedia.ReadResult>();
        runTask(()->{
            try {
                result.set(request==VIEW_TXT?LocalMedia.readText(getApplicationContext(),uri):
                    request==VIEW_PDF?LocalMedia.readPdf(getApplicationContext(),uri):
                    request==VIEW_DOCX?LocalMedia.readDocx(getApplicationContext(),uri):
                        LocalMedia.readImage(getApplicationContext(),uri));
            }catch(IOException failure){
                throw new LocalProblem(failure.getMessage()==null?"No pude leer el archivo local.":failure.getMessage());
            }
        },()->{
            LocalMedia.ReadResult read=result.getAndSet(null);
            if(read==null||isDestroyed()||isFinishing()||generation!=localPreviewGeneration)return;
            if(!restoreForeground){status.setText("Lectura terminada fuera de pantalla. Vuelve a elegir el archivo.");return;}
            String kind=request==VIEW_TXT?"TXT local":request==VIEW_PDF?"PDF con texto local":request==VIEW_DOCX?"Word DOCX local":"OCR local de imagen";
            String summary=kind+(read.clipped?" · Fragmento limitado":" · Texto extraído")+
                "\nSin modelo ni cambios en el chat o borrador.\nEl texto se muestra solo aquí y puede contener errores de extracción.\n"+
                (request==VIEW_DOCX?"Texto extraído del cuerpo principal. Puede incluir texto oculto por el formato. No es una vista de Word ni reproduce diseño, imágenes, encabezados, pies o todas las revisiones.\n":"")+"\n";
            AlertDialog.Builder preview=new AlertDialog.Builder(this).setTitle("Lectura local sin chat")
                .setMessage(summary+read.text).setPositiveButton("Cerrar",null);
            if(request==VIEW_DOCX)preview.setNeutralButton("Contrastar línea",null);
            localReadPreview=preview.create();
            localReadPreview.setOnDismissListener(d->{localReadPreview=null;
                if(!isDestroyed())status.setText("Lectura local cerrada. Sin cambios en el chat ni borrador.");});
            android.view.Window window=localReadPreview.getWindow();
            if(window==null){localReadPreview=null;status.setText("No pude proteger la vista de lectura local.");return;}
            window.addFlags(android.view.WindowManager.LayoutParams.FLAG_SECURE);
            localReadPreview.show();
            if(request==VIEW_DOCX)localReadPreview.getButton(AlertDialog.BUTTON_NEUTRAL)
                .setOnClickListener(v->openLocalLineCheck(read,generation));
        });
    }

    // Only the owner deliberately opens this tool after reading the extraction.
    // It never invokes a model, mutates chat/draft, or sends document text to the input method.
    private void openLocalLineCheck(LocalMedia.ReadResult read,long generation){
        if(!restoreForeground||generation!=localPreviewGeneration||isFinishing()||isDestroyed()||
            localReadPreview==null||!localReadPreview.isShowing()||localLineCheck!=null)return;
        LinearLayout form=new LinearLayout(this);
        form.setOrientation(LinearLayout.VERTICAL);
        int pad=Math.round(20*getResources().getDisplayMetrics().density);
        form.setPadding(pad,pad/2,pad,pad/2);
        TextView instructions=new TextView(this);
        instructions.setText("Escribe tú una línea que hayas revisado en el extracto. Compara literalmente mayúsculas, tildes y espacios. No es una comprobación de significado o veracidad. El teclado puede procesar lo que escribas.");
        form.addView(instructions);
        EditText query=new EditText(this);
        query.setHint("Línea exacta (máximo 240 caracteres)");
        query.setSingleLine(true);
        query.setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);
        query.setImeOptions(android.view.inputmethod.EditorInfo.IME_FLAG_NO_PERSONALIZED_LEARNING);
        // Keep two overflow code-units: LengthFilter may drop a high surrogate at its cut.
        query.setFilters(new InputFilter[]{new InputFilter.LengthFilter(PreviewLineCheck.MAX_QUERY+2)});
        query.setSaveEnabled(false);
        query.setFreezesText(false);
        query.setImportantForAutofill(View.IMPORTANT_FOR_AUTOFILL_NO);
        form.addView(query);
        TextView answer=new TextView(this);
        answer.setSaveEnabled(false);
        form.addView(answer);
        AlertDialog child=new AlertDialog.Builder(this).setTitle("Contraste literal local")
            .setView(form).setNegativeButton("Volver",null).setPositiveButton("Comprobar línea",null).create();
        android.view.Window protectedWindow=child.getWindow();
        if(protectedWindow==null)return;
        protectedWindow.addFlags(android.view.WindowManager.LayoutParams.FLAG_SECURE);
        protectedWindow.setSoftInputMode(android.view.WindowManager.LayoutParams.SOFT_INPUT_STATE_ALWAYS_HIDDEN|
            android.view.WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE);
        localLineCheck=child;
        child.setOnDismissListener(d->{
            query.setText("");
            answer.setText("");
            if(localLineCheck==child)localLineCheck=null;
        });
        child.show();
        child.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener(v->{
            if(!restoreForeground||generation!=localPreviewGeneration||localLineCheck!=child||
                localReadPreview==null||!localReadPreview.isShowing()){
                child.dismiss();return;
            }
            String result=PreviewLineCheck.compare(read.text,read.clipped,query.getText().toString());
            answer.setText(result);
            // Do not keep a typed copy of the query even while showing the result.
            query.setText("");
            android.view.inputmethod.InputMethodManager ime=getSystemService(android.view.inputmethod.InputMethodManager.class);
            if(ime!=null)ime.hideSoftInputFromWindow(query.getWindowToken(),0);
            query.clearFocus();
        });
    }

    private void closeLocalPreview(){
        if(localLineCheck!=null){localLineCheck.dismiss();localLineCheck=null;}
        if(localReadPreview!=null){localReadPreview.dismiss();localReadPreview=null;}
    }

    private void captureTextPhoto() {
        if(busy||pendingCamera!=null) return;
        try {
            pendingCamera=CameraOutput.create(this);
            startActivityForResult(pendingCamera.intent(),CAMERA);
        } catch(android.content.ActivityNotFoundException unavailable) {
            discardCamera();
            status.setText("No hay cámara disponible. Puedes elegir una foto guardada.");
        } catch(IOException|RuntimeException unavailable) {
            discardCamera();
            status.setText("No pude preparar la cámara. Puedes elegir una foto guardada.");
        }
    }

    private void discardCamera() {
        CameraOutput output=pendingCamera;
        pendingCamera=null;
        if(output!=null) output.discard(this);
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
            appendPrivateDraft(result.text.substring(0,end));
            if(result.clipped||end<result.text.length())status.setText("Añadí solo un fragmento. Revísalo antes de enviar.");
        });
    }

    @Override protected void onActivityResult(int request,int result,Intent data) {
        super.onActivityResult(request,result,data);
        if(request==MODEL&&expectsBundledModel())return;
        if(request==CAMERA){
            CameraOutput output=pendingCamera;
            pendingCamera=null;
            if(output==null) return;
            if(result!=RESULT_OK||busy){output.discard(this);return;}
            output.revoke(this);
            status.setText("Leyendo texto de la foto en el móvil…");
            runTask(()->{
                try {showMedia(LocalMedia.readImage(getApplicationContext(),output.uri));}
                catch(IOException failure) {
                    throw new LocalProblem(failure.getMessage()==null?"No se pudo leer la foto.":failure.getMessage());
                } finally {output.discard(getApplicationContext());}
            });
            return;
        }
        if(request==RESTORE) {
            if(result!=RESULT_OK)return;
            Uri selected=data==null?null:data.getData();
            if(selected==null||!"content".equals(selected.getScheme())){
                status.setText("Android no entregó una copia que Luna pueda leer. Vuelve a elegirla.");
                return;
            }
            // A recreated activity may still be loading the history when Android delivers the result.
            pendingRestoreFile=selected;
            showPendingRestore();
            return;
        }
        if(request==BACKUP) {
            backupPickerOpen=false;
            Uri selected=data==null?null:data.getData();
            if(result!=RESULT_OK){
                clearBackup();
                status.setText("Copia cancelada.");
            } else if(pendingBackup==null){
                status.setText(BACKUP_RETRY);
            } else if(selected==null||!"content".equals(selected.getScheme())){
                clearBackup();
                status.setText("Android no entregó un destino válido para la copia.");
            } else {
                pendingBackupFile=selected;
                advanceBackup();
            }
            return;
        }
        if(result!=RESULT_OK||data==null||data.getData()==null||busy)return;
        Uri uri=data.getData();
        if(!"content".equals(uri.getScheme()))return;
        if(request==VIEW_TXT||request==VIEW_PDF||request==VIEW_IMAGE||request==VIEW_DOCX){readLocalPreview(request,uri);}
        else if(request==MODEL) {status.setText("Verificando y copiando el modelo…");runTask(()->importModel(uri));}
        else if(request==PDF||request==IMAGE) {
            status.setText("Leyendo texto en el móvil…");
            runTask(()->showMedia(request==PDF?LocalMedia.readPdf(getApplicationContext(),uri):
                                                   LocalMedia.readImage(getApplicationContext(),uri)));
        }
        else if(request==TXT) runTask(()->{
            final LocalMedia.ReadResult document;
            try{document=LocalMedia.readText(getApplicationContext(),uri);}
            catch(IOException failure){throw new LocalProblem(failure.getMessage()==null?"No pude leer el TXT local.":failure.getMessage());}
            runOnUiThread(()->{if(!isDestroyed())appendPrivateDraft(document.text);});
        });
    }

    private void importModel(Uri uri)throws Exception {
        if(expectsBundledModel())throw new LocalProblem(BUNDLE_UNAVAILABLE);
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
    private void appendPrivateDraft(String text) {
        String before=prompt.getText().toString();
        appendDraft(text);
        if(!before.equals(prompt.getText().toString())) draftHasAttachment=true;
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
        stopVoice();
        dictation.start();
    }
    @Override public void onRequestPermissionsResult(int code,String[] requested,int[] grants){
        super.onRequestPermissionsResult(code,requested,grants);
        if(code==MIC) status.setText(grants.length>0&&grants[0]==PackageManager.PERMISSION_GRANTED?
            "Micrófono habilitado. Pulsa Dictar para empezar.":"No se activó el micrófono.");
    }
    private void speak(){
        if(lastAnswer.isBlank()){status.setText("Todavía no hay una respuesta para leer.");return;}
        playVoice(lastAnswer,false);
    }

    private UtteranceProgressListener voiceListener(){
        return new UtteranceProgressListener(){
            @Override public void onStart(String id){voiceUi.post(()->{
                if(!isDestroyed()&&playback.current(id))status.setText("Android está reproduciendo la voz local…");
            });}
            @Override public void onDone(String id){voiceUi.post(()->finishVoice(id,true));}
            @Override public void onError(String id){voiceUi.post(()->finishVoice(id,false));}
            @Override public void onError(String id,int error){voiceUi.post(()->finishVoice(id,false));}
            @Override public void onStop(String id,boolean interrupted){voiceUi.post(()->finishVoice(id,false));}
        };
    }

    private void finishVoice(String id,boolean completed){
        if(isDestroyed())return;
        LunaPlayback.Result result=playback.finish(id,completed);
        if(result==null)return;
        clearVoiceDeadline();
        if(result.next()!=null){
            enqueueVoice(result.next());
        }else if(result.complete()&&result.kind()==LunaPlayback.Kind.TEST){
            status.setText("Android terminó la prueba. Comprueba si oíste «Prueba de voz: siete».");
        }else status.setText(result.complete()?"Android terminó de leer la respuesta.":"Android no completó la voz.");
    }

    private void clearVoiceDeadline(){
        if(voiceDeadline!=null)voiceUi.removeCallbacks(voiceDeadline);
        voiceDeadline=null;
    }

    private void stopVoice(){
        clearVoiceDeadline();
        playback.cancel();
        if(tts!=null)tts.stop();
    }

    private void playVoice(String text,boolean test){
        if(!voiceReady||tts==null){status.setText("Android aún no tiene disponible la voz local.");return;}
        stopVoice();
        dictation.stop();
        var voices=tts.getVoices();
        for(Voice voice:voices==null?java.util.Collections.<Voice>emptySet():voices){
            if(!voice.isNetworkConnectionRequired()&&voice.getLocale().getLanguage().equals("es")&&
                (voice.getFeatures()==null||!voice.getFeatures().contains(TextToSpeech.Engine.KEY_FEATURE_NOT_INSTALLED)) &&
                tts.setVoice(voice)==TextToSpeech.SUCCESS){
                try{
                    int limit=Math.min(1200,TextToSpeech.getMaxSpeechInputLength());
                    enqueueVoice(playback.begin(test?LunaPlayback.Kind.TEST:LunaPlayback.Kind.REPLY,text,limit));
                }catch(IllegalArgumentException tooLong){
                    status.setText("No se pudo preparar la respuesta completa para leerla.");
                }
                return;
            }
        }
        status.setText("No hay una voz española instalada sin Internet.");
    }

    private void enqueueVoice(LunaPlayback.Part part){
        String id=part.id();
        if(tts.speak(part.text(),TextToSpeech.QUEUE_FLUSH,null,id)!=TextToSpeech.SUCCESS){
            finishVoice(id,false);
            return;
        }
        boolean test=part.kind()==LunaPlayback.Kind.TEST;
        status.setText(test?"Prueba en cola. Escucha el altavoz.":
            "Lectura local: parte "+part.index()+" de "+part.total()+".");
        voiceDeadline=()->{
            if(!playback.current(id)||isDestroyed())return;
            stopVoice();
            status.setText("Android no confirmó que terminara la voz.");
        };
        voiceUi.postDelayed(voiceDeadline,test?12_000:150_000);
    }
    @Override protected void onSaveInstanceState(Bundle out){
        // Persist only an opaque cache handle, never draft text or image bytes.
        if(pendingCamera!=null) out.putString(CAMERA_PENDING,pendingCamera.token());
        if(pendingRestoreFile!=null||(restorePasswordDialog!=null&&restorePasswordDialog.isShowing()))
            out.putBoolean(RESTORE_PROMPT_INTERRUPTED,true);
        if(pendingBackup!=null||backupPickerOpen||
            (archivePasswordDialog!=null&&archivePasswordDialog!=restorePasswordDialog&&archivePasswordDialog.isShowing()))
            out.putBoolean(BACKUP_INTERRUPTED,true);
        super.onSaveInstanceState(out);
    }
    @Override protected void onPostResume(){
        super.onPostResume();restoreForeground=true;showPendingRestore();advanceBackup();
    }
    @Override protected void onPause(){restoreForeground=false;localPreviewGeneration++;closeLocalPreview();super.onPause();}
    @Override protected void onStart(){super.onStart();modelForeground=true;refreshDownload();}
    @Override protected void onStop(){modelForeground=false;modelUi.removeCallbacks(modelTick);dictation.stop();stopVoice();super.onStop();}
    @Override protected void onDestroy(){
        if(submitStop!=null&&submitStop.request())engine.cancel();
        if(isFinishing()) discardCamera();
        closeLocalPreview();
        pendingRestoreFile=null;
        if(archivePasswordDialog!=null)archivePasswordDialog.dismiss();
        clearBackup();
        voiceUi.removeCallbacksAndMessages(null);
        if(tts!=null)tts.shutdown();
        WORK.execute(()->{engine.close();store.close();});
        super.onDestroy();
    }
}
