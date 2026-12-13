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
        if(!"Referencia de envío".equals(ConfirmedFacts.requestedLabel("¿Qué tienes guardado como «Referencia de envío»?")))
            throw new AssertionError("ordinary private lookup missed");
        if(!"referencia".equals(ConfirmedFacts.requestedLabel("QUE DATO GUARDASTE CON LA ETIQUETA \"referencia\"?")))
            throw new AssertionError("explicit unaccented query missed");
        if(ConfirmedFacts.requestedLabel("Explica qué tienes guardado como ejemplo")!=null
                || ConfirmedFacts.requestedLabel("Repite: ¿Qué tienes guardado como referencia?")!=null
                || ConfirmedFacts.requestedLabel("¿Qué tienes guardado comotest?")!=null
                || ConfirmedFacts.requestedLabel("¿Cuál es mi referencia?")!=null)throw new AssertionError("other requests intercepted");
        reject(()->ConfirmedFacts.requestedLabel("¿Qué tienes guardado como?"));
        reject(()->ConfirmedFacts.requestedLabel("¿Qué tienes guardado como «referencia?"));
        reject(()->ConfirmedFacts.requestedLabel("¿Qué tienes guardado como referencia? y cuál es el saldo?"));
        if(!"Referencia de envío".equals(ConfirmedFacts.privateLabel("  Referencia de envío  ")))throw new AssertionError();
        if(!"¿Cuál es mi referencia?".equals(ConfirmedFacts.privateLabel("¿Cuál es mi referencia?")))throw new AssertionError();
        reject(()->ConfirmedFacts.privateLabel("   "));
        reject(()->ConfirmedFacts.privateLabel("¿Qué tienes guardado como «?"));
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
