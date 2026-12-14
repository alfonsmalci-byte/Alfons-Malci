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
import java.util.regex.Pattern;

/** Bounded, exact-match facts supplied explicitly by the owner. No inference or external route. */
final class ConfirmedFacts {
    static final int LIMIT=12;
    static final int LABEL=48;
    static final int VALUE=280;
    private static final String VERSION="luna-facts-1";
    private static final Pattern ASK=Pattern.compile(
        "^¿? *qu[eé] (?:tienes guardado como|dato (?:tienes guardado|guardaste) (?:con la etiqueta|como))(?=$|[\\s?«\"])",
        Pattern.CASE_INSENSITIVE|Pattern.UNICODE_CASE);
    private ConfirmedFacts() {}

    /**
     * Explicit question about a private label, not a classifier for other requests.
     * Return null when the user has not used either supported question form.
     */
    static String requestedLabel(String input) {
        if(input==null)return null;
        String line=input.strip();
        var match=ASK.matcher(line);
        if(!match.find())return null;
        if(line.length()>180)throw new IllegalArgumentException("Usa solo una etiqueta para consultar un dato.");
        String rest=line.substring(match.end()).strip();
        if(rest.endsWith("?"))rest=rest.substring(0,rest.length()-1).strip();
        if(rest.length()>=2&&(rest.startsWith("«")&&rest.endsWith("»")||rest.startsWith("\"")&&rest.endsWith("\"")))
            rest=rest.substring(1,rest.length()-1).strip();
        if(rest.codePoints().anyMatch(c->c=='?'||c=='¿'||c=='«'||c=='»'||c=='"'))
            throw new IllegalArgumentException("Usa solo una etiqueta para consultar un dato.");
        return label(rest);
    }

    /** Invoked exclusively after opening the private input dialog. */
    static String privateLabel(String input) {
        String found=requestedLabel(input);
        if(found!=null)return found;
        return label(input);
    }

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
