package org.luna.autonoma;

import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.DataInputStream;
import java.io.DataOutputStream;
import java.io.IOException;
import java.text.Normalizer;
import java.util.LinkedHashMap;
import java.util.Locale;
import java.util.Map;

/** Bounded, exact-match facts supplied explicitly by the owner. No inference or external route. */
final class ConfirmedFacts {
    static final int LIMIT=12;
    static final int LABEL=48;
    static final int VALUE=280;
    private static final String VERSION="luna-facts-1";
    private ConfirmedFacts() {}

    static String label(String s){return valid(s,LABEL,"Escribe una etiqueta de hasta 48 caracteres.");}
    static String value(String s){return valid(s,VALUE,"Escribe un dato de hasta 280 caracteres.");}
    private static String valid(String s,int limit,String hint) {
        String n=Normalizer.normalize(s==null?"":s.strip(),Normalizer.Form.NFC);
        if(n.isBlank()||n.length()>limit||n.codePoints().anyMatch(c->Character.isISOControl(c)
                || Character.getType(c)==Character.FORMAT || Character.getType(c)==Character.SURROGATE))
            throw new IllegalArgumentException(hint);
        return n;
    }
    static String key(String label){return valid(label(label).toLowerCase(Locale.ROOT),LABEL,"Etiqueta demasiado larga.");}
    static byte[] encode(Map<String,String> facts) throws IOException {
        if(facts.size()>LIMIT)throw new IOException("Registro privado lleno.");
        var sink=new ByteArrayOutputStream();
        try(var out=new DataOutputStream(sink)) {
            out.writeUTF(VERSION);
            out.writeByte(facts.size());
            for(var e:facts.entrySet()) {
                if(!key(e.getKey()).equals(e.getKey())||!value(e.getValue()).equals(e.getValue()))
                    throw new IOException("Registro privado inválido.");
                out.writeUTF(e.getKey()); out.writeUTF(e.getValue());
            }
        }
        byte[] raw=sink.toByteArray();
        if(raw.length>MemoryEnvelope.MAX_BYTES)throw new IOException("Registro privado demasiado grande.");
        return raw;
    }
    static Map<String,String> decode(byte[] bytes) throws IOException {
        if(bytes.length>MemoryEnvelope.MAX_BYTES)throw new IOException("Registro privado demasiado grande.");
        var facts=new LinkedHashMap<String,String>();
        try(var in=new DataInputStream(new ByteArrayInputStream(bytes))) {
            if(!VERSION.equals(in.readUTF()))throw new IOException("Versión privada incompatible.");
            int count=in.readUnsignedByte();
            if(count>LIMIT)throw new IOException("Registro privado lleno.");
            for(int i=0;i<count;i++){
                String key=in.readUTF(),value=in.readUTF();
                if(!key(key).equals(key)||!value(value).equals(value)||facts.put(key,value)!=null)
                    throw new IOException("Registro privado inválido.");
            }
            if(in.read()!=-1)throw new IOException("Registro privado inválido.");
            return facts;
        }catch(IllegalArgumentException ex){throw new IOException("Registro privado inválido.");}
    }
}
