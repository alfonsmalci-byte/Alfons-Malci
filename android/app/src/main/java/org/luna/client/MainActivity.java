package org.luna.client;
import android.Manifest;
import android.app.*;
import android.content.pm.PackageManager;
import android.os.*;
import android.content.*;
import android.net.Uri;
import android.widget.*;
import android.view.*;
import android.speech.tts.TextToSpeech;
import android.speech.tts.Voice;
import android.speech.tts.UtteranceProgressListener;
import java.util.ArrayList;
import java.util.List;
import java.util.Set;
import org.json.JSONObject;
import java.net.*;
import java.io.*;
import java.nio.charset.StandardCharsets;

public class MainActivity extends Activity {
 EditText endpoint, token, prompt, telegram; TextView output, voiceStatus; Button send, check, listen; TextToSpeech tts; boolean ttsReady; String last="";
 private static final String VOICE_SAMPLE = "Hola, soy Luna. Esta es una prueba de voz sin conexión.";
 private final Handler voiceUi = new Handler(Looper.getMainLooper());
 private final LunaSpeech speech = new LunaSpeech();
 private boolean testingVoice;
 private static final int MICROPHONE_REQUEST = 41;
 private static final int TEXT_DOCUMENT_REQUEST = 42;
 private Button importText;
 private LunaDictation dictation;
 private TextView dictationStatus;
 private boolean visible;
 private TextView connectionStatus;
 private LinearLayout conversation;
 private ScrollView conversationScroll;
 private void bubble(String label, String message) {
     TextView view = new TextView(this);
     view.setText(label + "\n" + message);
     view.setTextSize(16); view.setTextIsSelectable(true);
     view.setPadding(20,16,20,16);
     android.graphics.drawable.GradientDrawable bg = new android.graphics.drawable.GradientDrawable();
     bg.setColor(label.equals("Tú") ? 0xff263c55 : 0xff243044); bg.setCornerRadius(20);
     view.setBackground(bg); view.setTextColor(0xfff4f6fb);
     LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-1,-2); lp.setMargins(0,8,0,8);
     conversation.addView(view,lp);
     while(conversation.getChildCount()>100) conversation.removeViewAt(0);
     conversationScroll.post(() -> conversationScroll.fullScroll(View.FOCUS_DOWN));
 }
 private final Runnable voiceTimeout = () -> {
     if (!isDestroyed() && testingVoice && speech.active()) {
         stopSpeech();
         voiceStatus.setText("La prueba no terminó. Revisa la voz local de Android.");
     }
 };
 @Override public void onCreate(Bundle state) {
 super.onCreate(state);
 LinearLayout root=new LinearLayout(this); root.setOrientation(LinearLayout.VERTICAL); root.setPadding(20,20,20,16); root.setBackgroundColor(0xff111827); setContentView(root);
 TextView title=new TextView(this); title.setText("LUNA AI"); title.setTextSize(28); title.setTextColor(0xfff4f6fb); root.addView(title);
 LinearLayout settings=new LinearLayout(this); settings.setOrientation(LinearLayout.VERTICAL);
 button(root,"Conexión y ajustes",()->settings.setVisibility(settings.getVisibility()==View.VISIBLE?View.GONE:View.VISIBLE));
 root.addView(settings);
 endpoint=field(settings,"API local o HTTPS","http://127.0.0.1:8765");
 token=field(settings,"Token privado",""); token.setSaveEnabled(false); token.setInputType(android.text.InputType.TYPE_CLASS_TEXT | android.text.InputType.TYPE_TEXT_VARIATION_PASSWORD);
 endpoint.setTextColor(0xfff4f6fb); token.setTextColor(0xfff4f6fb); endpoint.setHintTextColor(0xffb5c1d0); token.setHintTextColor(0xffb5c1d0);
 check=button(settings,"Comprobar conexión",()->request(true));
 connectionStatus = new TextView(this);
 connectionStatus.setTextColor(0xffb5c1d0);
 connectionStatus.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
 connectionStatus.setText("Conexión pendiente");
 settings.addView(connectionStatus);
 button(settings,"Probar voz",()->speakLocally(VOICE_SAMPLE,true));
 conversationScroll=new ScrollView(this); conversation=new LinearLayout(this); conversation.setOrientation(LinearLayout.VERTICAL); conversationScroll.addView(conversation);
 root.addView(conversationScroll,new LinearLayout.LayoutParams(-1,0,1));
 bubble("Luna","Escribe un mensaje para comenzar. Configura primero tu conexión privada.");
 output=new TextView(this); output.setTextColor(0xffb5c1d0); output.setText("Conexión pendiente"); root.addView(output);
 prompt=field(root,"Escribe a Luna…",""); prompt.setTextColor(0xfff4f6fb); prompt.setHintTextColor(0xffb5c1d0); prompt.setMaxLines(4);
 if(Intent.ACTION_SEND.equals(getIntent().getAction())) prompt.setText(getIntent().getStringExtra(Intent.EXTRA_TEXT));
 dictationStatus=new TextView(this); dictationStatus.setTextColor(0xffb5c1d0); dictationStatus.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
 dictation=new LunaDictation(this,dictationStatus::setText,this::insertDictation);
 LinearLayout actions=new LinearLayout(this); actions.setOrientation(LinearLayout.HORIZONTAL); root.addView(actions);
 button(actions,"Dictar",this::toggleDictation); importText=button(actions,"Archivo",this::chooseTextDocument); send=button(actions,"Enviar",()->request(false));
 root.addView(dictationStatus);
 listen=button(root,"Escuchar respuesta",()->speakLocally(last,false)); listen.setEnabled(false);
 voiceStatus=new TextView(this); voiceStatus.setTextColor(0xffb5c1d0); voiceStatus.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE); root.addView(voiceStatus);
 tts = new TextToSpeech(this, status -> voiceUi.post(() -> {
     if (isDestroyed()) return;
     ttsReady = status == TextToSpeech.SUCCESS &&
             tts.setOnUtteranceProgressListener(new UtteranceProgressListener() {
                 @Override public void onStart(String id) {
                     voiceUi.post(() -> {
                         if (!isDestroyed() && speech.contains(id)) voiceStatus.setText("Reproduciendo voz local…");
                     });
                 }
                 @Override public void onDone(String id) {
                     voiceUi.post(() -> {
                         if (!isDestroyed() && speech.done(id)) {
                             voiceUi.removeCallbacks(voiceTimeout);
                             if (testingVoice) {
                                 voiceStatus.setText("Android terminó la prueba. Si no oíste la frase, revisa el volumen multimedia y la salida de audio.");
                             } else {
                                 voiceStatus.setText("Android terminó la lectura.");
                             }
                             testingVoice = false;
                         }
                     });
                 }
                 @Override public void onError(String id) { voiceFailure(id, "Android no pudo reproducir la voz local."); }
                 @Override public void onError(String id, int code) { onError(id); }
                 @Override public void onStop(String id, boolean interrupted) { voiceFailure(id, "La reproducción se interrumpió."); }
             }) == TextToSpeech.SUCCESS;
     listen.setEnabled(!last.isEmpty());
 }));
 }
 EditText field(LinearLayout root,String hint,String value){EditText e=new EditText(this);e.setHint(hint);e.setText(value);root.addView(e);return e;}
 Button button(LinearLayout root,String label,Runnable action){Button b=new Button(this);b.setText(label);b.setOnClickListener(v->action.run());root.addView(b);return b;}
 void request(boolean health) {
     Button action = health ? check : send;
     TextView statusView = health ? connectionStatus : output;
     if (!action.isEnabled()) return;
     if (!health && dictation.active()) {
         dictation.stop();
         dictationStatus.setText("Dictado cancelado.");
     }
     String base = endpoint.getText().toString().trim().replaceAll("/+$", "");
     String key = token.getText().toString().trim();
     String message = prompt.getText().toString().trim();
     if (!key.matches("[A-Za-z0-9_-]{32,128}")) {
         statusView.setText("Introduce un token válido del puente Luna.");
         return;
     }
     if (!health && (message.isEmpty() || message.startsWith("/") ||
             message.codePointCount(0, message.length()) > 6000)) {
         statusView.setText("Envía entre 1 y 6000 caracteres de conversación, sin comandos.");
         return;
     }
     action.setEnabled(false);
     if (!health) {
         last = "";
         listen.setEnabled(false);
         if (speech.active() && !testingVoice) {
             stopSpeech();
             voiceStatus.setText("Lectura detenida.");
         }
     }
     if (!health) bubble("Tú", message);
     statusView.setText(health ? "Comprobando la conexión…" : "Esperando la respuesta…");
     new Thread(() -> {
         String result;
         String reply = "";
         HttpURLConnection connection = null;
         try {
             URL u = new URL(base);
             boolean local = u.getHost().equals("127.0.0.1") || u.getHost().equals("localhost");
             if (u.getHost().isEmpty() || u.getUserInfo() != null || u.getQuery() != null ||
                     u.getRef() != null ||
                     !("https".equals(u.getProtocol()) || (local && "http".equals(u.getProtocol())))) {
                 throw new MalformedURLException();
             }
             connection = (HttpURLConnection) new URL(base + (health ? "/health" : "/chat")).openConnection();
             connection.setInstanceFollowRedirects(false);
             connection.setConnectTimeout(10000);
             connection.setReadTimeout(health ? 8000 : 90000);
             connection.setRequestProperty("Authorization", "Bearer " + key);
             if (!health) {
                 connection.setRequestMethod("POST");
                 connection.setDoOutput(true);
                 connection.setRequestProperty("Content-Type", "application/json");
                 byte[] body = new JSONObject().put("message", message).toString().getBytes(StandardCharsets.UTF_8);
                 try (OutputStream stream = connection.getOutputStream()) {
                     stream.write(body);
                 }
             }
             int code = connection.getResponseCode();
             JSONObject data = new JSONObject();
             if (code == 200 || code == 503) {
                 InputStream stream = code == 200 ? connection.getInputStream() : connection.getErrorStream();
                 if (stream != null) {
                     try {
                         data = readResponse(stream);
                     } catch (org.json.JSONException ignored) {
                         if (code == 200) throw ignored;
                     }
                 }
             }
             if (health) {
                 result = data.has("ready") || code != 503
                         ? LunaStatus.health(code, data.optBoolean("ready"), data.optBoolean("chat_enabled"))
                         : LunaStatus.error(code, "");
             } else if (code == 200) {
                 reply = data.getString("reply").trim();
                 if (reply.isEmpty()) throw new IOException();
                 result = reply;
             } else {
                 result = LunaStatus.error(code, data.optString("code"));
             }
         } catch (MalformedURLException error) {
             result = "Usa una URL HTTPS o el puente HTTP local de Termux.";
         } catch (SocketTimeoutException error) {
             result = LunaStatus.timeout(health);
         } catch (Exception error) {
             result = "Luna devolvió una respuesta inválida o el puente no está accesible.";
         } finally {
             if (connection != null) connection.disconnect();
         }
         String display = result;
         String spokenReply = reply;
         runOnUiThread(() -> {
             if (isDestroyed()) return;
             statusView.setText(display);
             if (!health) {
                 last = spokenReply;
                 if (!spokenReply.isEmpty()) { bubble("Luna", spokenReply); if (prompt.getText().toString().trim().equals(message)) prompt.setText(""); }
                 listen.setEnabled(!last.isEmpty());
             }
             action.setEnabled(true);
         });
     }).start();
 }

 private JSONObject readResponse(InputStream stream) throws IOException, org.json.JSONException {
     ByteArrayOutputStream buffer = new ByteArrayOutputStream();
     try (InputStream input = stream) {
         byte[] chunk = new byte[4096];
         int count;
         while ((count = input.read(chunk)) != -1) {
             if (buffer.size() + count > 1_048_576) throw new IOException();
             buffer.write(chunk, 0, count);
         }
     }
     return new JSONObject(buffer.toString("UTF-8"));
 }
 private void speakLocally(String text, boolean test) {
     if (dictation.active()) {
         dictation.stop();
         dictationStatus.setText("Dictado cancelado.");
     }
     if (text.isEmpty()) return;
     if (!ttsReady) {
         voiceStatus.setText("El motor de voz local aún no está listo o no está disponible.");
         return;
     }
     Voice voice = tts.getVoice();
     if (!isOfflineSpanish(voice)) {
         voice = null;
         Set<Voice> voices = tts.getVoices();
         if (voices != null) {
             for (Voice candidate : voices) {
                 if (isOfflineSpanish(candidate) && (voice == null ||
                         candidate.getQuality() > voice.getQuality() ||
                         (candidate.getQuality() == voice.getQuality() &&
                                 candidate.getName().compareTo(voice.getName()) < 0))) {
                     voice = candidate;
                 }
             }
         }
     }
     if (voice == null || tts.setVoice(voice) != TextToSpeech.SUCCESS ||
             !isOfflineSpanish(tts.getVoice())) {
         voiceStatus.setText("Selecciona una voz española sin conexión en Android.");
         return;
     }

     int limit = TextToSpeech.getMaxSpeechInputLength();
     List<String> chunks = new ArrayList<>();
     for (int start = 0; start < text.length();) {
         int end = LunaStatus.speechChunkEnd(text, start, limit);
         chunks.add(text.substring(start, end));
         start = end;
     }
     stopSpeech();
     testingVoice = test;
     List<String> ids = speech.begin(chunks.size());
     voiceStatus.setText(test ? "Preparando prueba de voz…" : "Preparando lectura…");
     for (int i = 0; i < chunks.size(); i++) {
         int mode = i == 0 ? TextToSpeech.QUEUE_FLUSH : TextToSpeech.QUEUE_ADD;
         if (tts.speak(chunks.get(i), mode, null, ids.get(i)) != TextToSpeech.SUCCESS) {
             stopSpeech();
             voiceStatus.setText("Android no aceptó la reproducción.");
             return;
         }
     }
     if (test) voiceUi.postDelayed(voiceTimeout, 25_000);
 }

 private void voiceFailure(String id, String message) {
     voiceUi.post(() -> {
         if (!isDestroyed() && speech.fail(id)) {
             stopSpeech();
             voiceStatus.setText(message);
         }
     });
 }

 private void stopSpeech() {
     speech.cancel();
     testingVoice = false;
     voiceUi.removeCallbacks(voiceTimeout);
     if (ttsReady) tts.stop();
 }

 private boolean isOfflineSpanish(Voice voice) {
     return voice != null && !voice.isNetworkConnectionRequired() &&
             "es".equals(voice.getLocale().getLanguage()) &&
             (voice.getFeatures() == null || !voice.getFeatures().contains(TextToSpeech.Engine.KEY_FEATURE_NOT_INSTALLED));
 }

 private void chooseTextDocument() {
     Intent picker = new Intent(Intent.ACTION_OPEN_DOCUMENT)
             .addCategory(Intent.CATEGORY_OPENABLE)
             .setType("text/plain")
             .putExtra(Intent.EXTRA_LOCAL_ONLY, true);
     try {
         startActivityForResult(picker, TEXT_DOCUMENT_REQUEST);
     } catch (ActivityNotFoundException error) {
         output.setText("Android no tiene un selector de archivos disponible.");
     }
 }

 @Override protected void onActivityResult(int request, int result, Intent data) {
     super.onActivityResult(request, result, data);
     if (request != TEXT_DOCUMENT_REQUEST || result != RESULT_OK || data == null) return;
     Uri uri = data.getData();
     if (uri == null || !"content".equals(uri.getScheme())) {
         output.setText("El selector no devolvió un documento compatible.");
         return;
     }
     importText.setEnabled(false);
     new Thread(() -> {
         String text;
         try {
             text = LunaDocument.readText(getContentResolver().openInputStream(uri));
         } catch (IOException | SecurityException error) {
             text = null;
         }
         String document = text;
         runOnUiThread(() -> {
             if (isDestroyed() || isFinishing()) return;
             importText.setEnabled(true);
             if (document == null) {
                 output.setText("No pude leer ese archivo. Elige un texto UTF-8 breve.");
                 return;
             }
             String draft = LunaDocument.appendToDraft(prompt.getText().toString(), document);
             if (draft == null) {
                 output.setText("El documento y el borrador superan juntos los 6000 caracteres.");
                 return;
             }
             prompt.setText(draft);
             prompt.setSelection(draft.length());
             output.setText("Documento añadido al borrador. Revísalo antes de enviar.");
         });
     }).start();
 }

 private void toggleDictation() {
     if (!visible) return;
     if (dictation.active()) {
         dictation.stop();
         dictationStatus.setText("Dictado cancelado.");
         return;
     }
     if (!dictation.available()) {
         dictationStatus.setText("Este dispositivo necesita Android 12 o posterior y un reconocedor local.");
         return;
     }
     if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
         requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO}, MICROPHONE_REQUEST);
         return;
     }
     stopSpeech();
     dictation.start();
 }

 private void insertDictation(String text) {
     if (!visible) return;
     String draft = LunaStatus.appendDictation(prompt.getText().toString(), text);
     if (draft == null) {
         dictationStatus.setText("El dictado supera el límite del mensaje. Conservé el borrador.");
         return;
     }
     prompt.setText(draft);
     prompt.setSelection(draft.length());
     dictationStatus.setText("Texto añadido al borrador. Revísalo antes de enviar.");
 }

 @Override public void onRequestPermissionsResult(int requestCode, String[] permissions, int[] results) {
     super.onRequestPermissionsResult(requestCode, permissions, results);
     if (requestCode != MICROPHONE_REQUEST) return;
     if (results.length == 0 || results[0] != PackageManager.PERMISSION_GRANTED) {
         dictationStatus.setText("Permiso de micrófono rechazado.");
     } else {
         dictationStatus.setText("Micrófono habilitado. Pulsa Dictar sin conexión para comenzar.");
     }
 }

 @Override protected void onStart() {
     super.onStart();
     visible = true;
 }

 @Override protected void onStop() {
     visible = false;
     if (dictation.active()) {
         dictation.stop();
         dictationStatus.setText("Dictado cancelado.");
     }
     super.onStop();
 }

 @Override protected void onDestroy() {
     stopSpeech();
     if (tts != null) tts.shutdown();
     voiceUi.removeCallbacksAndMessages(null);
     super.onDestroy();
 }
}
