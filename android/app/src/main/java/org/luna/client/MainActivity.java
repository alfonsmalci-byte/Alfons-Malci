package org.luna.client;
import android.app.*;
import android.os.*;
import android.content.*;
import android.net.Uri;
import android.widget.*;
import android.view.*;
import android.speech.tts.TextToSpeech;
import org.json.JSONObject;
import java.net.*;
import java.io.*;
import java.nio.charset.StandardCharsets;

public class MainActivity extends Activity {
 EditText endpoint, token, prompt, telegram; TextView output; Button send, check; TextToSpeech tts; String last="";
 @Override public void onCreate(Bundle state) {
 super.onCreate(state);
 LinearLayout root=new LinearLayout(this); root.setOrientation(LinearLayout.VERTICAL); root.setPadding(24,40,24,24);
 ScrollView scroll=new ScrollView(this); scroll.setFillViewport(true); scroll.addView(root); setContentView(scroll);
 TextView title=new TextView(this); title.setText("LUNA · Centro de control"); title.setTextSize(25); root.addView(title);
 endpoint=field(root,"API local o HTTPS","http://127.0.0.1:8765");
 token=field(root,"Token de acceso (no se guarda)",""); token.setSaveEnabled(false); token.setInputType(android.text.InputType.TYPE_CLASS_TEXT | android.text.InputType.TYPE_TEXT_VARIATION_PASSWORD);
 telegram=field(root,"Usuario de Telegram de Luna (opcional)","");
 prompt=field(root,"Escribe o comparte un mensaje",""); prompt.setMinLines(3);
 if(Intent.ACTION_SEND.equals(getIntent().getAction())) prompt.setText(getIntent().getStringExtra(Intent.EXTRA_TEXT));
 send=button(root,"Enviar a Luna",()->request(false)); check=button(root,"Comprobar conexión",()->request(true));
 button(root,"Abrir Telegram",()->{String u=telegram.getText().toString().trim().replaceFirst("^@",""); if(!u.matches("[A-Za-z0-9_]{5,32}")){output.setText("Introduce el usuario del bot.");return;} try{startActivity(new Intent(Intent.ACTION_VIEW,Uri.parse("https://t.me/"+u)));}catch(Exception e){output.setText("No hay aplicación disponible.");}});
 button(root,"Compartir mensaje con otra app",()->{Intent i=new Intent(Intent.ACTION_SEND);i.setType("text/plain");i.putExtra(Intent.EXTRA_TEXT,prompt.getText().toString());startActivity(Intent.createChooser(i,"Compartir con"));});
 button(root,"Escuchar respuesta",()->{if(tts!=null&&!last.isEmpty())tts.speak(last,TextToSpeech.QUEUE_FLUSH,null,"luna");});
 output=new TextView(this);output.setTextIsSelectable(true);output.setText("Sin conexión comprobada. Configura la API de Luna.");root.addView(output);
 tts=new TextToSpeech(this,status->{if(status==TextToSpeech.SUCCESS)tts.setLanguage(new java.util.Locale("es"));});
 }
 EditText field(LinearLayout root,String hint,String value){EditText e=new EditText(this);e.setHint(hint);e.setText(value);root.addView(e);return e;}
 Button button(LinearLayout root,String label,Runnable action){Button b=new Button(this);b.setText(label);b.setOnClickListener(v->action.run());root.addView(b);return b;}
 void request(boolean health) {
     String base = endpoint.getText().toString().trim().replaceAll("/+$", "");
     String key = token.getText().toString().trim();
     String message = prompt.getText().toString().trim();
     if (!key.matches("[A-Za-z0-9_-]{32,128}")) {
         output.setText("Introduce un token válido del puente Luna.");
         return;
     }
     if (!health && (message.isEmpty() || message.startsWith("/") ||
             message.codePointCount(0, message.length()) > 6000)) {
         output.setText("Envía entre 1 y 6000 caracteres de conversación, sin comandos.");
         return;
     }
     send.setEnabled(false);
     check.setEnabled(false);
     if (!health) last = "";
     output.setText("Conectando…");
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
             connection.setReadTimeout(90000);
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
             result = health ? "El puente no respondió a tiempo." :
                     "Tiempo de espera agotado. La respuesta pudo guardarse. Revisa el historial antes de reenviar.";
         } catch (Exception error) {
             result = "Luna devolvió una respuesta inválida o el puente no está accesible.";
         } finally {
             if (connection != null) connection.disconnect();
         }
         String display = result;
         String spokenReply = reply;
         runOnUiThread(() -> {
             if (isDestroyed()) return;
             output.setText(display);
             if (!health) last = spokenReply;
             send.setEnabled(true);
             check.setEnabled(true);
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
 @Override protected void onDestroy(){if(tts!=null)tts.shutdown();super.onDestroy();}
}
