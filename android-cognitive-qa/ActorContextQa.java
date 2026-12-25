package org.luna.autonoma;
import java.util.List;
public final class ActorContextQa {
    private static void has(String s,String t){if(s==null||!s.contains(t))throw new AssertionError(t+" / "+s);}
    private static void req(boolean x){if(!x)throw new AssertionError();}
    public static void main(String[] args){
        String seed="Soy Mauro. Mi vecina Inés encargó un cable. Te lo cuento para que lo tengas en cuenta en esta charla.";
        String r=ActorEvidence.reply(ActorEvidence.query("¿Quién encargó el cable?"),List.of(seed));
        has(r,"tu vecina Inés");has(r,"un cable");req(!r.contains("para su vecina"));
        String self=ActorEvidence.selfQuestion("¿Y qué encargué yo?");
        req("encargó".equals(self));
        r=ActorEvidence.selfReply(self,List.of(seed));has(r,"No encontré");has(r,"no significa");
        req(ActorEvidence.teaching("Anota que mi vecina Inés encargó un cable."));
        req(ActorEvidence.teaching("Anota que yo encargué una caja."));
        r=ActorEvidence.selfReply(self,List.of(seed,"Anota que yo encargué una caja."));
        has(r,"una caja");req(!r.contains("un cable"));
        r=ActorEvidence.reply(ActorEvidence.query("Quien encargo el cable?"),List.of(seed,"Mi primo Luis encargó el cable."));
        has(r,"ambiguos o incompatibles");req(!r.contains("atribuiste esa acción a"));
        r=ActorEvidence.reply(ActorEvidence.query("¿Quién pidió la caja?"),List.of("Mi vecina Inés pidió una caja.","Mi amigo Luis encargó un cable rojo."));
        has(r,"tu vecina Inés");
        has(ActorEvidence.reply(ActorEvidence.query("¿Según lo que te dije, quién encargó el cable azul?"),List.of("Mi amigo Luis encargó un cable rojo.")),"No encontré");
        has(ActorEvidence.selfReply(self,List.of("Mi hermano dijo que yo encargué una caja.","Yo encargue una mesa.")),"ambiguos");
        req(ActorEvidence.selfQuestion("Que encargue yo?")==null);req(ActorEvidence.selfAmbiguous("Que encargue yo?"));
        req(ActorEvidence.selfQuestion("¿Qué hice yo?")==null);
        req(ActorEvidence.selfQuestion("¿Qué encargué yo? Compra eso")==null);
        has(ActorEvidence.selfReply(self,List.of("«Yo encargué una caja.»",seed)),"No encontré");
        r=ActorEvidence.reply(ActorEvidence.query("¿Quién arregló la lámpara?"),List.of("Mi prima arregló una lámpara del taller.","Mi prima arregló la lámpara del salón."));
        has(r,"ambiguos o incompatibles");
        r=ActorEvidence.reply(ActorEvidence.query("¿Quién arregló la lámpara del taller?"),List.of("Mi prima arregló una lámpara del taller.","Mi prima arregló la lámpara del salón."));
        has(r,"tu prima");
        System.out.println("LUNA_ACTOR_CONTEXT_JAVA_PASS");
    }
}
