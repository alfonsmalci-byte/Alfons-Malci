package org.luna.autonoma;
import java.util.List;

final class MemoryPunctuationQa {
    private static void req(boolean value,String label){if(!value)throw new AssertionError(label);}
    private static final String GREEN="Recuerda que mi color favorito es verde.";
    private static final String BLUE="Corrige mi color favorito: ahora es azul, ya no verde.";
    private static final List<String> CORRECTED=List.of(BLUE,GREEN);
    private static ExplicitMemory.Result query(String text,List<String> evidence){
        ExplicitMemory.Intent i=ExplicitMemory.detect(text);
        req(i!=null&&i.kind().equals("query"),"exact query route: "+text);
        ExplicitMemory.Result r=ExplicitMemory.answer(i,evidence,null);
        req(!r.directSource(),"query not a teaching");
        return r;
    }
    private static void corrected(String text){
        String r=query(text,CORRECTED).reply();
        req(r.contains("«azul»")&&!r.contains("«verde»"),"correction retrieved: "+text);
    }
    public static void main(String[] args){
        req(args.length==1,"mode");
        if(args[0].equals("baseline")){
            corrected("Que sabes de mi color favorito?");
            req(ExplicitMemory.detect("Que sabes de mi color favorito")==null,"baseline missing exact no-question-mark route");
            req(ExplicitMemory.detect("Cual es mi color favorito")==null,"baseline missing second exact query route");
            System.out.println("LUNA_MEMORY_MISSING_TERMINAL_QUESTION_BASELINE_REPRODUCED");
            return;
        }
        req(args[0].equals("fixed"),"mode");
        corrected("Que sabes de mi color favorito");
        corrected("Cual es mi color favorito");
        corrected("¿Qué recuerdas de mi color favorito");
        corrected("¿Qué sabes de mi color favorito?");
        corrected("  Que sabes de mi color favorito  ");
        req(query("Que sabes de mi ciudad favorita",CORRECTED).reply().contains("No encontré"),"unknown not invented");
        req(query("Cual es mi color favorito",List.of(GREEN)).reply().contains("«verde»"),"original retained");
        req(ExplicitMemory.detect("Cual es mi nombre")==null,"separate profile route");
        req(ExplicitMemory.detect("Me pregunto que sabes de mi color favorito")==null,"not an exact query");
        req(ExplicitMemory.detect("Hola")==null,"not normal conversation");
        req(ExplicitMemory.detect("Que sabes de mi color favorito??").kind().equals("invalid-query"),"malformed query rejected");
        req(ExplicitMemory.detect("Que sabes de mi").kind().equals("summary"),"existing summary unchanged");
        System.out.println("LUNA_MEMORY_OPTIONAL_TERMINAL_QUESTION_12_PASS");
    }
}
