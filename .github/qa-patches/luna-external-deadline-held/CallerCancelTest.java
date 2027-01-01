package org.luna.autonoma;
import java.io.IOException;
import java.net.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import javax.net.ssl.HttpsURLConnection;
final class CallerCancelTest {
 public static void main(String[] args)throws Exception {
  try(ServerSocket listener=new ServerSocket(0,1,InetAddress.getByName("127.0.0.1"))){listener.setSoTimeout(1800);
   CountDownLatch entered=new CountDownLatch(1),gate=new CountDownLatch(1);AtomicReference<Throwable> error=new AtomicReference<>();AtomicInteger opened=new AtomicInteger();
   Thread caller=new Thread(()->{try {HybridProviders.respond(HybridProviders.OPENROUTER_FREE,"sk-or-AAAAAAAAAAAAAAAAAAAA","synthetic",true,url->{
    opened.incrementAndGet();entered.countDown();while(true){try{gate.await();break;}catch(InterruptedException ignored){}}
    return (HttpsURLConnection)new URL("https://127.0.0.1:"+listener.getLocalPort()+"/key").openConnection(Proxy.NO_PROXY);
   });throw new AssertionError("unexpected success");}catch(Throwable e){error.set(e);}},"synthetic-caller");caller.start();if(!entered.await(3,TimeUnit.SECONDS))throw new AssertionError("not admitted");caller.interrupt();caller.join(3000);if(caller.isAlive()||!(error.get() instanceof IOException)||!error.get().getMessage().contains("cancelada"))throw new AssertionError(error.get());
   try{HybridProviders.respond(HybridProviders.OPENROUTER_FREE,"sk-or-AAAAAAAAAAAAAAAAAAAA","synthetic",true,url->{throw new AssertionError("concurrent factory");});throw new AssertionError("slot released early");}catch(IOException e){if(!e.getMessage().contains("en curso"))throw e;}
   gate.countDown();try(Socket conn=listener.accept()){throw new AssertionError("late TCP connection after cancellation");}catch(SocketTimeoutException expected){}
   boolean recovered=false;for(int n=0;n<100;n++){try{HybridProviders.respond(HybridProviders.OPENROUTER_FREE,"sk-or-AAAAAAAAAAAAAAAAAAAA","synthetic",true,url->{throw new IOException("fresh worker reached");});}catch(IOException e){if(e.getMessage().equals("fresh worker reached")){recovered=true;break;}}Thread.sleep(10);}
   if(!recovered||opened.get()!=1)throw new AssertionError("wrong cleanup");System.out.println("CALLER_CANCEL_NO_TCP_CONNECTION_SLOT_RECOVERED");
  }
 }
}
