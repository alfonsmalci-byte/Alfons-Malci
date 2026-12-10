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
        try{
            LunaBrain.answer("Otra pregunta",List.of(),null,null);
            throw new AssertionError("Missing models should fail");
        }catch(IOException expected){}
    }
}
