package org.luna.autonoma;
import java.util.List;

public final class ActorEvidenceQa {
    private static void req(boolean value,String label){if(!value)throw new AssertionError(label);}
    private static String ask(String q,String... evidence){ActorEvidence.Intent i=ActorEvidence.query(q);req(i!=null,q);return ActorEvidence.reply(i,List.of(evidence));}
    public static void main(String[] args){
        req(ask("¿Quién arregló la lámpara?","Ayer mi prima arregló la lámpara del taller; yo solamente traje las piezas.").contains("tu prima"),"prior 1");
        req(ask("¿Quién cambió la rueda?","Mi hermano cambió la rueda; yo compré la herramienta.").contains("tu hermano"),"prior 2");
        req(ask("¿Quién empaquetó las herramientas?","Yo empaqueté las herramientas. Tú me ayudaste a hacer una lista.").contains("tú realizaste"),"prior 3");
        req(ask("¿Quién envió el archivo de prueba?","Te envié el archivo de prueba.","Tú no me enviaste la factura.").contains("tú realizaste"),"prior 4");
        for(String t:List.of("Anota que mi hermano hizo el dibujo.","Anota que yo hice la lista.","Anota que tu hiciste el informe.","Anota que Alicia pintó la pared."))req(Boolean.TRUE.equals(ActorEvidence.teaching(t)),t);
        for(String t:List.of("Anota que no hice la lista.","Anota que quizá mi hermano hizo el dibujo.","Anota que mi hermano hizo el dibujo. No sé.","Anota que mi planta es verde."))req(Boolean.FALSE.equals(ActorEvidence.teaching(t)),t);
        req(ask("Quien hizo el dibujo?","Anota que mi hermano hizo el dibujo.").contains("tu hermano"),"noted report");
        req(ask("Quien hizo la lista?","Anota que yo hice la lista.").contains("tú realizaste"),"noted user");
        req(ask("Quien hizo el informe?","Anota que tu hiciste el informe.").contains("no acredita"),"noted Luna");
        req(ask("Quien hizo el dibujo?","Anota que mi hermano hizo el dibujo.","Anota que mi prima hizo el dibujo.").contains("ambiguos"),"contradiction");
        req(ask("¿Quién pintó la puerta?","Mi hermano no pintó la puerta.").contains("ambiguos"),"negative");
        req(ask("¿Quién envió el archivo?","El vendedor dijo que mi hermano envió el archivo.").contains("ambiguos"),"reported speech");
        req(ask("¿Quién arregló la lámpara?","Alicia arregló la lámpara del taller.","Alicia arregló la lámpara del salón.").contains("ambiguos"),"different objects");
        req(ask("¿Quién reparó la puerta?","El técnico reparó la puerta.").contains("el técnico"),"independent agent");
        req(ask("¿Quién escribió el libro?","Mi hermano pintó una pared.")==null,"generic routing");
        req(ask("¿Según lo que te dije, quién hizo la lista?","Mi hermano pintó la puerta.").contains("No encontré"),"explicit abstention");
        req(ask("¿Según lo que te dije, quién hizo la lista?","Luna: Mi hermano hizo la lista.","Mi token es ejemplo.","Anota que quizá mi hermano hizo la lista.").contains("No encontré"),"untrusted records");
        for(String t:List.of("Quien hizo la lista","¿Quién hará la lista?","Haz la lista","¿Quién inventó el teléfono?","¿Quién hizo la lista o el informe?"))req(ActorEvidence.query(t)==null,t);
        req(Boolean.TRUE.equals(ActorEvidence.teaching("Anota que mi hermano cambio la rueda.")),"third-person typo");
        req(Boolean.TRUE.equals(ActorEvidence.teaching("Anota que mi madre pago la factura.")),"third-person payment report");
        req(ask("Quien cambio la rueda?","Anota que mi hermano cambio la rueda.").contains("tu hermano"),"unaccented recall");
        req(ask("Quien pago la factura?","Anota que mi madre pago la factura.").contains("tu madre"),"payment not proven");
        req(ask("Quien cambio la rueda?","Yo cambio la rueda.").contains("ambiguos"),"present not past");
        for(String t:List.of("Anota que Yo cambio la rueda.","Anota que yo cambio la rueda.","Anota que te envie la nota.","Anota que yo envie la nota."))req(Boolean.FALSE.equals(ActorEvidence.teaching(t)),t);
        req(ActorEvidence.query("Quien cambia la rueda?")==null,"present query not intercepted");
        req(ask("Segun lo que te dije, quien arreglo la lámpara?","Anota que Alicia arreglo la lampara.").contains("No encontré"),"distinct accent object not guessed");
        System.out.println("LUNA_ACTOR_EVIDENCE_JAVA_PASS");
    }
}
