package org.luna.autonoma;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicBoolean;

public final class InferenceStopTest {
    public static void main(String[] args) throws Exception {
        try(var pool=Executors.newFixedThreadPool(2)){
            for(int i=0;i<200;i++){
                var stop=new InferenceStop();
                var start=new CountDownLatch(1);
                var wrote=new AtomicBoolean();
                var saving=pool.submit(()->{
                    start.await();
                    try{stop.claimSave();wrote.set(true);}catch(InferenceStop.Stopped expected){}
                    return null;
                });
                var cancelling=pool.submit(()->{start.await();return stop.request();});
                start.countDown();
                boolean cancelled=cancelling.get(5,TimeUnit.SECONDS);
                saving.get(5,TimeUnit.SECONDS);
                if(cancelled==wrote.get()||stop.request()||stop.pending())
                    throw new AssertionError("Cancel or save must win once, exclusively");
            }
        }
        var stop=new InferenceStop();
        if(!stop.request())throw new AssertionError();
        try {stop.check();throw new AssertionError();}catch(InferenceStop.Stopped expected){}
        var next=new InferenceStop();
        next.check();
        next.claimSave();
        if(next.request())throw new AssertionError();
        System.out.println("LUNA_INFERENCE_CANCEL_SAVE_RACE_PASS");
    }
}
