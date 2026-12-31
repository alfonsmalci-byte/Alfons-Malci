package org.luna.autonoma;
import java.io.IOException;
import java.lang.management.ManagementFactory;
import java.util.concurrent.atomic.AtomicInteger;
final class PreInterruptedTest {
 public static void main(String[] args) throws Exception {
  AtomicInteger opened = new AtomicInteger();
  var bean=ManagementFactory.getThreadMXBean();
  // Warm up linkage before counting real workers; no network or private input.
  long before=bean.getTotalStartedThreadCount();
  int unexpected=0, cleared=0;
  for(int n=0;n<100;n++) {
   Thread.currentThread().interrupt();
   try {
    HybridProviders.respond(HybridProviders.OPENROUTER_FREE,"sk-or-AAAAAAAAAAAAAAAAAAAA","synthetic",true,url->{
     opened.incrementAndGet();throw new IOException("unexpected factory");
    });
    throw new AssertionError("unexpected response");
   } catch(IOException e) {if(!e.getMessage().contains("cancelada"))unexpected++;}
   finally {if(!Thread.interrupted())cleared++;}
   var until=System.nanoTime()+1_000_000_000L;
   while(Thread.getAllStackTraces().keySet().stream().anyMatch(t->t.getName().equals("luna-external-bounded"))) {
    if(System.nanoTime()>until)throw new AssertionError("worker not reaped");
    Thread.sleep(1);
   }
  }
  long started=bean.getTotalStartedThreadCount()-before;
  System.out.printf("PREINTERRUPTED_REAL_WORKERS=%d FACTORY=%d OTHER_RESULT=%d FLAG_CLEARED=%d%n",started,opened.get(),unexpected,cleared);
  if(args.length>0&&args[0].equals("baseline")) {
   if(started<50)throw new AssertionError("baseline not reproduced");
  } else if(started!=0||opened.get()!=0||unexpected!=0||cleared!=0)throw new AssertionError("pre-cancelled call admitted");
  try {HybridProviders.respond(HybridProviders.OPENROUTER_FREE,"sk-or-AAAAAAAAAAAAAAAAAAAA","synthetic",true,url->{throw new IOException("fresh worker reached");});}
  catch(IOException err){if(!"fresh worker reached".equals(err.getMessage())) throw err;System.out.println("PREINTERRUPTED_FRESH_SLOT_RECOVERED");return;}
  throw new AssertionError("fresh worker not reached");
 }
}
