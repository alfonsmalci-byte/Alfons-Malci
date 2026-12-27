package org.luna.autonoma;
import java.io.IOException;
/** Disposable QA callback only. No weights, model invocation or provider. */
final class OrdinalQaTrace {
    static final String REQUEST="Dame dos formas de organizar una mochila para una excursión.";
    static final String FIRST="1. Ordena el equipo por peso, distribuye los objetos grandes en la parte central, deja los objetos pequeños en bolsas separadas y comprueba que puedes cerrar la mochila sin forzarla.";
    static final String TARGET="2. Coloca el mapa en una funda impermeable.";
    static final String LIST=FIRST+"\n"+TARGET;
    static final String DUPLICATE="1. Guarda agua.\n2. Lleva abrigo.\n2. Guarda el mapa.";
    static final String SECRET="1. Guarda agua.\n2. Contraseña sintética omitida.";
    static final String REDACTED="1. Guarda agua.\n2. [redacted]";
    static final String EXPLANATION="La funda protege el mapa de la humedad durante la excursión.";
    static String mode="forbidden",first,last;
    static int calls=0;
    static LunaBrain.Answerer answerer(){return input->{
        if(calls++==0)first=input;
        last=input;
        switch(mode){
            case "seed":return LIST;
            case "duplicate":return DUPLICATE;
            case "secret":return SECRET;
            case "redacted":return REDACTED;
            case "follow_retry":return calls==1?"Hola":EXPLANATION;
            case "fail":throw new IOException("QA controlled callback stopped before any inference.");
            default:throw new AssertionError("unexpected QA model callback "+mode);
        }
    };}
}
