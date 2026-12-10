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
 EditText endpoint, token, prompt, telegram; TextView output; Button send; TextToSpeech tts; String last="";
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
 send=button(root,"Enviar a Luna",()->request(false)); button(root,"Comprobar conexión",()->request(true));
 button(root,"Abrir Telegram",()->{String u=telegram.getText().toString().trim().replaceFirst("^@",""); if(!u.matches("[A-Za-z0-9_]{5,32}")){output.setText("Introduce el usuario del bot.");return;} try{startActivity(new Intent(Intent.ACTION_VIEW,Uri.parse("https://t.me/"+u)));}catch(Exception e){output.setText("No hay aplicación disponible.");}});
 button(root,"Compartir mensaje con otra app",()->{Intent i=new Intent(Intent.ACTION_SEND);i.setType("text/plain");i.putExtra(Intent.EXTRA_TEXT,prompt.getText().toString());startActivity(Intent.createChooser(i,"Compartir con"));});
 button(root,"Escuchar respuesta",()->{if(tts!=null&&!last.isEmpty())tts.speak(last,TextToSpeech.QUEUE_FLUSH,null,"luna");});
 output=new TextView(this);output.setTextIsSelectable(true);output.setText("Sin conexión comprobada. Configura la API de Luna.");root.addView(output);
 tts=new TextToSpeech(this,status->{if(status==TextToSpeech.SUCCESS)tts.setLanguage(new java.util.Locale("es"));});
 }
 EditText field(LinearLayout root,String hint,String value){EditText e=new EditText(this);e.setHint(hint);e.setText(value);root.addView(e);return e;}
 Button button(LinearLayout root,String label,Runnable action){Button b=new Button(this);b.setText(label);b.setOnClickListener(v->action.run());root.addView(b);return b;}
 void request(boolean health){
 final String base=endpoint.getText().toString().trim().replaceAll("/+$",""), key=token.getText().toString(), msg=prompt.getText().toString();
 if(key.isEmpty()){output.setText("Introduce el token de acceso.");return;}
 if(!health&&msg.trim().isEmpty())return;
 send.setEnabled(false);output.setText("Conectando…");
 new Thread(()->{String result;HttpURLConnection c=null;try{
 URL u=new URL(base+(health?"/health":"/chat"));
 boolean local=u.getHost().equals("127.0.0.1")||u.getHost().equals("localhost");
 if(!u.getProtocol().equals("https")&&!(local&&u.getProtocol().equals("http")))throw new IOException("Usa HTTPS o localhost.");
 if(u.getUserInfo()!=null)throw new IOException("URL inválida.");
 c=(HttpURLConnection)u.openConnection();c.setInstanceFollowRedirects(false);c.setConnectTimeout(10000);c.setReadTimeout(90000);c.setRequestProperty("Authorization","Bearer "+key);
 if(!health){c.setRequestMethod("POST");c.setDoOutput(true);c.setRequestProperty("Content-Type","application/json");byte[] body=new JSONObject().put("message",msg).toString().getBytes(StandardCharsets.UTF_8);try(OutputStream os=c.getOutputStream()){os.write(body);}}
 int code=c.getResponseCode();if(code!=200)throw new IOException("HTTP "+code);
 ByteArrayOutputStream buf=new ByteArrayOutputStream();try(InputStream in=c.getInputStream()){byte[] bytes=new byte[4096];int n;while((n=in.read(bytes))!=-1){if(buf.size()+n>1048576)throw new IOException("Respuesta demasiado grande");buf.write(bytes,0,n);}}
 JSONObject json=new JSONObject(buf.toString("UTF-8"));result=health?json.toString(2):json.getString("reply");
 }catch(Exception e){result="Error de conexión: "+e.getClass().getSimpleName();}finally{if(c!=null)c.disconnect();}
 final String display=result;runOnUiThread(()->{output.setText(display);if(!health&&!display.startsWith("Error de conexión:"))last=display;send.setEnabled(true);});
 }).start();
 }
 @Override protected void onDestroy(){if(tts!=null)tts.shutdown();super.onDestroy();}
}
