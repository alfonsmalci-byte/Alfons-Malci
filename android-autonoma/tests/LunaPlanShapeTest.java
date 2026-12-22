package org.luna.autonoma;

import java.util.List;
import java.util.concurrent.atomic.AtomicInteger;

public final class LunaPlanShapeTest {
    private static final String REQUEST="Dame tres formas de mejorar Luna sin bloquear el móvil. Elige una y escribe su desventaja.";
    private static final String OPTIONS="A. Acota el historial que recibe el modelo.\n"
        +"B. Aplaza los trabajos cuando haya otras apps activas.\n"
        +"C. Añade un ajuste de memoria que el usuario controle.";
    private static final String END="Elijo A porque reduce el texto procesado; desventaja: se pierde parte del contexto.";
    private static void check(boolean value){ if(!value)throw new AssertionError(); }
    public static void main(String[] args) throws Exception {
        LunaPlanShape plan=LunaPlanShape.detect(REQUEST);
        check(plan!=null && !plan.complete(OPTIONS) && plan.complete(OPTIONS+"\n"+END));
        check(plan.optionsOnly(OPTIONS).equals(OPTIONS));
        check(plan.complete(OPTIONS+"\n"+END.replace("Elijo A", "Elijo **A**")));
        check(plan.complete(OPTIONS+"\n"+END.replace("Elijo A", "**Elijo A**")));
        check(!plan.complete(OPTIONS+"\n"+END.replace("Elijo A", "Elijo A**")));
        check(!plan.complete(OPTIONS+"\n"+END.replace("Elijo A", "Elijo **E**")));
        for (String label : List.of("contra", "contras", "limitaciones")) {
            check(plan.complete(OPTIONS+"\n"+END.replace("desventaja", label)));
            check(!plan.complete(OPTIONS+"\nElijo A sin dar motivos; "+label
                +": porque se pierde parte del contexto."));
        }
        // A decision must use the identifiers actually present in the list and explain
        // its reason before the disadvantage, not somewhere in the disadvantage.
        check(!plan.complete(OPTIONS+"\nElijo 1 porque reduce el texto procesado; desventaja: se pierde parte del contexto."));
        check(!plan.complete(OPTIONS+"\nElijo A sin dar motivos; desventaja: porque se pierde parte del contexto."));
        check(plan.complete(OPTIONS.replace("A.", "1.").replace("B.", "2.").replace("C.", "3.")+"\n"+END.replace("Elijo A", "Elijo 1")));
        check(!plan.complete(OPTIONS+"\nElijo E porque vale para el móvil; desventaja: tiene un coste adicional."));
        check(!plan.complete(OPTIONS+"\nElijo A porque reduce el texto procesado; desventaja: no tiene ninguna."));
        check(!plan.complete(OPTIONS+"\nElijo A porque reduce el texto procesado; desventaja: se pierde parte"));
        check(!plan.complete(OPTIONS.replace("B. Aplaza los trabajos cuando haya otras apps activas.",
            "B. Acota el historial que recibe el modelo.")+"\n"+END));
        check(LunaPlanShape.detect("Traduce: "+REQUEST)==null);
        check(LunaPlanShape.detect("Dame tres formas de mejorar el móvil")==null);
        check(LunaPlanShape.detect("Sugiere dos estrategias de ahorro, recomienda una y explica su desventaja.")!=null);
        AtomicInteger calls=new AtomicInteger();
        var result=LunaBrain.answer(REQUEST,List.of(),prompt->{
            if(calls.incrementAndGet()==1)return OPTIONS;
            check(prompt.contains(REQUEST)&&prompt.contains(OPTIONS)&&prompt.contains("una sola línea"));
            return END;
        },p->{throw new AssertionError("Unexpected external route");});
        check(result.route==LunaBrain.Route.LOCAL&&calls.get()==2&&result.text.equals(OPTIONS+"\n"+END));
        calls.set(0);
        result=LunaBrain.answer(REQUEST,List.of(),prompt->{calls.incrementAndGet();return OPTIONS+"\n"+END;},null);
        check(calls.get()==1&&result.text.equals(OPTIONS+"\n"+END));
        calls.set(0);
        try {
            LunaBrain.answer(REQUEST,List.of(),prompt->{calls.incrementAndGet();return OPTIONS;},null);
            throw new AssertionError("Partial plan was accepted");
        } catch(java.io.IOException expected) {check(calls.get()==2&&expected.getMessage().contains("borrador"));}
        System.out.println("LUNA_EXPLICIT_PLAN_SHAPE_AND_ONE_RETRY_PASS");
    }
}
