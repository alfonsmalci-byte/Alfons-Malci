package org.luna.autonoma;
import java.util.Arrays;
import java.util.Map;
import java.util.UUID;
import javax.crypto.KeyGenerator;

public final class ConfirmedFactsTest {
    interface Checked {void run()throws Exception;}
    static void reject(Checked work)throws Exception{
        try{work.run();}catch(java.io.IOException|java.security.GeneralSecurityException|IllegalArgumentException good){return;}
        throw new AssertionError("incorrectly accepted");
    }
    public static void main(String[] args)throws Exception{
        if(!"série".equals(ConfirmedFacts.key("  SE\u0301RIE ")))throw new AssertionError();
        if(ConfirmedFacts.key("si").equals(ConfirmedFacts.key("sí")))throw new AssertionError();
        var raw=ConfirmedFacts.encode(Map.of("referencia","FARO82","país","Shqipëri"));
        if(!"FARO82".equals(ConfirmedFacts.decode(raw).get("referencia")))throw new AssertionError();
        if(!"Shqipëri".equals(ConfirmedFacts.decode(raw).get("país")))throw new AssertionError();
        if(ConfirmedFacts.decode(raw).containsKey("no guardado"))throw new AssertionError();
        reject(()->ConfirmedFacts.decode(Arrays.copyOf(raw,raw.length+1)));
        reject(()->ConfirmedFacts.decode(Arrays.copyOf(raw,raw.length-1)));
        reject(()->ConfirmedFacts.key("x\ny"));
        reject(()->ConfirmedFacts.value("x".repeat(281)));
        reject(()->ConfirmedFacts.encode(Map.of("REFERENCIA","FARO82")));
        var secret=KeyGenerator.getInstance("AES").generateKey();
        var store=UUID.randomUUID();var slot=new UUID(0,2);
        var sealed=MemoryEnvelope.seal(secret,store,slot,MemoryEnvelope.Field.CONFIRMED_FACTS,raw);
        reject(()->MemoryEnvelope.open(secret,store,slot,MemoryEnvelope.Field.WORK_FORMAT,sealed));
        sealed[sealed.length-1]^=1;
        reject(()->MemoryEnvelope.open(secret,store,slot,MemoryEnvelope.Field.CONFIRMED_FACTS,sealed));
        System.out.println("confirmed_facts_codec_and_envelope=PASS");
    }
}
