package org.luna.autonoma;
import java.io.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.security.KeyStore;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.concurrent.atomic.AtomicReference;
import javax.net.ssl.*;
import org.json.JSONObject;
final class NormalRoundtrip {
 static String readLine(InputStream in)throws IOException {ByteArrayOutputStream b=new ByteArrayOutputStream();while(b.size()<4096){int c=in.read();if(c<0)throw new EOFException();if(c=='\n')return b.toString(StandardCharsets.US_ASCII).trim();b.write(c);}throw new IOException("line too long");}
 public static void main(String[] args)throws Exception {
  KeyStore ks=KeyStore.getInstance("PKCS12");try(InputStream in=new FileInputStream(args[0])){ks.load(in,"qa-only-123".toCharArray());}
  KeyManagerFactory km=KeyManagerFactory.getInstance(KeyManagerFactory.getDefaultAlgorithm());km.init(ks,"qa-only-123".toCharArray());
  TrustManagerFactory tm=TrustManagerFactory.getInstance(TrustManagerFactory.getDefaultAlgorithm());tm.init(ks);
  SSLContext server=SSLContext.getInstance("TLS");server.init(km.getKeyManagers(),null,null);
  SSLContext client=SSLContext.getInstance("TLS");client.init(null,tm.getTrustManagers(),null);
  SSLServerSocket listener=(SSLServerSocket)server.getServerSocketFactory().createServerSocket(0,2,InetAddress.getByName("127.0.0.1"));listener.setSoTimeout(7000);
  AtomicInteger seen=new AtomicInteger();AtomicReference<Throwable> error=new AtomicReference<>();
  Thread worker=new Thread(()->{try{for(int n=0;n<2;n++){try(SSLSocket s=(SSLSocket)listener.accept()){
    s.setSoTimeout(7000);s.startHandshake();InputStream in=s.getInputStream();String req=readLine(in);if(!req.equals(n==0?"GET /key HTTP/1.1":"POST /chat HTTP/1.1"))throw new IOException("unexpected request");
    int len=0;boolean auth=false;while(true){String line=readLine(in);if(line.isEmpty())break;if(line.toLowerCase(java.util.Locale.ROOT).startsWith("content-length:"))len=Integer.parseInt(line.substring(15).trim());if(line.equals("Authorization: Bearer sk-or-AAAAAAAAAAAAAAAAAAAA"))auth=true;}
    if(!auth||len>8192)throw new IOException("header guard");
    if(n==1){byte[] data=in.readNBytes(len);JSONObject q=new JSONObject(new String(data,StandardCharsets.UTF_8));JSONObject p=q.getJSONObject("provider");if(!q.getString("model").equals("openrouter/free")||!p.getBoolean("zdr")||p.getBoolean("allow_fallbacks")||!p.getString("data_collection").equals("deny")||q.getJSONArray("messages").length()!=1||!q.getJSONArray("messages").getJSONObject(0).getString("content").equals("synthetic test"))throw new IOException("policy guard");}
    else if(len!=0)throw new IOException("unexpected body");
    String response=n==0?HeaderDrip.KEY_RESPONSE:"{\"model\":\"test/model:free\",\"usage\":{\"cost\":0},\"choices\":[{\"finish_reason\":\"stop\",\"message\":{\"role\":\"assistant\",\"content\":\"87\"}}]}";
    HeaderDrip.write(s.getOutputStream(),"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: "+response.length()+"\r\nConnection: close\r\n\r\n"+response);seen.incrementAndGet();
   }}}catch(Throwable t){error.set(t);}},"synthetic-normal-tls");worker.setDaemon(true);worker.start();
  long start=System.nanoTime();AtomicInteger opened=new AtomicInteger();String result=HybridProviders.respond(HybridProviders.OPENROUTER_FREE,"sk-or-AAAAAAAAAAAAAAAAAAAA","synthetic test",true,url->{int n=opened.incrementAndGet();String expected=n==1?"https://openrouter.ai/api/v1/key":"https://openrouter.ai/api/v1/chat/completions";if(n>2||!url.toString().equals(expected))throw new IOException("unexpected endpoint");HttpsURLConnection c=(HttpsURLConnection)new URL("https://localhost:"+listener.getLocalPort()+(n==1?"/key":"/chat")).openConnection(Proxy.NO_PROXY);c.setSSLSocketFactory(client.getSocketFactory());return c;});
  worker.join(3000);listener.close();if(error.get()!=null)throw new AssertionError(error.get());if(!"87".equals(result)||opened.get()!=2||seen.get()!=2)throw new AssertionError("wrong response");System.out.println("REAL_LOOPBACK_TLS_GET_POST_PASS ms="+(System.nanoTime()-start)/1000000+" request_count="+opened.get());
 }
}
