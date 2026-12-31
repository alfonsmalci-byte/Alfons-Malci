package org.luna.autonoma;
import java.io.IOException;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicInteger;
public final class SlotTest {
 public static void main(String[] args) throws Exception {
  CountDownLatch gate = new CountDownLatch(1), exit = new CountDownLatch(1);
  AtomicInteger opens=new AtomicInteger();
  long start=System.nanoTime();
  try {HybridProviders.respond(HybridProviders.OPENROUTER_FREE,"sk-or-AAAAAAAAAAAAAAAAAAAA","synthetic",true,url->{
   opens.incrementAndGet();try {while(true){try{gate.await();break;}catch(InterruptedException ignored){}}}finally{exit.countDown();}
   throw new IOException("closed synthetic gate");
  });throw new AssertionError("unexpected success");}catch(IOException e){if(!e.getMessage().contains("Tiempo agotado"))throw e;}
  long elapsed=TimeUnit.NANOSECONDS.toMillis(System.nanoTime()-start);if(elapsed>26500||elapsed<24500)throw new AssertionError(elapsed);
  try {HybridProviders.respond(HybridProviders.OPENROUTER_FREE,"sk-or-AAAAAAAAAAAAAAAAAAAA","synthetic",true,url->{throw new AssertionError("concurrent factory");});throw new AssertionError("slot released early");}catch(IOException e){if(!e.getMessage().contains("en curso"))throw e;}
  if(exit.getCount()!=1||opens.get()!=1)throw new AssertionError();gate.countDown();if(!exit.await(3,TimeUnit.SECONDS))throw new AssertionError("worker did not exit");
  boolean recovered=false;
  for(int i=0;i<100;i++){try{HybridProviders.respond(HybridProviders.OPENROUTER_FREE,"sk-or-AAAAAAAAAAAAAAAAAAAA","synthetic",true,url->{throw new IOException("fresh worker reached");});}catch(IOException e){if(e.getMessage().equals("fresh worker reached")){recovered=true;break;}}Thread.sleep(10);}
  if(!recovered)throw new AssertionError("slot never released");
  System.out.println("SLOT_RETAINED_CANCEL_NO_LATE_POST_RECOVERED ms="+elapsed);
 }
}
