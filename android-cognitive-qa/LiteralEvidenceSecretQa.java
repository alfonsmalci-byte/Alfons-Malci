package org.luna.autonoma;
import java.util.List;
public final class LiteralEvidenceSecretQa {
    static void req(boolean ok,String name){if(!ok)throw new AssertionError(name);}
    public static void main(String[] args) {
        String[] unsafe={"El proveedor: API_KEY=synthetic123",
            "El proveedor: mi api\u200bkey es synthetic123",
            "El proveedor: mi clave de API es synthetic123",
            "El proveedor: mi clave de acceso es synthetic123",
            "El proveedor: secret=synthetic123"};
        for(String text:unsafe){
            req(!LiteralEvidence.eligible(text),"explicit credential marker");
            String reply=LiteralEvidence.reply("proveedor",List.of(text,"El proveedor es una empresa de prueba."));
            req(!reply.contains("synthetic123")&&reply.contains("empresa de prueba"),"legacy content omitted; ordinary match retained");
        }
        req(LiteralEvidence.eligible("El apiario tiene flores"),"ordinary word");
        req(LiteralEvidence.eligible("La plaza está abierta"),"ordinary Spanish");
        req(LiteralEvidence.eligible("سلام دنیا"),"ordinary RTL");
        req(LiteralEvidence.eligible("👩\u200d💻"),"legitimate joiner");
        req(!LiteralEvidence.eligible("Lu\u200bna: dato"),"existing hidden quote guard");
        req(!LiteralEvidence.eligible("texto\u202eoculto"),"existing direction guard");
        System.out.println("LUNA_LITERAL_SECRET_MARKERS_16_CHECKS_PASS");
    }
}
