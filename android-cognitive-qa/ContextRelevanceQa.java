package org.luna.autonoma;

import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.atomic.AtomicInteger;

public final class ContextRelevanceQa {
    private static void require(boolean ok,String label) {
        if(!ok)throw new AssertionError(label);
    }
    private static String prompt(String request,List<String[]> recent) {
        return LunaContext.prompt(request,LunaContext.relevantLocalHistory(request,recent));
    }
    public static void main(String[] args)throws Exception {
        String[] thermometer={"Para que sirve un termometro?","TEMPERATURA_ANTERIOR: mide temperatura."};
        String[] window={"Explica en una frase por que se empana una ventana fria.","VENTANA_ANTERIOR: temperatura del vidrio."};
        String[] bottle={"Tengo una caja roja y una botella azul. Escribe una frase sobre la botella.","La botella azul."};
        List<String[]> warm=new ArrayList<>(List.of(thermometer,window));
        String windowPrompt=prompt(window[0],List.<String[]>of(thermometer));
        require(!windowPrompt.contains("TEMPERATURA_ANTERIOR"),"new window topic");
        String seedPrompt=prompt(bottle[0],warm);
        require(!seedPrompt.contains("TEMPERATURA_ANTERIOR")&&!seedPrompt.contains("VENTANA_ANTERIOR"),"new bottle topic");
        List<String[]> followHistory=new ArrayList<>(List.of(thermometer,window,bottle));
        String follow="Ahora di solo el color de la botella.";
        String followPrompt=prompt(follow,followHistory);
        require(followPrompt.contains(bottle[0])&&!followPrompt.contains("VENTANA_ANTERIOR"),"anchored followup");
        require(followHistory.size()==3&&followHistory.get(1)==window&&warm.get(0)==thermometer,"history not mutated");
        String related=prompt("Describe un termometro.",warm);
        require(related.contains("TEMPERATURA_ANTERIOR")&&!related.contains("VENTANA_ANTERIOR"),"matching user topic only");
        String[] assistantOnly={"Cuanto cuesta un libro?","BOTELLA: azul"};
        require(!prompt(bottle[0],List.<String[]>of(assistantOnly)).contains("BOTELLA:"),"assistant hallucination is not an anchor");
        require(prompt("Explica lo de antes.",warm).contains("TEMPERATURA_ANTERIOR"),"ambiguous reference");
        require(prompt("Continua esa historia sin cambiar el lugar.",followHistory).contains("VENTANA_ANTERIOR"),"narrative unchanged");
        require(prompt("Explain this in English.",warm).contains("TEMPERATURA_ANTERIOR"),"other language conservative");
        require(!prompt("Cambiemos de tema: que es una estrella?",warm).contains("Historial citado"),"explicit topic reset");
        require(!prompt("Es cierto que una ventana fria debe alcanzar 100 grados Celsius para empanarse?",List.<String[]>of(bottle)).contains("Historial citado"),"self-contained premise uses no unrelated answer");
        var calls=new AtomicInteger();
        var result=LunaBrain.answer(bottle[0],warm,modelPrompt->{
            require(!modelPrompt.contains("TEMPERATURA_ANTERIOR")&&!modelPrompt.contains("VENTANA_ANTERIOR"),"retry must not reintroduce unrelated history");
            return calls.incrementAndGet()==1?"Hola":"La botella azul tiene un tapón.";
        },null);
        require(result.route==LunaBrain.Route.LOCAL&&calls.get()==2&&result.text.contains("botella azul"),"real local router retry input");
        var kept=LunaBrain.answer(follow,followHistory,modelPrompt->{
            require(modelPrompt.contains(bottle[0])&&!modelPrompt.contains("VENTANA_ANTERIOR"),"anchored actual local router");
            return "Azul";
        },null);
        require(kept.text.equals("Azul"),"anchored response");
        System.out.println("LUNA_CONTEXT_RELEVANCE_HOST_PASS");
    }
}
