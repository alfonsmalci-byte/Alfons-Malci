package org.luna.autonoma;

import java.util.concurrent.CancellationException;
import java.util.concurrent.atomic.AtomicInteger;

/** A single submitted local answer. Cancel and save are mutually exclusive. */
final class InferenceStop {
    private static final int RUNNING=0, STOPPED=1, SAVING=2;
    private final AtomicInteger status=new AtomicInteger(RUNNING);
    boolean pending(){return status.get()==RUNNING;}
    boolean request(){return status.compareAndSet(RUNNING,STOPPED);}
    void check(){if(status.get()==STOPPED)throw new Stopped();}
    void claimSave(){
        if(!status.compareAndSet(RUNNING,SAVING)){
            check();
            throw new IllegalStateException("Respuesta ya reservada para guardar");
        }
    }
    static final class Stopped extends CancellationException {}
}
