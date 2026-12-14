package org.luna.autonoma;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Map;

/** Private, exact report from owner-confirmed data: not inference or free-form context. */
final class ConfirmedFactSheet {
    static final int MAX_FIELDS=6;
    static final int MAX_INPUT=(ConfirmedFacts.LABEL+1)*MAX_FIELDS;
    private static final String LIMIT="Escribe de una a seis etiquetas, una por línea.";
    record Label(String display,String key) {}
    private ConfirmedFactSheet() {}

    static List<Label> parse(String input){
        if(input==null||input.length()>MAX_INPUT)throw new IllegalArgumentException(LIMIT);
        var result=new ArrayList<Label>();
        var seen=new HashSet<String>();
        for(String line:input.split("\\r\\n|\\n",-1)){
            if(line.isBlank())continue;
            if(result.size()==MAX_FIELDS)throw new IllegalArgumentException(LIMIT);
            String display=ConfirmedFacts.label(line),key=ConfirmedFacts.key(display);
            if(!seen.add(key))throw new IllegalArgumentException("Hay una etiqueta repetida.");
            result.add(new Label(display,key));
        }
        if(result.isEmpty())throw new IllegalArgumentException(LIMIT);
        return List.copyOf(result);
    }

    static String render(List<Label> requested,Map<String,String> facts){
        var summary=new StringBuilder();
        for(Label label:requested){
            if(summary.length()>0)summary.append("\n\n");
            summary.append(label.display()).append('\n');
            String value=facts.get(label.key());
            if(value==null)summary.append("Sin dato confirmado");
            else summary.append("Dato confirmado: ").append(value);
        }
        return summary.toString();
    }
}
