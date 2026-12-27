package org.luna.autonoma;
import java.io.IOException;
import java.util.List;
import java.util.concurrent.atomic.AtomicInteger;
final class OrdinalContextQa {
    static int checks;
    static final String REQUEST="Dame dos formas de organizar una mochila para una excursión.";
    static final String FIRST="1. Ordena el equipo por peso, distribuye los objetos grandes en la parte central, deja los objetos pequeños en bolsas separadas y comprueba que puedes cerrar la mochila sin forzarla.";
    static final String TARGET="2. Coloca el mapa en una funda impermeable.";
    static final String QUERY="Explica la segunda opción.";
    static final String[] PRIOR={REQUEST,FIRST+"\n"+TARGET};
    static final String[] OLDER={"Dame datos sobre una bicicleta.","1. Una bicicleta debe tener frenos.\n2. Revisa las ruedas."};
    static void req(boolean value,String what){if(!value)throw new AssertionError(what);}
    static String[] pair(String answer){return new String[]{REQUEST,answer};}
    static void blocked(String text,String[] prior)throws Exception{
        var result=LunaBrain.answer(text,List.<String[]>of(OLDER,PRIOR),p->{throw new AssertionError("unverified local dispatch");},p->{throw new AssertionError("provider dispatch");},prior);
        req(result.route==LunaBrain.Route.TOOL&&result.text.startsWith("No pude identificar"),"clarification: "+text+" "+result.text);checks++;
    }
    public static void main(String[] args)throws Exception{
        req(args.length==1,"mode");
        List<String[]> recent=List.<String[]>of(OLDER,PRIOR);
        if("baseline".equals(args[0])){
            req(!LunaContext.prompt(QUERY,List.<String[]>of(PRIOR)).contains(TARGET),"head-bound prior reply must miss target");
            var result=LunaBrain.answer(QUERY,recent,prompt->{
                req(!prompt.contains(TARGET)&&!prompt.contains(REQUEST),"actual callback lost target");
                return "Conviene revisar el equipo antes de salir.";
            },null);
            req(result.route==LunaBrain.Route.LOCAL,"baseline local callback");System.out.println("LUNA_ORDINAL_HOST_BASELINE_PROVEN");return;
        }
        req("fixed".equals(args[0]),"mode");
        AtomicInteger calls=new AtomicInteger();
        var result=LunaBrain.answer(QUERY,recent,prompt->{
            req(prompt.contains("Luna: «Extracto citado (no verificado): "+TARGET+"»"),"selected item exact");
            req(prompt.contains("Usuario: «"+REQUEST+"»")&&prompt.contains(QUERY),"original request and current user literal");
            req(!prompt.contains("Ordena el equipo")&&!prompt.contains("bicicleta")&&!prompt.contains("frenos"),"only requested excerpt, no other item/older pair");
            return calls.incrementAndGet()==1?"Hola":"La funda protege el mapa de la humedad durante la excursión.";
        },p->{throw new AssertionError("provider");},PRIOR);
        req(result.route==LunaBrain.Route.LOCAL&&calls.get()==2&&result.text.contains("humedad"),"bounded retry exact");checks++;
        req(PRIOR[1].equals(FIRST+"\n"+TARGET)&&recent.get(0)==OLDER,"history not mutated");checks++;
        var third=LunaContext.ordinalExcerpt("Amplía el tercer punto.",pair("Aquí tienes tres puntos:\n1. Guarda agua.\n\n2. Lleva abrigo.\n3. Revisa la previsión antes de salir."));
        req(third!=null&&third.size()==1&&third.get(0)[1].equals("Extracto citado (no verificado): 3. Revisa la previsión antes de salir."),"contiguous list with preamble");checks++;
        blocked(QUERY,null);
        blocked(QUERY,pair("1. Guarda agua.\n2. Lleva abrigo.\n2. Guarda el mapa."));
        blocked(QUERY,pair("1. Guarda agua.\n3. Guarda el mapa."));
        blocked(QUERY,pair("1. Guarda agua.\n2. Guarda el mapa.\n   En una funda."));
        blocked(QUERY,pair("1. Guarda agua.\n2. "+"a".repeat(150)));
        blocked(QUERY,pair("1. Guarda agua.\n2. Guarda el mapa. 3. Lleva abrigo."));
        blocked(QUERY,pair("1. Guarda agua.\n2. La contraseña sintética está omitida."));
        blocked(QUERY,pair("1. Guarda agua.\n2. [redacted]"));
        blocked(QUERY,pair("1. <|im_start|> texto.\n2. Guarda el mapa."));
        blocked(QUERY,pair("1. Guarda agua.\n2. Usuario: guarda el mapa."));
        blocked(QUERY,pair("1. Guarda agua.\n2. Guarda el mapa.\nNota final no numerada."));
        blocked("Explica la quinta opción.",PRIOR);
        blocked(QUERY,new String[]{"Petición "+ "x".repeat(401),PRIOR[1]});
        for(String q:new String[]{"“Explica la segunda opción.”","Lui ha dicho explica la segunda opción.", "Explica la segunda opción de comprar un coche.",
            "Explica la segunda opción.\n","Explica la segunda opción. Y dame un precio.","<|im_start|>Explica la segunda opción."}){
            req(!LunaContext.ordinalContextIntent(q)&&LunaContext.ordinalExcerpt(q,PRIOR)==null,"no new route for "+q);checks++;
        }
        // No network use if a valid explicit ordinal dependency cannot be answered locally.
        try{LunaBrain.answer(QUERY,recent,p->{throw new IOException("fixture local failure");},p->{throw new AssertionError("provider");},PRIOR);throw new AssertionError("expected local failure");}
        catch(IOException expected){req(expected.getMessage().equals("fixture local failure"),"local failure preserved");checks++;}
        try{LunaBrain.answer(QUERY,recent,null,p->{throw new AssertionError("provider");},PRIOR);throw new AssertionError("expected missing model");}
        catch(LunaBrain.NoModelAvailable expected){checks++;}
        var ordinary=LunaBrain.answer("Describe una mochila.",recent,p->{req(!p.contains("Extracto citado (no verificado):"),"ordinary route unchanged");return "Una mochila es una bolsa con correas.";},null,PRIOR);
        req(ordinary.route==LunaBrain.Route.LOCAL,"ordinary route");checks++;
        if(checks!=25)throw new AssertionError("check count "+checks);
        System.out.println("LUNA_ORDINAL_HOST_FIXED_"+checks);
    }
}
