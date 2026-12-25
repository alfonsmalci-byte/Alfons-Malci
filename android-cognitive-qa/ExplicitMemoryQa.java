package org.luna.autonoma;
import java.util.ArrayList;
import java.util.List;

final class ExplicitMemoryQa {
    static int checks;
    static void req(boolean value,String label){if(!value)throw new AssertionError(label);}
    static ExplicitMemory.Result ask(String text,List<String> evidence,String name,boolean tag,String contains,String... forbidden){
        ExplicitMemory.Intent i=ExplicitMemory.detect(text);
        req(i!=null,"recognition: "+text);
        ExplicitMemory.Result r=ExplicitMemory.answer(i,evidence,name);
        req(r.directSource()==tag,"source tag: "+text);
        req(r.reply().contains(contains),"reply: "+r.reply());
        for(String bad:forbidden)req(!r.reply().contains(bad),"unexpected evidence");
        checks++;return r;
    }
    public static void main(String[] args){
        String green="Recuerda que mi color favorito es verde.";
        String blue="Corrige mi color favorito: ahora es azul, ya no verde.";
        ask("y que más sabes de my?",List.of(),"Irene",false,"Nombre del perfil: «Irene»");
        ask("Qué sabes de mi",List.of(),null,false,"No encontré datos explícitos");
        ask(green,List.of(),"Irene",true,"«verde»");
        ask("¿Qué sabes de mi color favorito?",List.of(green),"Irene",false,"«verde»");
        ask(blue,List.of(green),"Irene",true,"Anoté la corrección");
        ask("¿Cuál es mi color favorito?",List.of(blue,green),"Irene",false,"«azul»","«verde»");
        ask("Recuerda que mi color favorito es rojo.",List.of(blue,green),null,false,"No lo cambié");
        ask("Corrige mi color favorito: ahora es rojo, ya no verde.",List.of(blue,green),null,false,"No pude comprobar");
        ask("Corrige mi color favorito: ahora es amarillo, ya no naranja.",List.of(),null,false,"No pude comprobar");
        ask("¿Qué más sabes de mí?",List.of(blue,green),"Irene",false,"color favorito: «azul»","«verde»");
        ask("Recuerda que mi color favorito es quizás naranja.",List.of(),null,false,"No anoté");
        ask("Recuerda que mi API_KEY es fixture.",List.of(),null,false,"No anoté","fixture");
        ask("Recuerda que mi nombre es Irene.",List.of(),null,false,"No cambié tu perfil");
        ask("¿Qué recuerdas de mi color favorito?",List.of("Recuerda que mi color favorito es rojo.",green),null,false,"incompatibles","«rojo»","«verde»");
        ask("¿Qué recuerdas de mi color favorito?",List.of("Mi color favorito es rojo.","Luna: "+green,"«"+green+"»"),null,false,"No encontré");
        ask("¿Qué recuerdas de mi color favorito?",List.of("¿Qué sabes de mi color favorito?"),null,false,"No encontré");
        ArrayList<String> many=new ArrayList<>();
        for(int n=0;n<200;n++)many.add("Nota sintética "+n);
        many.add(green);
        ask("¿Qué sabes de mi color favorito?",many,null,false,"No encontré","«verde»");
        req(ExplicitMemory.detect("¿Cuál es mi nombre?")==null,"profile name untouched");
        req(ExplicitMemory.detect("Hola")==null,"ordinary conversation not rewritten");
        req(ExplicitMemory.isQuery("y que más sabes de my?")&&!ExplicitMemory.isQuery(green),"query source");
        checks++;
        req(checks==18,"test count");
        System.out.println("LUNA_EXPLICIT_MEMORY_18_CHECKS_PASS");checks=0;
    }
}
