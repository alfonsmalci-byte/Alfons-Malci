package org.alfonsmalci.luna;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.content.SharedPreferences;
import android.database.Cursor;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.BatteryManager;
import android.os.Bundle;
import android.os.PowerManager;
import android.speech.RecognitionListener;
import android.speech.RecognizerIntent;
import android.speech.SpeechRecognizer;
import android.speech.tts.TextToSpeech;
import android.text.InputFilter;
import android.text.InputType;
import android.view.View;
import android.view.WindowInsets;
import android.widget.*;
import java.io.File;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.Locale;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import org.json.JSONArray;
import org.json.JSONObject;

public final class Main extends Activity {
    private static final int PAPER = Color.rgb(16, 18, 32);
    private static final int CARD = Color.rgb(30, 34, 55);
    private static final int MILK = Color.rgb(244, 241, 255);
    private static final int LILAC = Color.rgb(194, 172, 255);
    private static final int CHAT = 0, HISTORY = 1, MODELS = 2, TOOLS = 3, SETTINGS = 4;
    private static final int IMPORT_MODEL = 1, EXPORT = 2, RESTORE = 3, DOCUMENT = 4, PHOTO = 5, MICROPHONE = 6, CAMERA = 7, UPDATE = 8;

    private Store store;
    private Vault vault;
    private SharedPreferences preferences;
    private final ExecutorService worker = Executors.newSingleThreadExecutor();
    private LinearLayout root, body;
    private ScrollView scroll;
    private EditText composer;
    private TextToSpeech speaker;
    private SpeechRecognizer recognizer;
    private boolean voiceReady, busy, inference, destroyed;
    private volatile boolean canceled;
    private long chat, activeRequest;
    private int tab;
    private String draft = "", feedback = "", attachment = "";
    private android.graphics.Bitmap picture;

    @Override public void onCreate(Bundle saved) {
        super.onCreate(saved);
        store = new Store(this);
        vault = new Vault(this);
        preferences = getSharedPreferences("settings", MODE_PRIVATE);
        chat = preferences.getLong("chat", 0);
        if (saved != null) {
            tab = saved.getInt("tab");
            draft = saved.getString("draft", "");
            attachment = saved.getString("attachment", "");
        }
        speaker = new TextToSpeech(this, status -> voiceReady = status == TextToSpeech.SUCCESS);
        render();
    }

    @Override protected void onSaveInstanceState(Bundle state) {
        captureDraft();
        state.putInt("tab", tab);
        state.putString("draft", draft);
        state.putString("attachment", attachment);
        super.onSaveInstanceState(state);
    }

    @Override protected void onDestroy() {
        destroyed = true;
        if (inference) Engine.cancel(activeRequest);
        worker.shutdownNow();
        if (recognizer != null) recognizer.destroy();
        if (speaker != null) speaker.shutdown();
        super.onDestroy();
    }

    @Override public void onTrimMemory(int level) {
        super.onTrimMemory(level);
        if (level == TRIM_MEMORY_RUNNING_CRITICAL && inference) stop();
    }

    private int dp(float value) { return Math.round(value * getResources().getDisplayMetrics().density); }

    private GradientDrawable background(int color, int radius) {
        GradientDrawable shape = new GradientDrawable();
        shape.setColor(color);
        shape.setCornerRadius(dp(radius));
        return shape;
    }

    private LinearLayout column() {
        LinearLayout layout = new LinearLayout(this);
        layout.setOrientation(LinearLayout.VERTICAL);
        return layout;
    }

    private LinearLayout row() {
        LinearLayout layout = new LinearLayout(this);
        layout.setOrientation(LinearLayout.HORIZONTAL);
        return layout;
    }

    private TextView label(String value, int size, int color) {
        TextView view = new TextView(this);
        view.setText(value);
        view.setTextSize(size);
        view.setTextColor(color);
        view.setPadding(dp(8), dp(6), dp(8), dp(6));
        return view;
    }

    private Button button(String text, Runnable action) {
        Button view = new Button(this);
        view.setText(text);
        view.setAllCaps(false);
        view.setTextColor(MILK);
        view.setOnClickListener(v -> action.run());
        return view;
    }

    private void addButton(LinearLayout layout, String text, Runnable action) { layout.addView(button(text, action)); }

    private EditText field(String hint, String initial, int lines) {
        EditText text = new EditText(this);
        text.setHint(hint);
        text.setText(initial);
        text.setTextColor(MILK);
        text.setMaxLines(lines);
        text.setInputType(InputType.TYPE_CLASS_TEXT | (lines > 1 ? InputType.TYPE_TEXT_FLAG_MULTI_LINE : 0));
        return text;
    }

    private void captureDraft() { if (composer != null) draft = composer.getText().toString(); }

    private void tab(int next) {
        captureDraft();
        tab = next;
        render();
    }

    private void render() {
        composer = null;
        root = column();
        root.setBackgroundColor(PAPER);
        root.setOnApplyWindowInsetsListener((view, insets) -> {
            android.graphics.Insets edges = insets.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout() | WindowInsets.Type.ime());
            root.setPadding(edges.left, edges.top, edges.right, edges.bottom);
            return insets;
        });
        TextView title = label("LUNA AI AUTÓNOMA", 19, MILK);
        title.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        root.addView(title);
        if (busy || !feedback.isEmpty()) {
            TextView status = label(feedback, 13, LILAC);
            status.setId(101);
            status.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
            root.addView(status);
        }
        scroll = new ScrollView(this);
        scroll.setFillViewport(tab == CHAT);
        body = column();
        body.setPadding(dp(12), dp(12), dp(12), dp(12));
        scroll.addView(body);
        root.addView(scroll, new LinearLayout.LayoutParams(-1, 0, 1));
        switch (tab) {
            case CHAT -> showChat();
            case HISTORY -> showHistory();
            case MODELS -> showModels();
            case TOOLS -> showTools();
            case SETTINGS -> showSettings();
        }
        LinearLayout nav = row();
        String[] links = {"Chat", "Historial", "Modelos", "Herram.", "Ajustes"};
        for (int i = 0; i < links.length; i++) {
            int destination = i;
            Button link = button(links[i], () -> tab(destination));
            if (i == TOOLS) link.setContentDescription("Aplicaciones y herramientas");
            link.setTextColor(i == tab ? LILAC : MILK);
            link.setTextSize(11);
            link.setPadding(0, 0, 0, 0);
            link.setMinimumWidth(0);
            link.setMinWidth(0);
            nav.addView(link, new LinearLayout.LayoutParams(0, dp(52), 1));
        }
        root.addView(nav);
        setContentView(root);
        root.requestApplyInsets();
        if (tab == CHAT) scroll.post(() -> scroll.fullScroll(View.FOCUS_DOWN));
    }

    private void heading(String text) {
        TextView title = label(text, 21, LILAC);
        title.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        body.addView(title);
    }

    private void paragraph(String text) { body.addView(label(text, 15, MILK)); }

    private void inline(String message) {
        feedback = message;
        TextView status = root.findViewById(101);
        if (status != null) status.setText(message);
    }

    private void showChat() {
        if (chat == 0) paragraph("Escribe un mensaje. Puedes preparar el modelo desde Modelos.");
        if (chat != 0) {
            try (Cursor cursor = store.messages(chat, 60)) {
                while (cursor.moveToNext()) {
                    String role = cursor.getString(0);
                    String text = cursor.getString(1);
                    TextView card = label(role + "\n" + text, 16, MILK);
                    card.setTextIsSelectable(true);
                    card.setBackground(background(role.equals("Tú") ? Color.rgb(47, 43, 74) : CARD, 14));
                    LinearLayout.LayoutParams margin = new LinearLayout.LayoutParams(-1, -2);
                    margin.bottomMargin = dp(8);
                    body.addView(card, margin);
                    if (role.equals("Luna")) addButton(body, "Escuchar", () -> speak(text));
                    if (role.equals("Herramienta")) {
                        var links = Net.links(text);
                        if (!links.isEmpty()) addButton(body, "Leer enlace", () -> {
                            String[] options = links.toArray(new String[0]);
                            new AlertDialog.Builder(this).setTitle("Enlaces HTTPS").setItems(options,
                                (dialog, position) -> confirmPage(options[position])).show();
                        });
                    }
                }
            }
        }
        if (picture != null) {
            ImageView image = new ImageView(this);
            image.setContentDescription("Imagen adjunta");
            image.setImageBitmap(picture);
            image.setAdjustViewBounds(true);
            image.setMaxHeight(dp(160));
            body.addView(image);
            addButton(body, "Quitar imagen", () -> { captureDraft(); picture = null; render(); });
        }
        LinearLayout actions = row();
        addButton(actions, "Nuevo", () -> { if (!idle()) return; setChat(0); draft = ""; attachment = ""; picture = null; render(); });
        addButton(actions, recognizer == null ? "Dictar" : "Parar dictado", () -> {
            if (recognizer == null) dictate();
            else recognizer.stopListening();
        });
        addButton(actions, "Adjuntar", this::attach);
        if (inference) addButton(actions, "Detener", this::stop);
        root.addView(actions);
        if (!attachment.isEmpty()) addButton(root, "Documento listo · Quitar", () -> { captureDraft(); attachment = ""; render(); });
        LinearLayout input = row();
        composer = field("Mensaje", draft, 4);
        composer.setFilters(new InputFilter[]{new InputFilter.LengthFilter(2400)});
        input.addView(composer, new LinearLayout.LayoutParams(0, -2, 1));
        addButton(input, "Enviar", this::send);
        root.addView(input);
    }

    private void setChat(long id) { chat = id; preferences.edit().putLong("chat", id).apply(); }

    private long ensureChat(String title) {
        if (chat == 0) setChat(store.create(Store.shorten(title.strip(), 47)));
        return chat;
    }

    private boolean idle() {
        if (busy) Toast.makeText(this, "Hay una operación en curso.", Toast.LENGTH_SHORT).show();
        return !busy;
    }

    @FunctionalInterface interface Job { String run() throws Exception; }

    private void job(String title, Job job) {
        captureDraft();
        busy = true;
        feedback = title;
        render();
        worker.execute(() -> {
            String result;
            try { result = job.run(); }
            catch (Exception | LinkageError error) {
                result = error instanceof IOException || error instanceof IllegalArgumentException || error instanceof LinkageError
                    ? "Error · " + Store.shorten(String.valueOf(error.getMessage()), 260)
                    : "Error · " + error.getClass().getSimpleName();
            }
            String status = result;
            runOnUiThread(() -> {
                if (destroyed) return;
                captureDraft();
                busy = false;
                inference = false;
                feedback = status;
                render();
            });
        });
    }

    private void send() {
        if (!idle()) return;
        captureDraft();
        String prompt = draft.strip();
        if (prompt.isEmpty()) return;
        if (prompt.startsWith("/recordar ") || prompt.toLowerCase(Locale.ROOT).startsWith("recuerda que ")) {
            String note = prompt.substring(prompt.indexOf(' ') + 1).strip();
            if (note.isEmpty()) return;
            if (note.toLowerCase(Locale.ROOT).startsWith("que ")) note = note.substring(4);
            store.remember(note);
            long id = ensureChat(prompt);
            store.message(id, "Tú", prompt);
            store.message(id, "Luna", "Guardé la nota en la memoria local.");
            draft = "";
            render();
            return;
        }
        String normalized = prompt.toLowerCase(Locale.ROOT);
        if (normalized.startsWith("busca en internet ")) { search(prompt.substring(18).strip()); return; }
        if (normalized.startsWith("lee https://")) { confirmPage(prompt.substring(4).strip()); return; }
        if (prompt.startsWith("/buscar ")) { search(prompt.substring(8).strip()); return; }
        if (prompt.startsWith("/leer ")) { confirmPage(prompt.substring(6).strip()); return; }
        if (normalized.equals("/memoria")) {
            draft = "";
            tab = HISTORY;
            render();
            return;
        }
        if (normalized.equals("/diagnostico") || normalized.equals("/diagnóstico")) {
            draft = "";
            tab = SETTINGS;
            render();
            return;
        }
        if (normalized.startsWith("usa ") && routeNamedTool(prompt.substring(4))) return;
        File model = activeModel();
        if (model == null) { choose("Preparar el modelo", "Descargar el modelo recomendado para este teléfono.", () -> download(Models.recommended(this))); return; }
        String problem = resourceProblem(model);
        if (problem != null) { showMessage(problem); return; }
        if (picture != null) { showMessage("La imagen está disponible para vista previa. Quita la imagen para continuar con inferencia de texto."); return; }
        try { activeRequest = Engine.start(); }
        catch (LinkageError error) { showMessage("El motor no está disponible para la arquitectura del dispositivo."); return; }
        long request = activeRequest;
        long id = ensureChat(prompt);
        String history = store.context(id);
        String document = attachment;
        store.message(id, "Tú", prompt + (document.isEmpty() ? "" : "\n[Documento adjunto]"));
        draft = "";
        composer.setText("");
        attachment = "";
        canceled = false;
        inference = true;
        PowerManager power = getSystemService(PowerManager.class);
        int threads = power.isPowerSaveMode() ? 1 : Math.min(3, Runtime.getRuntime().availableProcessors());
        int tokens = power.isPowerSaveMode() ? 160 : 300;
        job("Generando en el teléfono…", () -> {
            java.util.concurrent.atomic.AtomicBoolean overheated = new java.util.concurrent.atomic.AtomicBoolean();
            PowerManager.OnThermalStatusChangedListener thermal = status -> {
                if (status >= PowerManager.THERMAL_STATUS_SEVERE) {
                    overheated.set(true);
                    Engine.cancel(request);
                }
            };
            power.addThermalStatusListener(thermal);
            try {
                String input = document.isEmpty() ? prompt : prompt + "\n\nDocumento:\n" + document;
                String answer = Engine.answer(model.getPath(), history, input, threads, tokens, request).strip();
                if (!answer.isEmpty()) store.message(id, "Luna", answer);
                if (overheated.get()) return "Generación detenida por temperatura.";
                if (canceled) return "Generación detenida.";
                return answer.isEmpty() ? "El modelo no devolvió texto." : "";
            } finally { power.removeThermalStatusListener(thermal); }
        });
    }

    private void stop() { canceled = true; Engine.cancel(activeRequest); inline("Deteniendo…"); }

    private void showHistory() {
        heading("Conversaciones");
        try (Cursor cursor = store.chats()) {
            while (cursor.moveToNext()) {
                long id = cursor.getLong(0);
                String title = cursor.getString(1);
                LinearLayout item = row();
                item.addView(button(title, () -> {
                    if (!idle()) return;
                    setChat(id); draft = ""; attachment = ""; picture = null; tab = CHAT; render();
                }), new LinearLayout.LayoutParams(0, -2, 1));
                addButton(item, "Borrar", () -> choose("Borrar conversación", title, () -> {
                    if (!idle()) return;
                    store.remove("chats", id); if (chat == id) setChat(0); render();
                }));
                body.addView(item);
            }
        }
        heading("Memoria local");
        addButton(body, "Añadir nota", () -> ask("Nueva nota", "Texto", "", text -> {
            if (!text.isBlank()) { store.remember(text); render(); }
        }));
        try (Cursor cursor = store.notes()) {
            while (cursor.moveToNext()) {
                long id = cursor.getLong(0);
                String note = cursor.getString(1);
                paragraph(note);
                addButton(body, "Borrar nota", () -> choose("Borrar nota", note, () -> { store.remove("memory", id); render(); }));
            }
        }
    }

    private File activeModel() {
        String name = preferences.getString("model", "");
        if (name.isEmpty()) return null;
        File file = new File(getFilesDir(), name);
        return file.isFile() ? file : null;
    }

    private String resourceProblem(File model) {
        var memory = Models.memory(this);
        long minimum = model.length() * 6 / 5 + 256 * Models.MIB;
        if (memory.lowMemory || memory.availMem < minimum) return "RAM física disponible insuficiente. Cierra otras aplicaciones o elige un modelo más pequeño.";
        PowerManager power = getSystemService(PowerManager.class);
        if (power.getCurrentThermalStatus() >= PowerManager.THERMAL_STATUS_SEVERE) return "El dispositivo está demasiado caliente para iniciar inferencia.";
        BatteryManager battery = getSystemService(BatteryManager.class);
        int percent = battery.getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY);
        if (!battery.isCharging() && percent >= 0 && percent < 8) return "Carga el dispositivo para iniciar inferencia.";
        return null;
    }

    private void showModels() {
        heading("Modelos locales");
        File model = activeModel();
        paragraph(model == null ? "Sin modelo activo" : "Activo · " + model.getName());
        Models.Model recommended = Models.recommended(this);
        addButton(body, "Preparar recomendado · " + recommended.size() + "B", () -> askDownload(recommended));
        for (Models.Model item : new Models.Model[]{Models.LIGHT, Models.LARGE}) {
            if (new File(getFilesDir(), item.name()).isFile()) {
                modelActions(item.name());
            } else {
                addButton(body, "Descargar " + item.size() + "B Q4 · " + item.bytes() / Models.MIB + " MiB", () -> askDownload(item));
            }
        }
        if (new File(getFilesDir(), "importado.gguf").isFile()) modelActions("importado.gguf");
        addButton(body, "Importar un GGUF", () -> {
            if (!idle()) return;
            choose("Importar modelo", "Elige un GGUF de una fuente de confianza. Si ya hay un modelo importado, se sustituirá.", () -> openDocument("*/*", IMPORT_MODEL));
        });
    }

    private void modelActions(String name) {
        addButton(body, "Activar " + name, () -> { if (idle()) { preferences.edit().putString("model", name).apply(); render(); } });
        addButton(body, "Eliminar " + name, () -> choose("Eliminar modelo", name, () -> {
            if (!idle()) return;
            if (!new File(getFilesDir(), name).delete()) { showMessage("No se pudo eliminar el modelo."); return; }
            if (preferences.getString("model", "").equals(name)) preferences.edit().remove("model").apply();
            render();
        }));
    }

    private void askDownload(Models.Model model) {
        if (idle()) choose("Descargar modelo", "Hugging Face · " + model.bytes() / Models.MIB + " MiB\n" + model.name(), () -> download(model));
    }

    private void download(Models.Model model) {
        if (!idle()) return;
        job("Descargando y verificando el modelo…", () -> {
            File target = new File(getFilesDir(), model.name());
            if (!target.isFile()) Models.download(this, model, target, progress ->
                runOnUiThread(() -> { if (!destroyed) inline("Descargando modelo · " + progress + "%"); }));
            preferences.edit().putString("model", model.name()).apply();
            return "Modelo listo para inferencia local.";
        });
    }

    private void showSettings() {
        heading("Diagnóstico");
        var memory = Models.memory(this);
        var stat = new android.os.StatFs(getFilesDir().getPath());
        int battery = getSystemService(BatteryManager.class).getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY);
        PowerManager power = getSystemService(PowerManager.class);
        paragraph("Android API " + android.os.Build.VERSION.SDK_INT + " · " + android.os.Build.SUPPORTED_ABIS[0]
            + "\nRAM física disponible · " + memory.availMem / Models.MIB + " de " + memory.totalMem / Models.MIB + " MiB"
            + "\nAlmacenamiento disponible · " + stat.getAvailableBytes() / Models.MIB + " MiB"
            + "\nBatería · " + (battery < 0 ? "desconocida" : battery + "%")
            + "\nEstado térmico Android · " + power.getCurrentThermalStatus()
            + "\nAhorro de batería · " + (power.isPowerSaveMode() ? "activado" : "desactivado"));
        File model = activeModel();
        if (model != null) {
            String result = resourceProblem(model);
            paragraph(result == null ? "El dispositivo cumple los límites para iniciar inferencia." : result);
        } else paragraph("Descarga o importa un GGUF para iniciar inferencia.");
        addButton(body, "Actualizar diagnóstico", this::render);
        addButton(body, "Huella de firma del APK", () -> {
            try {
                var info = getPackageManager().getPackageInfo(getPackageName(), android.content.pm.PackageManager.GET_SIGNING_CERTIFICATES);
                byte[] cert = info.signingInfo.getApkContentsSigners()[0].toByteArray();
                showMessage("SHA-256\n" + Models.hex(MessageDigest.getInstance("SHA-256").digest(cert)));
            } catch (Exception error) { showMessage("Firma no disponible."); }
        });
        heading("Actualizaciones");
        addButton(body, "Comprobar APK de actualización", () -> {
            if (idle()) openDocument("application/vnd.android.package-archive", UPDATE);
        });
        heading("Copia y recuperación");
        addButton(body, "Exportar conversaciones y memoria", () -> {
            if (!idle()) return;
            choose("Exportar copia", "El archivo JSON contiene tus conversaciones y notas en texto legible. Guárdalo en una ubicación privada.", () -> {
                Intent intent = new Intent(Intent.ACTION_CREATE_DOCUMENT).setType("application/json");
                intent.addCategory(Intent.CATEGORY_OPENABLE);
                intent.putExtra(Intent.EXTRA_TITLE, "luna-copia.json");
                launch(intent, EXPORT);
            });
        });
        addButton(body, "Restaurar conversaciones y memoria", () -> {
            if (!idle()) return;
            choose("Restaurar copia", "Se añadirán las conversaciones y notas del archivo a las existentes.", () -> openDocument("application/json", RESTORE));
        });
    }

    private void dictate() {
        if (!idle() || recognizer != null) return;
        if (!SpeechRecognizer.isOnDeviceRecognitionAvailable(this)) {
            showMessage("El dispositivo necesita un servicio Android de reconocimiento de voz en el dispositivo.");
            return;
        }
        if (checkSelfPermission(android.Manifest.permission.RECORD_AUDIO) != android.content.pm.PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[]{android.Manifest.permission.RECORD_AUDIO}, MICROPHONE);
            return;
        }
        startDictation();
    }

    @Override public void onRequestPermissionsResult(int code, String[] permissions, int[] grants) {
        super.onRequestPermissionsResult(code, permissions, grants);
        if (code != MICROPHONE) return;
        if (grants.length > 0 && grants[0] == android.content.pm.PackageManager.PERMISSION_GRANTED) dictate();
        else showMessage("Permite el micrófono para dictar un mensaje.");
    }

    private void startDictation() {
        captureDraft();
        try {
            recognizer = SpeechRecognizer.createOnDeviceSpeechRecognizer(this);
        } catch (RuntimeException error) {
            showMessage("No se pudo iniciar el reconocedor de voz local.");
            return;
        }
        feedback = "Escuchando en el teléfono…";
        render();
        recognizer.setRecognitionListener(new RecognitionListener() {
            @Override public void onReadyForSpeech(Bundle params) {}
            @Override public void onBeginningOfSpeech() {}
            @Override public void onRmsChanged(float rms) {}
            @Override public void onBufferReceived(byte[] buffer) {}
            @Override public void onEndOfSpeech() {}
            @Override public void onPartialResults(Bundle partial) {}
            @Override public void onEvent(int type, Bundle params) {}
            @Override public void onError(int error) {
                finishDictation("", "El reconocedor local no pudo dictar (código " + error + "). Revisa el idioma de voz instalado.");
            }
            @Override public void onResults(Bundle results) {
                ArrayList<String> words = results.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION);
                finishDictation(words == null || words.isEmpty() ? "" : words.get(0), "");
            }
        });
        Intent intent = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH)
            .putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
            .putExtra(RecognizerIntent.EXTRA_PREFER_OFFLINE, true)
            .putExtra(RecognizerIntent.EXTRA_LANGUAGE, "es");
        try { recognizer.startListening(intent); }
        catch (RuntimeException error) { finishDictation("", "No se pudo iniciar el dictado local."); }
    }

    private void finishDictation(String words, String status) {
        if (destroyed || recognizer == null) return;
        recognizer.destroy();
        recognizer = null;
        captureDraft();
        if (!words.isBlank()) draft = (draft + " " + words).strip();
        feedback = status;
        render();
    }

    private void speak(String text) {
        if (!voiceReady) { showMessage("El motor de voz de Android no está disponible."); return; }
        speaker.setLanguage(Locale.forLanguageTag("es"));
        var voices = speaker.getVoices();
        var voice = voices == null ? null : voices.stream()
            .filter(item -> item.getLocale().getLanguage().equals("es") && !item.isNetworkConnectionRequired())
            .findFirst().orElse(null);
        if (voice == null) { showMessage("Instala una voz local en los ajustes de síntesis de voz de Android."); return; }
        speaker.setVoice(voice);
        speaker.speak(Store.shorten(text, 3900), TextToSpeech.QUEUE_FLUSH, null, "luna");
    }

    private void attach() {
        if (!idle()) return;
        String[] options = {"Documento de texto", "Imagen", "Cámara"};
        new AlertDialog.Builder(this).setTitle("Adjuntar").setItems(options, (dialog, position) -> {
            if (position == 0) openDocument("text/*", DOCUMENT);
            if (position == 1) openDocument("image/*", PHOTO);
            if (position == 2) launch(new Intent(android.provider.MediaStore.ACTION_IMAGE_CAPTURE), CAMERA);
        }).show();
    }

    private void openDocument(String mime, int request) {
        Intent intent = new Intent(Intent.ACTION_OPEN_DOCUMENT).setType(mime);
        intent.addCategory(Intent.CATEGORY_OPENABLE);
        launch(intent, request);
    }

    private void launch(Intent intent, int request) {
        try { startActivityForResult(intent, request); }
        catch (android.content.ActivityNotFoundException error) { showMessage("Android no encontró una aplicación compatible con esta acción."); }
    }

    @Override protected void onActivityResult(int request, int result, Intent data) {
        super.onActivityResult(request, result, data);
        if (result != RESULT_OK || data == null || !idle()) return;
        captureDraft();
        if (request == CAMERA) {
            if (data.getExtras() != null) picture = data.getExtras().getParcelable("data", android.graphics.Bitmap.class);
            render();
            return;
        }
        Uri uri = data.getData();
        if (uri == null) return;
        switch (request) {
            case IMPORT_MODEL -> job("Importando GGUF…", () -> {
                try (var input = getContentResolver().openInputStream(uri)) {
                    if (input == null) throw new IOException("No se pudo abrir el modelo.");
                    Models.copy(this, input, new File(getFilesDir(), "importado.gguf"), 1800 * Models.MIB, null, value -> {});
                }
                preferences.edit().putString("model", "importado.gguf").apply();
                return "Modelo importado.";
            });
            case EXPORT -> job("Exportando copia…", () -> {
                byte[] bytes = store.backup().toString().getBytes(StandardCharsets.UTF_8);
                if (bytes.length > 8 * Models.MIB) throw new IOException("La copia excede el límite de 8 MiB.");
                try (var output = getContentResolver().openOutputStream(uri, "wt")) {
                    if (output == null) throw new IOException("No se pudo abrir el destino.");
                    output.write(bytes);
                }
                return "Copia exportada.";
            });
            case RESTORE -> job("Restaurando copia…", () -> {
                store.restore(new JSONObject(Net.read(getContentResolver().openInputStream(uri), 8 * 1024 * 1024)));
                return "Copia restaurada.";
            });
            case DOCUMENT -> job("Leyendo documento…", () -> {
                attachment = Store.shorten(Net.read(getContentResolver().openInputStream(uri), 256 * 1024), 1700);
                return "Documento preparado.";
            });
            case UPDATE -> job("Comprobando identidad, firma y versión…", () -> {
                long version = Updates.verify(this, uri);
                runOnUiThread(() -> {
                    if (destroyed) return;
                    choose("Instalar actualización", "APK verificado · versión " + version + "\nAndroid confirmará la instalación.", () -> {
                        try { startActivity(Updates.installer(this)); }
                        catch (SecurityException | android.content.ActivityNotFoundException error) {
                            showMessage("Habilita la instalación de APK desde Luna en los ajustes de Android.");
                        }
                    });
                });
                return "APK de actualización verificado.";
            });
            case PHOTO -> job("Abriendo imagen…", () -> {
                picture = android.graphics.ImageDecoder.decodeBitmap(
                    android.graphics.ImageDecoder.createSource(getContentResolver(), uri),
                    (decoder, info, source) -> {
                        int width = info.getSize().getWidth(), height = info.getSize().getHeight();
                        double scale = Math.min(1.0, 900.0 / Math.max(width, height));
                        decoder.setTargetSize(Math.max(1, (int) (width * scale)), Math.max(1, (int) (height * scale)));
                    });
                return "Vista previa de imagen.";
            });
        }
    }

    private void showMessage(String message) { new AlertDialog.Builder(this).setMessage(message).setPositiveButton("Cerrar", null).show(); }

    private void choose(String title, String message, Runnable action) {
        new AlertDialog.Builder(this).setTitle(title).setMessage(message).setNegativeButton("Cancelar", null)
            .setPositiveButton("Autorizar", (dialog, which) -> action.run()).show();
    }

    private void ask(String title, String hint, String value, java.util.function.Consumer<String> action) {
        EditText text = field(hint, value, 5);
        new AlertDialog.Builder(this).setTitle(title).setView(text).setNegativeButton("Cancelar", null)
            .setPositiveButton("Aceptar", (dialog, which) -> action.accept(text.getText().toString())).show();
    }

    private void showTools() {
        heading("Aplicaciones y herramientas");
        addButton(body, "Buscar en Internet", () -> ask("Buscar en Internet", "Consulta", "", this::search));
        addButton(body, "Leer página HTTPS", () -> ask("Leer página", "URL HTTPS", "", this::confirmPage));
        addButton(body, "Añadir integración", () -> new AlertDialog.Builder(this).setTitle("Tipo de integración")
            .setItems(Net.TYPES, (dialog, index) -> editIntegration(-1, index, new JSONObject())).show());
        try {
            JSONArray entries = vault.all();
            if (entries.length() == 0) paragraph("Puedes configurar un servicio externo cuando lo necesites.");
            for (int i = 0; i < entries.length(); i++) {
                int index = i;
                JSONObject entry = entries.getJSONObject(i);
                boolean enabled = entry.getBoolean("enabled");
                String name = entry.getString("name");
                paragraph(name + " · " + (enabled ? "Conectada" : "Desconectada"));
                LinearLayout actions = row();
                addButton(actions, "Editar", () -> editIntegration(index, entry.optInt("type"), entry));
                addButton(actions, enabled ? "Desconectar" : "Conectar", () -> toggle(index));
                addButton(actions, "Quitar", () -> choose("Eliminar integración", name, () -> erase(index)));
                body.addView(actions);
                if (enabled) addButton(body, "Usar " + name, () -> useTool(entry));
            }
        } catch (Exception error) { paragraph("No se pudo abrir la configuración cifrada."); }
        heading("Android");
        addButton(body, "Compartir texto", () -> ask("Compartir con otra app", "Texto", "", text -> {
            if (text.isBlank()) return;
            Intent share = new Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_TEXT, text);
            startActivity(Intent.createChooser(share, "Compartir desde Luna"));
        }));
    }

    private void editIntegration(int index, int type, JSONObject existing) {
        if (!idle()) return;
        LinearLayout form = column();
        ScrollView panel = new ScrollView(this);
        panel.addView(form);
        EditText name = field("Nombre", existing.optString("name", Net.TYPES[type]), 1);
        EditText url = field("URL HTTPS", existing.optString("url", Net.URLS[type]), 2);
        String defaultHeader = switch (type) { case 4 -> "x-goog-api-key"; case 9 -> "X-Subscription-Token"; default -> "Authorization"; };
        EditText header = field("Cabecera de autenticación", existing.optString("header", defaultHeader), 1);
        EditText secret = field("Clave o token", existing.optString("secret"), 1);
        secret.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_PASSWORD);
        if (type != 4 && type != 9) form.addView(label("Para Authorization usa Bearer seguido de un espacio y tu token.", 13, LILAC));
        EditText model = field("Modelo", existing.optString("model", switch (type) {
            case 3 -> "llama-3.1-8b-instant";
            case 5 -> "llama3.1-8b";
            default -> "";
        }), 2);
        for (View input : new View[]{name, url, header, secret}) form.addView(input);
        if (type == 3 || type == 5 || type == 6 || type == 7) form.addView(model);
        AlertDialog editor = new AlertDialog.Builder(this).setTitle(Net.TYPES[type]).setView(panel)
            .setNegativeButton("Cancelar", null).setPositiveButton("Guardar", null).create();
        editor.setOnShowListener(dialog -> editor.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener(v -> {
            try {
                String title = name.getText().toString().strip();
                String address = url.getText().toString().strip();
                String key = header.getText().toString().strip();
                String value = secret.getText().toString().strip();
                Net.address(address);
                if (title.isEmpty()) throw new IllegalArgumentException("Introduce un nombre.");
                if (!value.isEmpty() && (!key.matches("[A-Za-z0-9-]+") ||
                    !key.equalsIgnoreCase("Authorization") && !key.equalsIgnoreCase("apikey") &&
                    !key.toLowerCase(Locale.ROOT).startsWith("x-"))) {
                    throw new IllegalArgumentException("Usa Authorization, apikey o una cabecera X-.");
                }
                if (value.contains("\n") || value.contains("\r")) throw new IllegalArgumentException("Token inválido.");
                JSONArray entries = vault.all();
                JSONObject entry = new JSONObject().put("name", title).put("url", address).put("type", type)
                    .put("header", key).put("secret", value).put("model", model.getText().toString().strip())
                    .put("enabled", existing.optBoolean("enabled"));
                if (index < 0) entries.put(entry); else entries.put(index, entry);
                vault.save(entries);
                editor.dismiss();
                render();
            } catch (Exception error) {
                showMessage(error instanceof IllegalArgumentException ? String.valueOf(error.getMessage()) : "No se pudo guardar la integración.");
            }
        }));
        editor.show();
    }

    private void toggle(int index) {
        if (!idle()) return;
        try {
            JSONArray entries = vault.all();
            JSONObject entry = entries.getJSONObject(index);
            entry.put("enabled", !entry.getBoolean("enabled"));
            vault.save(entries);
            render();
        } catch (Exception error) { showMessage("No se pudo actualizar la integración."); }
    }

    private void erase(int index) {
        if (!idle()) return;
        try {
            JSONArray entries = vault.all();
            entries.remove(index);
            vault.save(entries);
            render();
        } catch (Exception error) { showMessage("No se pudo eliminar la integración."); }
    }

    private boolean routeNamedTool(String instruction) {
        try {
            JSONArray entries = vault.all();
            String normalized = instruction.toLowerCase(Locale.ROOT);
            for (int i = 0; i < entries.length(); i++) {
                JSONObject entry = entries.getJSONObject(i);
                if (!entry.getBoolean("enabled")) continue;
                String name = entry.getString("name").toLowerCase(Locale.ROOT);
                if (normalized.equals(name)) { useTool(entry); return true; }
                String prefix = name + " para ";
                if (normalized.startsWith(prefix)) {
                    String input = instruction.substring(prefix.length()).strip();
                    int type = entry.getInt("type");
                    if (type >= 3 && type <= 9 && !input.isEmpty()) provider(entry, input);
                    else useTool(entry);
                    return true;
                }
            }
        } catch (Exception error) { showMessage("No se pudo abrir la configuración cifrada."); return true; }
        return false;
    }

    private void search(String query) {
        if (!idle() || query.isBlank()) return;
        try {
            JSONArray entries = vault.all();
            for (int i = 0; i < entries.length(); i++) {
                JSONObject entry = entries.getJSONObject(i);
                int type = entry.getInt("type");
                if (entry.getBoolean("enabled") && (type == 8 || type == 9)) { provider(entry, query); return; }
            }
        } catch (Exception error) { showMessage("No se pudo abrir la configuración cifrada."); return; }
        choose("Buscar en Wikipedia", "Consulta pública en es.wikipedia.org\n\n" + query,
            () -> result("Wikipedia · " + query, () -> Net.wikipedia(query)));
    }

    private void confirmPage(String url) {
        if (!idle()) return;
        try {
            Net.address(url);
            choose("Leer página", "GET\n" + url, () -> result("Página " + url, () -> Net.page(url)));
        } catch (IllegalArgumentException error) { showMessage(error.getMessage()); }
    }

    private void result(String title, Job call) {
        if (!idle()) return;
        long id = ensureChat(title);
        job("Consultando herramienta…", () -> {
            String content = call.run();
            store.message(id, "Herramienta", Store.shorten(title, 500) + "\n\n" + Store.shorten(content, 16000));
            runOnUiThread(() -> { if (!destroyed) tab = CHAT; });
            return "Resultado guardado en la conversación.";
        });
    }

    private void useTool(JSONObject entry) {
        if (!idle()) return;
        int type = entry.optInt("type");
        if (type == 2) { mcpTools(entry); return; }
        if (type == 1) { openApi(entry); return; }
        if (type >= 3 && type <= 9) {
            ask(entry.optString("name"), "Mensaje o consulta", "", text -> { if (!text.isBlank()) provider(entry, text); });
            return;
        }
        String[] methods = {"GET", "POST", "PUT", "DELETE"};
        new AlertDialog.Builder(this).setTitle("Método HTTP").setItems(methods, (dialog, index) -> {
            String method = methods[index];
            if (index == 0 || index == 3) approveRequest(entry, entry.optString("url"), method, null, false);
            else ask("Datos de la solicitud", "Objeto JSON", "{}", text -> {
                try { approveRequest(entry, entry.optString("url"), method, new JSONObject(text).toString(), false); }
                catch (Exception error) { showMessage("El cuerpo debe ser un objeto JSON válido."); }
            });
        }).show();
    }

    private void provider(JSONObject entry, String input) {
        try {
            String url = entry.getString("url");
            int type = entry.getInt("type");
            if (type == 9) {
                String separator = url.contains("?") ? "&" : "?";
                approveRequest(entry, url + separator + "q=" + java.net.URLEncoder.encode(input, "UTF-8") + "&count=5",
                    "GET", null, false);
                return;
            }
            JSONObject data = new JSONObject();
            if (type == 8) data.put("query", input).put("max_results", 5).put("search_depth", "basic");
            else if (type == 4) {
                JSONObject part = new JSONObject().put("text", input);
                data.put("contents", new JSONArray().put(new JSONObject().put("parts", new JSONArray().put(part))))
                    .put("generationConfig", new JSONObject().put("maxOutputTokens", 500));
            } else {
                String model = entry.optString("model");
                if (model.isBlank()) { showMessage("Configura el identificador de un modelo habilitado en tu cuenta."); return; }
                if (type == 6 && !model.endsWith(":free")) {
                    showMessage("En OpenRouter usa un modelo con sufijo :free.");
                    return;
                }
                data.put("model", model).put("max_tokens", 500)
                    .put("messages", new JSONArray().put(new JSONObject().put("role", "user").put("content", input)));
            }
            approveRequest(entry, url, "POST", data.toString(), type != 8);
        } catch (Exception error) { showMessage("No se pudo preparar la consulta."); }
    }

    private void approveRequest(JSONObject entry, String url, String method, String payload, boolean model) {
        String title = entry.optString("name");
        choose("Autorizar " + title, method + "\n" + url + (payload == null ? "" : "\n\n" + payload)
            + (!entry.optString("secret").isEmpty() ? "\n\nSe enviará la credencial configurada a ese destino." : "")
            + (entry.optInt("type") >= 3 && entry.optInt("type") <= 9
                ? "\n\nUsa una credencial limitada a la cuota gratuita de tu cuenta." : ""),
            () -> result(title, () -> {
                String response = request(entry, url, method, payload);
                if (!model) return response.isBlank() ? "El servidor confirmó la solicitud." : response;
                JSONObject json = new JSONObject(response);
                if (entry.optInt("type") == 4) {
                    var parts = json.getJSONArray("candidates").getJSONObject(0).getJSONObject("content").getJSONArray("parts");
                    StringBuilder text = new StringBuilder();
                    for (int i = 0; i < parts.length(); i++) text.append(parts.getJSONObject(i).optString("text"));
                    return text.toString();
                }
                return json.getJSONArray("choices").getJSONObject(0).getJSONObject("message").getString("content");
            }));
    }

    private static String request(JSONObject entry, String url, String method, String body) throws Exception {
        return Net.request(url, method, entry.optString("header"), entry.optString("secret"), body, "", false).body();
    }

    private void openApi(JSONObject entry) {
        String url = entry.optString("url");
        choose("Descubrir operaciones OpenAPI", "Descargar definición JSON desde\n" + url, () -> {
            if (!idle()) return;
            job("Leyendo definición OpenAPI…", () -> {
                JSONObject spec = new JSONObject(request(entry, url, "GET", null));
                if (!spec.optString("openapi").startsWith("3.")) throw new IOException("Se requiere una definición OpenAPI 3 en JSON.");
                JSONObject paths = spec.getJSONObject("paths");
                ArrayList<String> options = new ArrayList<>();
                paths.keys().forEachRemaining(path -> {
                    var endpoint = paths.optJSONObject(path);
                    if (path.startsWith("/") && !path.startsWith("//") && !path.contains("{")
                        && endpoint != null && endpoint.has("get") && options.size() < 80) options.add(path);
                });
                var origin = Net.address(url);
                String base = origin.getScheme() + "://" + origin.getRawAuthority();
                JSONArray servers = spec.optJSONArray("servers");
                if (servers != null && servers.length() > 0) {
                    String provided = servers.getJSONObject(0).optString("url");
                    if (!provided.isEmpty() && !provided.contains("{")) {
                        var candidate = origin.resolve(provided);
                        if ("https".equalsIgnoreCase(candidate.getScheme()) && origin.getHost().equalsIgnoreCase(candidate.getHost())
                            && candidate.getPort() == origin.getPort() && candidate.getUserInfo() == null
                            && candidate.getQuery() == null && candidate.getFragment() == null) base = candidate.toString();
                    }
                }
                String endpointBase = base.replaceFirst("/+$", "");
                runOnUiThread(() -> {
                    if (destroyed || options.isEmpty()) return;
                    new AlertDialog.Builder(this).setTitle("Operaciones GET")
                        .setItems(options.toArray(new String[0]), (dialog, selection) ->
                            approveRequest(entry, endpointBase + options.get(selection), "GET", null, false)).show();
                });
                return options.isEmpty() ? "No se encontraron operaciones GET sin parámetros de ruta." : "Operaciones disponibles · " + options.size();
            });
        });
    }

    private void mcpTools(JSONObject entry) {
        choose("Descubrir herramientas MCP", "Iniciar sesión y listar herramientas en\n" + entry.optString("url"), () -> {
            if (!idle()) return;
            job("Descubriendo herramientas…", () -> {
                JSONArray tools = Net.mcp(entry, null, null).getJSONArray("tools");
                ArrayList<JSONObject> offered = new ArrayList<>();
                ArrayList<String> labels = new ArrayList<>();
                for (int i = 0; i < Math.min(tools.length(), 80); i++) {
                    JSONObject tool = tools.getJSONObject(i);
                    if (!tool.optString("name").isBlank()) {
                        offered.add(tool);
                        labels.add(tool.getString("name"));
                    }
                }
                runOnUiThread(() -> {
                    if (destroyed || labels.isEmpty()) return;
                    new AlertDialog.Builder(this).setTitle("Herramientas MCP").setItems(labels.toArray(new String[0]),
                        (dialog, position) -> mcpCall(entry, offered.get(position))).show();
                });
                return "Herramientas encontradas · " + labels.size();
            });
        });
    }

    private void mcpCall(JSONObject entry, JSONObject tool) {
        String name = tool.optString("name");
        String help = Store.shorten(tool.optString("description") + "\n" + tool.optString("inputSchema"), 1400);
        ask(name, help, "{}", text -> {
            try {
                JSONObject args = new JSONObject(text);
                choose("Ejecutar herramienta MCP", entry.optString("url") + "\n" + name + "\n\n" + args,
                    () -> result(name, () -> Net.mcp(entry, name, args).toString(2)));
            } catch (Exception error) { showMessage("Los argumentos deben ser un objeto JSON."); }
        });
    }
}
