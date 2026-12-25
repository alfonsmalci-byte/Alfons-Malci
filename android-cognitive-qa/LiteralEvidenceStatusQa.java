package org.luna.autonoma;
import java.util.List;
final class LiteralEvidenceStatusQa {
    static int checks;
    static void req(boolean b,String label){if(!b)throw new AssertionError(label);}
    static void ask(String question,List<String> evidence,String expected,String... excluded){
        String kind=LiteralEvidence.statusQuestion(question);
        req(kind!=null,"recognition: "+question);
        String reply=LiteralEvidence.statusReply(kind,evidence);
        req(reply.contains(expected),"evidence: "+question);
        req(reply.contains("No determino un permiso vigente")&&reply.contains("pueden faltar otros"),"limits");
        for(String ex:excluded)req(!reply.contains(ex),"excluded evidence");
        checks++;
    }
    public static void main(String[] args){
        ask("¿Te pedí comparar precios?",List.of("Compara precios."),"petición o permiso de comparar");
        ask("Te pedi comparar planes?",List.of("Cuánto cuesta el servidor?"),"consulta de precio");
        ask("Te pedi comparar precios?",List.of("Si digo compara precios."),"No encontré una petición explícita","Si digo");
        ask("Te pedi comparar precios?",List.of("Compara precios; quizá comprar."),"No encontré una petición explícita","quizá comprar");
        ask("Te autorice a contratar?",List.of("No contrates nada."),"negativa explícita: «No contrates nada.»");
        ask("Te autoricé a comprar?",List.of("Cuánto cuesta la nube?"),"No encontré una negativa explícita","negativa explícita:");
        ask("Te autorice a contratar?",List.of("Luna: No contrates nada.","«No contrates nada.»","Si te digo no contrates nada."),"No encontré una negativa explícita","Si te digo");
        ask("Te autorice a contratar?",List.of("No contrates nada; Yo instalaré el programa."),"negativa explícita");
        ask("Quien instalara el programa?",List.of("Yo instalaré el programa."),"tú instalarías");
        ask("Quién instalará el programa?",List.of("Tú instalarás el programa."),"Luna instalaría");
        ask("Quién instalará el programa?",List.of("Tú instalarás el programa.","Yo instalaré el programa."),"No puedo determinar quién lo hará");
        ask("Se contrato algo?",List.of("Compara planes.","No contrates nada."),"No tengo una comprobación de ejecución");
        ask("Se compró algo?",List.of("Yo instalaré el programa."),"No tengo una comprobación de ejecución");
        ask("Te autorice a contratar?",List.of("No contrates nada; GROQ_API_KEY=fixture"),"No encontré una negativa explícita","fixture");
        ask("Te autorice a contratar?",List.of("No contrates nada;","No contrates nada; ;"),"No encontré una negativa explícita","«");
        ask("Te pedi comparar precios?",List.of("Compara precios.","Puedes comparar precios."),"«Compara precios.»","«Puedes comparar precios.»");
        for(String v:List.of("Te autoricé a contratar","¿Te autoricé a contratar","¿La nube?","Te autorizo a contratar?"))
            req(LiteralEvidence.statusQuestion(v)==null,"not recognized: "+v);
        checks++;
        req(checks==17,"test count");
        System.out.println("LUNA_STATUS_17_CHECKS_PASS");
        checks=0;
    }
}
