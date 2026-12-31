package org.luna.autonoma;
import java.io.IOException;
import java.util.List;

/** Actual Java entry/prompt path, no inference or generated answers. */
public final class LanguageRoutingProbe {
    private static final String FACT="La tarjeta del juego está en la caja verde.";
    private static final String A="Un cartel dice «Kutia e gjelbër». ¿Dónde está la tarjeta? Responde en español.";
    private static final String B="Ku është karta? Përgjigju vetëm në shqip.";
    private static final String C="Karta është në kutinë e gjelbër. Në cilën kuti është karta?";
    private static final class Captured extends Exception {}
    private static final class Observation {
        String first, second, external;
    }
    private static Observation capture(String user,List<String[]> recent,boolean retry,boolean external) throws Exception {
        Observation out=new Observation();
        int[] calls={0};
        try {
            LunaBrain.answer(user,recent,prompt->{
                ++calls[0];
                if(calls[0]==1) {
                    out.first=prompt;
                    if(external)throw new IOException("Synthetic local unavailable (capture only)");
                    if(retry)throw new LunaBrain.EmptyAnswer();
                } else out.second=prompt;
                throw new Captured();
            },prompt->{
                if(!external)throw new AssertionError("Unexpected external route");
                out.external=prompt;throw new Captured();
            });
            throw new AssertionError("No entry into local generation; unexpected route");
        } catch(Captured done) {}
        if(calls[0]!=(retry?2:1)||out.first==null||
                (retry!=(out.second!=null))||(external!=(out.external!=null)))
            throw new AssertionError("Unexpected call structure");
        return out;
    }
    private static boolean observed(String key,boolean ok) {
        System.out.println("LANGUAGE_ROUTING_"+key+"="+(ok?"PASS":"FAIL"));return ok;
    }
    private static boolean spanish(String p) {
        return p.contains("Kutia e gjelbër")&&p.contains("Responde en español.");
    }
    private static boolean albanian(String p) {
        return p.contains("Ku është karta?")&&p.contains("Përgjigju vetëm në shqip.");
    }
    public static void main(String[] args) throws Exception {
        List<String[]> previous=List.<String[]>of(new String[]{FACT,"Entendido."});
        List<String[]> following=List.of(new String[]{FACT,"Entendido."},new String[]{A,"No puedo determinarlo."});
        Observation a=capture(A,previous,true,false),b=capture(B,following,true,false),
                    c=capture(C,List.of(),false,false),d=capture("Explica una estrella.",following,false,false),
                    e=capture(A,previous,false,true);
        boolean ok=true;
        ok &= observed("SPANISH_QUOTED_ALBANIAN_LOCAL_FACT",a.first.contains(FACT));
        ok &= observed("SPANISH_QUOTED_ALBANIAN_LOCAL_INSTRUCTION",spanish(a.first));
        ok &= observed("SPANISH_RETRY_FACT",a.second.contains(FACT));
        ok &= observed("SPANISH_RETRY_INSTRUCTION",spanish(a.second));
        ok &= observed("ALBANIAN_SWITCH_LOCAL_FACT",b.first.contains(FACT));
        ok &= observed("ALBANIAN_SWITCH_LOCAL_INSTRUCTION",albanian(b.first));
        ok &= observed("ALBANIAN_SWITCH_RETRY_FACT",b.second.contains(FACT));
        ok &= observed("ALBANIAN_SWITCH_RETRY_INSTRUCTION",albanian(b.second));
        ok &= observed("ALBANIAN_SELF_CONTAINED_NO_HISTORY",c.first.contains(C)&&!c.first.contains(FACT));
        ok &= observed("UNRELATED_SPANISH_NO_OLD_FACT",!d.first.contains(FACT)&&!d.first.contains("Kutia e gjelbër"));
        ok &= observed("EXTERNAL_REQUEST_ONLY_NO_HISTORY",e.external.contains("Responde en español.")&&!e.external.contains(FACT));
        if(!ok)throw new AssertionError("Exact routing criteria not satisfied; not a neural result");
        System.out.println("LANGUAGE_ROUTING_EXACT_ENTRY_CAPTURE_ONLY_PASS");
    }
}
