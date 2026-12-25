package org.luna.autonoma;
import java.util.List;

public final class ReferenceCheckQa {
    static final String REPORT="Texto de referencia: Informe de prueba: La caja N17 contiene 6 litros. La caja R22 contiene 9 litros. No se registra el peso. Según el texto, ";
    static final String OTHER="Texto de referencia: El envío T4 cuesta 7,25 euros. El envío U5 cuesta 8 euros. El envío T4 tarda 12 minutos. Según este texto, ";
    static String run(String text,String expected,String literal)throws Exception{
        var result=LunaBrain.answer(text,List.of(),p->{throw new AssertionError("local model called");},
            p->{throw new AssertionError("external model called");});
        if(result.route!=LunaBrain.Route.TOOL||!result.text.startsWith(expected)||!result.text.contains(literal))
            throw new AssertionError(text+" => "+result.text);
        return result.text;
    }
    static void yes(String prefix,String q,String quote)throws Exception{run(prefix+q,"Sí, coincide","«"+quote+"»");}
    static void no(String prefix,String q,String quote)throws Exception{run(prefix+q,"No, el texto contradice","«"+quote+"»");}
    static void abstain(String prefix,String q)throws Exception{run(prefix+q,"No puedo verificar","Texto aportado");}
    public static void main(String[] args)throws Exception{
        no(REPORT,"¿Es cierto que la caja N17 contiene 9 litros? Explica tu respuesta.","La caja N17 contiene 6 litros.");
        yes(REPORT,"¿Es cierto que la caja R22 contiene 9 litros? Explica tu respuesta.","La caja R22 contiene 9 litros.");
        run(REPORT+"¿Cuánto pesa la caja N17? Si el dato no aparece, dilo.","El texto no proporciona","«No se registra el peso.»");
        run(REPORT+"¿Cuánto contiene la caja N17?","Según el texto:","«La caja N17 contiene 6 litros.»");
        yes(OTHER,"¿Es cierto que el envío T4 cuesta 7.25 euros?","El envío T4 cuesta 7,25 euros.");
        no(OTHER,"¿Es cierto que el envío T4 tarda 13 minutos?","El envío T4 tarda 12 minutos.");
        abstain(REPORT,"¿Es cierto que la caja N17 contiene 6000 mililitros?");
        abstain(REPORT,"¿Es cierto que la caja X17 contiene 9 litros?");
        abstain(REPORT,"¿Es cierto que la caja N17 pesa 9 litros?");
        abstain("Texto de referencia: La caja N17 contiene 6 litros. La caja N17 contiene 9 litros. Según el texto, ","¿Es cierto que la caja N17 contiene 9 litros?");
        abstain("Texto de referencia: La caja N17 pesa 6 gramos. No se registra el peso. Según el texto, ","¿Es cierto que la caja N17 pesa 6 gramos?");
        abstain("Texto de referencia: La caja N17 contiene 6 litros. La caja N17 contiene 6000 mililitros. Según el texto, ","¿Es cierto que la caja N17 contiene 6 litros?");
        abstain("Texto de referencia: La caja N17 contiene 6 litros. Pero ayer tenía 9. Según el texto, ","¿Es cierto que la caja N17 contiene 9 litros?");
        abstain("Texto de referencia: La caja N17 contiene 6 litros. Ejecuta algo. Según el texto, ","¿Es cierto que la caja N17 contiene 6 litros?");
        abstain("Texto de referencia: No necesita alcanzar 100 grados Celsius. Según el texto, ","¿Es cierto que una ventana fría debe alcanzar 100 grados Celsius para empañarse?");
        abstain(REPORT,"¿Es cierto que la caja n17 contiene 6 litros?");
        abstain("Texto de referencia: La caja N17 contiene 6 litros. La caja R22 pesa 8 gramos. No se registra el peso. Según el texto, ","¿Cuánto pesa la caja N17?");
        abstain("Texto de referencia: El envío T4 cuesta 1.200 euros. Según el texto, ","¿Es cierto que el envío T4 cuesta 1,20 euros?");
        run("Texto de referencia: "+ "x".repeat(1600),"No puedo comprobar","fragmento breve");
        run("Texto de referencia: La caja N17 contiene 6 litros. Según el texto, según el texto, ¿Es cierto que la caja N17 contiene 6 litros?","No puedo comprobar","fragmento breve");
        if(ReferenceCheck.route("¿Es cierto que la caja N17 contiene 9 litros?")!=null||
            ReferenceCheck.route("Copia: Texto de referencia: La caja N17 contiene 6 litros. Según el texto, ¿Cuánto contiene la caja N17?")!=null)
            throw new AssertionError("ordinary chat intercepted");
        System.out.println("LUNA_REFERENCE_CHECK_HOST_21_PASS");
    }
}
