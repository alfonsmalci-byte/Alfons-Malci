package org.luna.autonoma;

import java.util.ArrayList;
import java.util.List;

public final class LunaPlaybackTest {
    public static void main(String[] args) {
        var voice=new LunaPlayback();
        String interrupted=voice.begin(LunaPlayback.Kind.REPLY,"lectura anterior",6).id();
        check(voice.current(interrupted));
        voice.cancel();
        String test=voice.begin(LunaPlayback.Kind.TEST,"prueba",10).id();
        check(!test.equals(interrupted)&&!voice.current(interrupted)&&voice.finish(interrupted,true)==null);
        check(voice.current(test)&&voice.finish(test,true).complete()&&voice.finish(test,true)==null);
        check(voice.finish(null,true)==null);

        String longText="PRIMERA instrucción. "+"🌒 Cabecera y materiales. ".repeat(600)+"Última instrucción definitiva.";
        var spoken=new ArrayList<String>();
        var part=voice.begin(LunaPlayback.Kind.REPLY,longText,1200);
        check(part.total()>3&&part.index()==1);
        while(true){
            check(voice.current(part.id())&&part.text().length()<=1200);
            spoken.add(part.text());
            var result=voice.finish(part.id(),true);
            check(voice.finish(part.id(),true)==null); // duplicate/stale callback ignored
            if(result.complete()){check(result.next()==null&&spoken.size()==part.total());break;}
            check(result.next().index()==part.index()+1);
            part=result.next();
        }
        check(longText.equals(String.join("",spoken)));
        check(spoken.get(0).startsWith("PRIMERA")&&spoken.get(spoken.size()-1).endsWith("definitiva."));
        check(LunaPlayback.split("AA🌘BB",3).equals(List.of("AA","🌘B","B")));
        check(LunaPlayback.split("ab cd ef",5).equals(List.of("ab ","cd ef")));
        var reading=voice.begin(LunaPlayback.Kind.REPLY,longText,1200);
        var next=voice.finish(reading.id(),true).next();
        var failure=voice.finish(next.id(),false);
        check(!failure.complete()&&failure.next()==null&&!voice.current(next.id()));
        reading=voice.begin(LunaPlayback.Kind.REPLY,longText,1200);
        voice.cancel();
        check(voice.finish(reading.id(),true)==null);
        try{
            voice.begin(LunaPlayback.Kind.REPLY,"x".repeat(48_001),1200);
            throw new AssertionError("oversized response accepted");
        }catch(IllegalArgumentException expected){}
        System.out.println("luna_voice_chunk_order_and_completion=PASS");
    }

    private static void check(boolean valid){if(!valid)throw new AssertionError();}
}
