package org.luna.autonoma;
import java.io.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.security.KeyStore;
import java.util.concurrent.atomic.AtomicInteger;
import javax.net.ssl.*;
public final class HeaderDrip {
 static final String KEY_RESPONSE="{\"data\":{\"is_free_tier\":true,\"is_management_key\":false,\"include_byok_in_limit\":true,\"limit\":0,\"limit_remaining\":0,\"byok_usage\":0}}";
 static void write(OutputStream o,String s) throws IOException {o.write(s.getBytes(StandardCharsets.US_ASCII));o.flush();}
 public static void main(String[] args)throws Exception {
  KeyStore ks=KeyStore.getInstance("PKCS12");try(InputStream in=new FileInputStream(args[0])){ks.load(in,"qa-only-123".toCharArray());}
  KeyManagerFactory km=KeyManagerFactory.getInstance(KeyManagerFactory.getDefaultAlgorithm());km.init(ks,"qa-only-123".toCharArray());
  TrustManagerFactory tm=TrustManagerFactory.getInstance(TrustManagerFactory.getDefaultAlgorithm());tm.init(ks);
  SSLContext server=SSLContext.getInstance("TLS");server.init(km.getKeyManagers(),null,null);
  SSLContext client=SSLContext.getInstance("TLS");client.init(null,tm.getTrustManagers(),null);
  SSLServerSocket listener=(SSLServerSocket)server.getServerSocketFactory().createServerSocket(0,1,InetAddress.getByName("127.0.0.1"));
  AtomicInteger opened=new AtomicInteger();
  Thread worker=new Thread(()->{try(SSLSocket s=(SSLSocket)listener.accept()){
    s.setSoTimeout(10000);s.startHandshake();BufferedReader r=new BufferedReader(new InputStreamReader(s.getInputStream(),StandardCharsets.US_ASCII));
    String req=r.readLine();if(req==null||!req.startsWith("GET /key "))throw new IOException("unexpected request");while(true){String line=r.readLine();if(line==null||line.isEmpty())break;}
    OutputStream out=s.getOutputStream();write(out,"HTTP/1.1 200 OK\r\n");
    for(int i=0;i<5;i++){Thread.sleep(6000);write(out,"X-Drip-"+i+": 1\r\n");}
    write(out,"Content-Type: application/json\r\nContent-Length: "+KEY_RESPONSE.length()+"\r\nConnection: close\r\n\r\n"+KEY_RESPONSE);
   }catch(Exception e){System.out.println("SERVER_END "+e.getClass().getSimpleName());}},"synthetic-tls-server");worker.setDaemon(true);worker.start();
  long start=System.nanoTime();try{
   HybridProviders.respond(HybridProviders.OPENROUTER_FREE,"sk-or-AAAAAAAAAAAAAAAAAAAA","synthetic test",true,url->{
     int n=opened.incrementAndGet();if(n!=1||!url.toString().equals("https://openrouter.ai/api/v1/key"))throw new IOException("POST forbidden in test");
     HttpsURLConnection c=(HttpsURLConnection)new URL("https://localhost:"+listener.getLocalPort()+"/key").openConnection(Proxy.NO_PROXY);c.setSSLSocketFactory(client.getSocketFactory());return c;
   });throw new AssertionError("unexpected success");
  }catch(IOException expected){System.out.println("ELAPSED_MS="+(System.nanoTime()-start)/1000000+" CONNECTIONS="+opened.get()+" RESULT="+expected.getMessage());}
  listener.close();worker.join(1000);
 }
}
