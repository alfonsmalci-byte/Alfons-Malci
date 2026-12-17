package org.luna.autonoma;

import java.util.ArrayList;
import java.util.List;

/** Offline speech sequencer. One Android utterance at a time, driven by matching callbacks. */
final class LunaPlayback {
    enum Kind { TEST, REPLY }
    record Part(String id,String text,Kind kind,int index,int total) {}
    record Result(Kind kind,Part next,boolean complete) {}
    private String pending;
    private List<String> parts=List.of();
    private int index;
    private Kind kind;
    private long sequence;

    Part begin(Kind next,String text,int maxUnits) {
        cancel();
        if(text==null||text.isBlank()||text.length()>48_000||maxUnits<2)
            throw new IllegalArgumentException("La respuesta no se puede preparar completa para voz.");
        parts=split(text,maxUnits);
        kind=next;
        return issue();
    }

    private Part issue(){
        pending="luna-local-"+(++sequence);
        return new Part(pending,parts.get(index),kind,index+1,parts.size());
    }

    boolean current(String id){return pending!=null&&pending.equals(id);}

    Result finish(String id,boolean ok){
        if(!current(id))return null;
        Kind active=kind;
        if(ok&&index+1<parts.size()){
            index++;
            return new Result(active,issue(),false);
        }
        cancel();
        return new Result(active,null,ok);
    }

    void cancel(){pending=null;kind=null;parts=List.of();index=0;}

    static List<String> split(String text,int maxUnits){
        if(maxUnits<2)throw new IllegalArgumentException("Límite de voz inválido.");
        var out=new ArrayList<String>();
        for(int start=0;start<text.length();){
            int end=start+Math.min(maxUnits,text.length()-start);
            if(end<text.length()){
                if(Character.isHighSurrogate(text.charAt(end-1))&&Character.isLowSurrogate(text.charAt(end)))end--;
                for(int at=end;at>start+(maxUnits/2);at--){
                    if(Character.isWhitespace(text.charAt(at-1))){end=at;break;}
                }
            }
            if(end<=start)throw new IllegalStateException("Segmento vacío.");
            out.add(text.substring(start,end));
            start=end;
        }
        return List.copyOf(out);
    }
}
