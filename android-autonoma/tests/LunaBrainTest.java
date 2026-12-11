package org.luna.autonoma;

import java.io.IOException;
import java.io.InterruptedIOException;
import java.util.Collections;
import java.util.List;
import java.util.concurrent.atomic.AtomicInteger;

public final class LunaBrainTest {
    private static void check(boolean yes){if(!yes)throw new AssertionError();}
    public static void main(String[] args)throws Exception{
        var recent=Collections.singletonList(new String[]{"ANTERIOR_PRIVADO","Esta es una respuesta anterior fuera de tema"});
        var forbidden=(LunaBrain.Answerer) input->{throw new AssertionError("Unexpected call");};
        check(LunaBrain.answer("Quién eres?",recent,forbidden,forbidden).route==LunaBrain.Route.IDENTITY);
        check(LunaBrain.answer("¿A ti cómo te llaman?",recent,forbidden,forbidden).text.startsWith("Soy Luna"));
        check(LunaBrain.answer("No Ana soy yo. Tú cómo te llamas?",recent,forbidden,forbidden).route==LunaBrain.Route.IDENTITY);
        check(LunaBrain.answer("¿De dónde eres?",recent,forbidden,forbidden).text.contains("tu móvil"));
        check("Ana".equals(LunaContext.introducedName("Te lo he dicho, me llamo Ana.")));
        check(LunaContext.introducedName("Me llamo Ana, busca vuelos") == null);
        check(LunaContext.profileReply("¿Cómo me llamo?","Ana",null).contains("Ana"));
        check(LunaContext.profileReply("¿Y cómo me llamo yo?","Ana",null).contains("Ana"));
        check(LunaContext.profileReply("¿Y cómo te llamas tú?","Ana",null)==null);
        check(LunaContext.profileReply("Yo soy Ana","Ana",null).equals("Sí. Tú eres Ana y yo soy Luna."));
        AtomicInteger echoes=new AtomicInteger();
        check(LunaBrain.answer("¿Qué hago hoy?",recent,input -> echoes.incrementAndGet()==1?
            "Anterior Luna: no entiendo tu pregunta." : "Prueba a elegir una tarea.",forbidden).route==LunaBrain.Route.LOCAL);
        check(echoes.get()==2);
        check(LunaBrain.answer("/calcular 3+7",recent,forbidden,forbidden).route==LunaBrain.Route.TOOL);
        check(LunaBrain.answer("Explica una estrella",recent,input->{
            check(input.contains("ANTERIOR_PRIVADO"));return "Una estrella es un cuerpo que emite luz.";
        },forbidden).route==LunaBrain.Route.LOCAL);
        check(LunaBrain.answer("Explica una estrella",recent,input->{throw new IOException("sin RAM");},input->{
            check(!input.contains("ANTERIOR_PRIVADO"));check(input.contains("Explica una estrella"));
            return "Una estrella luce por la fusión nuclear.";
        }).route==LunaBrain.Route.FREE_EXTERNAL);
        try{
            LunaBrain.answer("Explica una estrella",recent,input->{throw new InterruptedIOException();},forbidden);
            throw new AssertionError("Cancellation not respected");
        }catch(InterruptedIOException expected){}
        AtomicInteger calls=new AtomicInteger();
        check(LunaBrain.answer("Otra pregunta",recent,input->calls.incrementAndGet()==1?
            "Esta es una respuesta anterior fuera de tema":"Una respuesta centrada en tu pregunta.",forbidden).route==LunaBrain.Route.LOCAL);
        check(calls.get()==2);
        try{
            LunaBrain.answer("Otra pregunta",recent,input->"Esta es una respuesta anterior fuera de tema",null);
            throw new AssertionError("Repetition not detected");
        }catch(IOException expected){}
        AtomicInteger greetings=new AtomicInteger();
        var corrected=LunaBrain.answer("¿Qué mencioné antes?",recent,input->{
            check(input.contains("ANTERIOR_PRIVADO"));
            return greetings.incrementAndGet()==1 ? "¡Hola! ¿Cómo puedo ayudarte hoy?" :
                "Mencionaste una pregunta anterior.";
        },forbidden);
        check(greetings.get()==2&&corrected.text.startsWith("Mencionaste"));
        try{
            LunaBrain.answer("Dime la capital de Albania",List.of(),input->"Hola, ¿cómo puedo ayudarte hoy?",null);
            throw new AssertionError("A generic response must not be persisted");
        }catch(IOException expected){check(expected.getMessage().contains("borrador"));}
        check(LunaBrain.answer("Hola Luna",List.of(),input->"Hola, ¿cómo puedo ayudarte hoy?",forbidden).route==LunaBrain.Route.LOCAL);
        check(LunaBrain.answer("Traduce hello",List.of(),input->"Hola",forbidden).text.equals("Hola"));
        check(LunaBrain.answer("Dime la capital de Albania",List.of(),input->"Hola, Tirana es la capital.",forbidden).text.contains("Tirana"));
        try{
            LunaBrain.answer("Otra pregunta",List.of(),null,null);
            throw new AssertionError("Missing models should fail");
        }catch(IOException expected){}
    }
}
