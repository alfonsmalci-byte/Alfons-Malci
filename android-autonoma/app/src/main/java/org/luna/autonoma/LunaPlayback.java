package org.luna.autonoma;

/** One Android utterance at a time; all methods called on the UI thread. */
final class LunaPlayback {
    enum Kind { TEST, REPLY }

    private String pending;
    private Kind kind;
    private long sequence;

    String begin(Kind next){
        pending="luna-local-"+(++sequence);
        kind=next;
        return pending;
    }

    boolean current(String id){return pending!=null&&pending.equals(id);}

    Kind finish(String id){
        if(!current(id))return null;
        Kind finished=kind;
        cancel();
        return finished;
    }

    void cancel(){pending=null;kind=null;}
}
