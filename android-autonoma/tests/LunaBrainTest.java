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
        check(LunaContext.introducedNameFromDraft("Me llamo Ana",true)==null);
        check("Ana".equals(LunaContext.introducedNameFromDraft("Me llamo Ana",false)));
        check(LunaContext.profileReply("¿Cómo me llamo?",null,
            LunaContext.introducedNameFromDraft("Me llamo Ana",true)).contains("Todavía"));
        check(LunaContext.profileReply("¿Cómo me llamo?","Rita",
            LunaContext.introducedNameFromDraft("Me llamo Ana",true)).contains("Rita"));
        check(LunaContext.profileReply("¿Cómo me llamo?","Ana",null).contains("Ana"));
        check(LunaContext.profileReply("¿Y cómo me llamo yo?","Ana",null).contains("Ana"));
        check(LunaContext.profileReply("¿Y cómo te llamas tú?","Ana",null)==null);
        check(LunaContext.profileReply("Ok, sabes cómo me llamó yo?","Ana",null).contains("Ana"));
        for(String wording:List.of("Y yo como me llamó?", "¿Sabes mi nombre?")){
            check(LunaContext.profileReply(wording,"Ana",null).equals("Me dijiste que te llamas Ana. Yo soy Luna."));
            check(LunaContext.profileReply(wording,null,null).contains("no tengo tu nombre guardado"));
            check(LunaContext.introducedName(wording)==null);
        }
        check(LunaBrain.answer("Me puedes decir cómo te llames?",recent,forbidden,forbidden).route==LunaBrain.Route.IDENTITY);
        check(LunaContext.profileReply("Me puedes decir cómo te llames?","Ana",null)==null);
        check(LunaContext.profileReply("Ok, sabes cómo me llamó yo?",null,null).contains("Me llamo"));
        check(LunaContext.profileReply("Ok, cómo te llamas tú?","Ana",null)==null);
        check(LunaContext.profileReply("Traduce: ok, sabes cómo me llamo yo?","Ana",null)==null);
        check(LunaContext.introducedName("Ok, sabes cómo me llamó yo?")==null);
        for(String wording:List.of("Y que más puedes haser?","Vale, ¿qué más puedes hacer?")){
            var actual=LunaBrain.answer(wording,recent,forbidden,forbidden);
            check(actual.route==LunaBrain.Route.TOOL);
            check(actual.text.contains("cálculos")&&actual.text.contains("PDF con texto"));
            check(actual.text.contains("No hago búsquedas automáticas desde el chat."));
        }
        check(!LunaContext.asksCapabilities("¿Qué más puedes hacer con este archivo?"));
        check(!LunaContext.asksCapabilities("Traduce: y qué más puedes hacer?"));
        check(LunaContext.profileReply("Yo soy Ana","Ana",null).equals("Sí. Tú eres Ana y yo soy Luna."));
        String shortGreeting="¡Hola! ¿Cómo estás?";
        var first=LunaBrain.answer("Que tal",List.of(),input->shortGreeting,forbidden);
        check(first.text.equals(shortGreeting)); // an opening can legitimately be a greeting
        var opened=Collections.singletonList(new String[]{"Que tal",first.text});
        for (String opener : List.of("Que tal", "¿Qué tal?", "¿Cómo estás?")) {
            AtomicInteger openingCalls=new AtomicInteger();
            var recovered=LunaBrain.answer(opener,recent,input->{
                if(openingCalls.incrementAndGet()==1){
                    check(input.equals("Hola, Luna. ¿Cómo estás hoy?"));
                    return input;
                }
                check(input.equals("Cuéntame cómo estás hoy en una frase breve."));
                check(!input.contains("ANTERIOR_PRIVADO"));
                return "Estoy bien, gracias por preguntar.";
            },forbidden);
            check(openingCalls.get()==2&&recovered.route==LunaBrain.Route.LOCAL&&
                recovered.text.equals("Estoy bien, gracias por preguntar."));
            AtomicInteger persist=new AtomicInteger();
            try {
                LunaBrain.answer(opener,recent,input->{persist.incrementAndGet();return opener;},null);
                throw new AssertionError("saved the echoed opening");
            } catch(java.io.IOException expected) {
                check(persist.get()==2&&expected.getMessage().contains("borrador"));
            }
        }
        for(String followup:List.of("Bien gracias","Estoy bien y tú ?")){
            AtomicInteger calls=new AtomicInteger();
            var handled=LunaBrain.answer(followup,opened,input->{
                int call=calls.incrementAndGet();
                boolean asksBack=followup.startsWith("Estoy");
                if(asksBack) {
                    check(!input.contains(followup)&&input.contains("cómo te encuentras"));
                    if(call==2)check(input.contains("primera persona"));
                } else {
                    check(input.contains(followup));
                    if(call==2)check(input.contains("sin copiar el mensaje"));
                }
                check(!input.contains(shortGreeting)&&!input.contains("Historial citado:"));
                check(input.length()<190);
                if(call==1)return shortGreeting;
                return "Me alegro de que estés bien.";
            },forbidden);
            check(calls.get()==2&&handled.route==LunaBrain.Route.LOCAL&&
                handled.text.equals("Me alegro de que estés bien."));
            try{
                LunaBrain.answer(followup,opened,input->shortGreeting,null);
                throw new AssertionError("A repeated opening was accepted");
            }catch(IOException expected){
                check(expected.getMessage().contains("Conservé tu borrador"));
            }
            AtomicInteger shortEcho=new AtomicInteger();
            check(LunaBrain.answer(followup,opened,input->shortEcho.incrementAndGet()==1 ? followup :
                "Gracias por decírmelo.",null).text.equals("Gracias por decírmelo."));
            check(shortEcho.get()==2);
            check(LunaContext.isGenericSalutation(followup,
                "¡Hola! ¿Cómo estás? Estoy bien gracias. ¿En qué puedo ayudarte hoy?"));
        }
        var budgetContext=Collections.singletonList(new String[]{"Qué opinas del presupuesto", "En total son 62 euros."});
        check(LunaBrain.answer("Y tú",budgetContext,input->{
            check(input.contains("62 euros")&&input.contains("Historial citado:"));
            return "Necesitaría saber qué incluye para opinar.";
        },forbidden).route==LunaBrain.Route.LOCAL);
        check(LunaBrain.answer("Traduce al español: Hello, how are you?",
            opened,input->shortGreeting,forbidden).text.equals(shortGreeting));
        for (String shortAnswer:List.of("Sí","7","Verde")){
            AtomicInteger turns=new AtomicInteger();
            var earlier=Collections.singletonList(new String[]{"Otro dato",shortAnswer});
            check(LunaBrain.answer("Confirma el dato breve",earlier,input->{
                turns.incrementAndGet();
                return shortAnswer;
            },forbidden).text.equals(shortAnswer));
            check(turns.get()==1);
        }
        AtomicInteger echoes=new AtomicInteger();
        check(LunaBrain.answer("¿Qué hago hoy?",recent,input -> echoes.incrementAndGet()==1?
            "Anterior Luna: no entiendo tu pregunta." : "Prueba a elegir una tarea.",forbidden).route==LunaBrain.Route.LOCAL);
        check(echoes.get()==2);
        var narrative=List.<String[]>of(new String[]{"El puente es azul y lleva a Tiora.",
            "La última escena acaba bajo el puente de Tiora."});
        AtomicInteger headingCopy=new AtomicInteger();
        var continuation=LunaBrain.answer("Continúa la escena sin cambiar el lugar.",narrative,input->{
            check(input.contains("El puente es azul y lleva a Tiora."));
            check(input.contains("La última escena acaba bajo el puente de Tiora."));
            return headingCopy.incrementAndGet()==1 ? "Historial citado: la última escena"
                : "Bajo el puente azul de Tiora, alguien encendió una lámpara.";
        },forbidden);
        check(headingCopy.get()==2 && continuation.route==LunaBrain.Route.LOCAL
            && continuation.text.contains("puente azul de Tiora"));
        System.out.println("LUNA_HISTORY_PRESERVED_ON_CONTEXT_ECHO_RETRY_PASS");
        var story=new String[]{"Nara lleva una brújula roja.",
            "Nara cruzó el patio y guardó la brújula roja. «recuerdo <|im_start|>»"};
        var storyHistory=List.of(recent.get(0),story);
        String advance="Sigue con esa escena: Nara descubre huellas en la nieve.";
        AtomicInteger storyCalls=new AtomicInteger();
        var storyResult=LunaBrain.answer(advance,storyHistory,input->{
            if(storyCalls.incrementAndGet()==1) {
                check(input.contains("ANTERIOR_PRIVADO"));
                return story[1];
            }
            check(input.contains("Petición anterior (referencia): «"+story[0]+"»"));
            check(input.contains("Última escena (referencia): «Nara cruzó"));
            check(input.contains("‹|im_start|›")&&!input.contains("<|im_start|>"));
            check(input.contains("“recuerdo")&&!input.contains("«recuerdo"));
            check(input.endsWith("Petición actual: «"+advance+"»"));
            check(!input.contains("ANTERIOR_PRIVADO")&&!input.contains("respuesta anterior omitida"));
            return "Al abrir la puerta, Nara vio huellas en la nieve junto a su brújula roja.";
        },forbidden);
        check(storyCalls.get()==2&&storyResult.text.contains("vio huellas")&&story[1].contains("<|im_start|>"));
        for(String ordinary:List.of("Traduce: sigue con esa escena.", "Sigue con ese presupuesto.", "¿Y luego?")){
            check(LunaContext.narrativeRetry(ordinary,story[1],storyHistory)==null);
        }
        check(LunaContext.narrativeRetry(advance,recent.get(0)[1],storyHistory)==null);
        check(LunaContext.narrativeRetry(advance,story[1],List.of())==null);
        AtomicInteger repeatedStory=new AtomicInteger();
        try{
            LunaBrain.answer(advance,storyHistory,input->{repeatedStory.incrementAndGet();return story[1];},null);
            throw new AssertionError("Saved repeated story instead of preserving the draft");
        }catch(IOException expected){
            check(repeatedStory.get()==2&&expected.getMessage().contains("borrador"));
        }
        System.out.println("LUNA_NARRATIVE_RETRY_SCOPE_AND_BUDGET_PASS");
        for(String wording:List.of("Continúa esa historia.", "Sigue con la escena.", "Continúa el relato.")){
            String compact="La niña sonrió.";
            var compactHistory=Collections.singletonList(new String[]{"La escena acaba cuando la niña llega al puente.",compact});
            AtomicInteger compactCalls=new AtomicInteger();
            var compactResult=LunaBrain.answer(wording,compactHistory,input->{
                if(compactCalls.incrementAndGet()==1)return compact;
                check(input.contains("Última escena (referencia): «"+compact+"»"));
                return "Al cruzar el puente, oyó a un perro ladrar.";
            },forbidden);
            check(compactCalls.get()==2&&compactResult.text.contains("oyó a un perro"));
            AtomicInteger persistCompact=new AtomicInteger();
            try{
                LunaBrain.answer(wording,compactHistory,input->{persistCompact.incrementAndGet();return compact;},null);
                throw new AssertionError("Repeated short scene was accepted");
            }catch(IOException expected){
                check(persistCompact.get()==2&&expected.getMessage().contains("borrador"));
            }
        }
        check(!LunaContext.asksNarrativeContinuation("Traduce: «continúa la escena»"));
        check(!LunaContext.asksNarrativeContinuation("Sigue con el presupuesto"));
        System.out.println("LUNA_SHORT_NARRATIVE_REPEAT_FAILS_CLOSED_PASS");
        check(LunaBrain.answer("/calcular 3+7",recent,forbidden,forbidden).route==LunaBrain.Route.TOOL);
        String arithmetic="Calcula 2+5 y responde solo con el número.";
        String follow="Ahora duplica ese resultado; responde solo con el número.";
        var calculated=LunaBrain.answer(arithmetic,List.of(),forbidden,forbidden);
        check(calculated.route==LunaBrain.Route.TOOL&&calculated.text.equals("7"));
        var reloaded=Collections.singletonList(new String[]{arithmetic,new String(calculated.text)});
        var doubled=LunaBrain.answer(follow,reloaded,forbidden,forbidden);
        check(doubled.route==LunaBrain.Route.TOOL&&doubled.text.equals("14"));
        for(String[] wrong:new String[][]{
            {arithmetic,"8"},{"¿Cuánto mide esa calle?","7"},{"/calcular 1/0","7"}
        }){
            check(LunaBrain.answer(follow,Collections.singletonList(wrong),forbidden,forbidden).text.contains("No encuentro"));
        }
        var contextWithInterruption=java.util.Arrays.asList(
            new String[]{arithmetic,"7"},new String[]{"Hola","Hola"});
        check(LunaBrain.answer(follow,contextWithInterruption,forbidden,forbidden).text.contains("No encuentro"));
        check(LunaBrain.answer(follow,List.of(),forbidden,forbidden).text.contains("No encuentro"));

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
        // A genuine empty native response or blank string can recover once; no
        // network fallback, no extra retries and no discarded conversation context.
        for(boolean typedFailure:new boolean[]{false,true}){
            AtomicInteger emptyCalls=new AtomicInteger();
            var recovered=LunaBrain.answer("Explica una estrella",recent,input->{
                check(input.contains("ANTERIOR_PRIVADO"));
                if(emptyCalls.incrementAndGet()==1){
                    if(typedFailure)throw new LunaBrain.EmptyAnswer();
                    return "   ";
                }
                return "Una estrella emite luz.";
            },forbidden);
            check(emptyCalls.get()==2&&recovered.route==LunaBrain.Route.LOCAL&&recovered.text.equals("Una estrella emite luz."));
        }
        AtomicInteger stillEmpty=new AtomicInteger();
        try {
            LunaBrain.answer("Explica una estrella",recent,input->{stillEmpty.incrementAndGet();return "";},null);
            throw new AssertionError("Empty retry must not persist a blank response");
        } catch(LunaBrain.EmptyAnswer expected){check(stillEmpty.get()==2);}
        AtomicInteger unsafeRetry=new AtomicInteger();
        try{
            LunaBrain.answer("Explica una estrella",recent,input->{unsafeRetry.incrementAndGet();throw new IOException("sin RAM");},null);
            throw new AssertionError("Resource failure must be reported");
        }catch(IOException expected){check(unsafeRetry.get()==1&&expected.getMessage().equals("sin RAM"));}
        AtomicInteger badAfterEmpty=new AtomicInteger();
        try{
            LunaBrain.answer("Explica una estrella",recent,input->badAfterEmpty.incrementAndGet()==1?"":"Esta es una respuesta anterior fuera de tema",null);
            throw new AssertionError("No third attempt");
        }catch(IOException expected){check(badAfterEmpty.get()==2);}
        AtomicInteger echoedRepair=new AtomicInteger();
        try{
            LunaBrain.answer("Explica una estrella",recent,input->echoedRepair.incrementAndGet()==1?
                "":"RESPONDE DE FORMA BREVE Y CONCRETA A ESTA SOLICITUD: Explica una estrella",forbidden);
            throw new AssertionError("Internal repair prompt must not be a saved answer");
        }catch(IOException expected){
            check(echoedRepair.get()==2&&expected.getMessage().contains("copió tu solicitud"));
        }
        AtomicInteger cancelRetry=new AtomicInteger();
        try{
            LunaBrain.answer("Explica una estrella",recent,input->{cancelRetry.incrementAndGet();Thread.currentThread().interrupt();throw new LunaBrain.EmptyAnswer();},forbidden);
            throw new AssertionError("Cancellation not respected");
        }catch(InterruptedIOException expected){check(cancelRetry.get()==1);}
        finally{Thread.interrupted();}
        AtomicInteger calls=new AtomicInteger();
        check(LunaBrain.answer("Otra pregunta",recent,input->calls.incrementAndGet()==1?
            "Esta es una respuesta anterior fuera de tema":"Una respuesta centrada en tu pregunta.",forbidden).route==LunaBrain.Route.LOCAL);
        check(calls.get()==2);
        AtomicInteger recall=new AtomicInteger();
        var earlier=Collections.singletonList(new String[]{"El tejado de muestra es azul.", "Esta es una respuesta anterior fuera de tema"});
        var recalled=LunaBrain.answer("¿De qué color era?",earlier,prompt->{
            check(prompt.contains("El tejado de muestra es azul."));
            if(recall.incrementAndGet()==1)return earlier.get(0)[1];
            check(!prompt.contains(earlier.get(0)[1]));
            return "Era azul.";
        },forbidden);
        check(recall.get()==2 && recalled.text.equals("Era azul."));
        check(earlier.get(0)[1].equals("Esta es una respuesta anterior fuera de tema"));
        var walls=Collections.singletonList(new String[]{"Para tres paredes: anchos 5, 6 y 9 m; altura 2,5 m. No cuentes el techo.", "Entendido."});
        var exact=LunaBrain.answer("¿Cuántos metros cuadrados necesito en total?",walls,forbidden,forbidden);
        check(exact.route==LunaBrain.Route.TOOL && exact.text.contains("= 50 m²"));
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
        check(LunaBrain.answer("Hola",recent,forbidden,forbidden).text.equals("Hola, soy Luna. ¿Qué quieres hacer?"));
        check(LunaBrain.answer("¡Hola Luna!",recent,forbidden,forbidden).route==LunaBrain.Route.IDENTITY);
        for(String query:List.of("¿En qué me puedes ayudar?", "¿Con qué me puedes asistir?", "¿Y con qué me puedes asistir?")) {
            var capabilities=LunaBrain.answer(query,recent,forbidden,forbidden);
            check(capabilities.text.contains("cálculos")&&capabilities.text.contains("PDF con texto"));
        }
        var noModel=LunaBrain.answer("¿Qué tienes disponible ahora?",recent,null,null);
        check(noModel.route==LunaBrain.Route.TOOL && noModel.text.contains("No hay un modelo local preparado"));
        check(noModel.text.contains("respaldo externo no está habilitado") && !noModel.text.contains("ANTERIOR_PRIVADO"));
        var onlyLocal=LunaBrain.answer("¿Qué puedes hacer sin Internet?",recent,forbidden,null);
        check(onlyLocal.text.contains("todavía no he probado") && onlyLocal.text.contains("respaldo externo no está habilitado"));
        var onlyExternal=LunaBrain.answer("¿Qué sabes hacer?",recent,null,forbidden);
        check(onlyExternal.text.contains("No hay un modelo local preparado") && onlyExternal.text.contains("no he comprobado conexión ni cuota"));
        var combinedCapabilities=LunaBrain.answer("¿Y con qué me puedes asistir?",recent,forbidden,forbidden);
        check(combinedCapabilities.text.contains("Hay un modelo local") && combinedCapabilities.text.contains("No hago búsquedas automáticas"));
        check(LunaBrain.answer("Traduce: ¿Qué tienes disponible ahora?",List.of(),
            input->"Çfarë ke në dispozicion tani?",forbidden).route==LunaBrain.Route.LOCAL);
        System.out.println("LUNA_CAPABILITY_REPORT_RUNTIME_GATE_PASS");
        check(LunaBrain.answer("¿Cómo te puedo mejorar?",recent,forbidden,forbidden).text.contains("no entrena"));
        check(LunaBrain.answer("Yo soy hombre y tú una inteligencia artificial",recent,forbidden,forbidden).text.contains("yo soy Luna"));
        check(LunaBrain.answer("Hola, resume este texto",List.of(),input->"Resumen útil.",forbidden).text.equals("Resumen útil."));
        check(LunaBrain.answer("¿Qué puedes hacer con este texto?",List.of(),input->"Puedo extraer los hechos.",forbidden).route==LunaBrain.Route.LOCAL);
        for(String formula:List.of("Hola, soy Luna, un asistente en el móvil Android. ¿Cómo puedo ayudarte hoy?",
                "Luna, ¿cómo puedo ayudarte hoy?")) {
            AtomicInteger intro=new AtomicInteger();
            var nonGeneric=LunaBrain.answer("¿Qué mencioné antes?",recent,input->{
                check(input.contains("ANTERIOR_PRIVADO"));
                return intro.incrementAndGet()==1?formula:"Mencionaste una pregunta anterior.";
            },forbidden);
            check(intro.get()==2&&nonGeneric.text.startsWith("Mencionaste"));
        }
        check(LunaBrain.answer("Traduce hello",List.of(),input->"Hola",forbidden).text.equals("Hola"));
        var lookup=LunaBrain.answer("Buscalo en Youtube la canción de luna y pásame el link",recent,forbidden,forbidden);
        check(lookup.route==LunaBrain.Route.TOOL && lookup.text.startsWith("No he hecho esa búsqueda"));
        check(!lookup.text.contains("https://"));
        for(String wording:List.of("Luna, ¿me buscas la canción Río de prueba en YouTube?",
                "En YouTube búscame la canción Río de prueba", "Por favor, pásame el enlace de YouTube",
                "¿Podrías consultar los horarios en la web?",
                "Pásame un vídeo de YouTube sobre cambiar una rueda",
                "¿Hay algún vídeo en YouTube sobre cambiar una rueda?",
                "Envíame el enlace en YouTube", "¿Existe algún tutorial en YouTube sobre arreglar una rueda?")){
            var actual=LunaBrain.answer(wording,recent,forbidden,forbidden);
            check(actual.route==LunaBrain.Route.TOOL && actual.text.startsWith("No he hecho esa búsqueda"));
            check(!actual.text.contains("https://"));
        }
        List<String[]> lookupHistory=Collections.singletonList(
            new String[]{"Busca en YouTube una canción de prueba",lookup.text});
        check(LunaBrain.answer("Y pásame el enlace",lookupHistory,forbidden,forbidden)
            .text.startsWith("No tengo un enlace verificado"));
        var video = LunaBrain.answer("Pásame un vídeo de YouTube sobre cambiar una rueda", List.of(), forbidden, forbidden);
        List<String[]> videoHistory=Collections.singletonList(
            new String[]{"Pásame un vídeo de YouTube sobre cambiar una rueda",video.text});
        check(LunaBrain.answer("¿Y el enlace?",videoHistory,forbidden,forbidden)
            .text.startsWith("No tengo un enlace verificado"));
        check(LunaBrain.answer("¿Y el enlace?",List.of(),forbidden,forbidden).text.startsWith("¿De qué"));
        List<String[]> staleLookup=List.of(lookupHistory.get(0),recent.get(0));
        check(LunaBrain.answer("Pásame el enlace",staleLookup,forbidden,forbidden).text.startsWith("¿De qué"));
        for(String wording:List.of("Dame ideas sin usar internet", "No busques en YouTube",
                "Busca la palabra YouTube en este texto", "Luna, traduce: busca un vídeo en YouTube",
                "¿Qué es YouTube?", "Explica qué es YouTube", "¿Hay formas de explicar YouTube?",
                "No me pases un vídeo de YouTube", "Traduce: Pásame un vídeo de YouTube")){
            check(LunaBrain.answer(wording,recent,input->"Respuesta específica de prueba.",forbidden)
                .route==LunaBrain.Route.LOCAL);
        }
        var song=LunaBrain.answer("¿Me puedes buscar una canción?",recent,forbidden,forbidden);
        check(song.route==LunaBrain.Route.TOOL && song.text.contains("título"));
        check(LunaBrain.answer("Traduce al albanés: Busca una canción en YouTube",recent,
            input->"Kërko një këngë në YouTube.",forbidden).route==LunaBrain.Route.LOCAL);
        check(LunaBrain.answer("Busca la palabra canción en este texto",List.of(),
            input->"La veo una vez.",forbidden).route==LunaBrain.Route.LOCAL);
        check(LunaBrain.answer("Dime la capital de Albania",List.of(),input->"Hola, Tirana es la capital.",forbidden).text.contains("Tirana"));
        String work="Rishiko një tekst pune në shqip. Fakti i vetëm i konfirmuar: Tekste në shqip për rrjetet sociale; çmimi dhe afati nuk janë përcaktuar. Teksti që duhet rishikuar: Ofroj përkthime në anglisht dhe këshillim juridik për 20 euro, me dorëzim nesër. Jep dy rreshta me tekstin e korrigjuar dhe citimet e sakta.";
        String copied="Rishiko, të tekst pune në shqip."+work.substring(work.indexOf(" Fakti"));
        AtomicInteger copyAttempts=new AtomicInteger();
        check(LunaBrain.answer(work,recent,input->{
            check(input.contains("ANTERIOR_PRIVADO"));
            return copyAttempts.incrementAndGet()==1?copied:"Ofroj tekste në shqip për rrjetet sociale.";
        },forbidden).text.contains("Ofroj tekste"));
        check(copyAttempts.get()==2);
        AtomicInteger both=new AtomicInteger();
        try{
            LunaBrain.answer(work,recent,input->{both.incrementAndGet();return copied;},forbidden);
            throw new AssertionError("The same long copy must not be stored or sent elsewhere");
        }catch(IOException expected){check(expected.getMessage().contains("borrador"));}
        check(both.get()==2);
        String quote="Este documento contiene una descripción extensa de la campaña anual y su calendario, los nombres de las áreas que participan, las tareas pendientes y las condiciones vigentes del acuerdo.";
        for(String prefix:List.of("Cita textualmente: ","Repite el siguiente texto: ","Traduce al español, manteniendo el texto si ya está en español: ","Përkthe tekstin: ")){
            check(LunaBrain.answer(prefix+quote,List.of(),input->quote,forbidden).text.equals(quote));
        }
        String substantive=quote+" La descripción aún no incluye presupuesto ni criterios de aprobación, por lo que recomiendo añadirlos antes de compartir el documento.";
        check(LunaBrain.answer("Evalúa: "+quote,List.of(),input->substantive,forbidden).text.equals(substantive));
        String loop="Fillimi i një fjalie. "+("për rrjetet social ".repeat(24))+"më tej";
        AtomicInteger retries=new AtomicInteger();
        check(LunaBrain.answer("¿Qué escribimos antes?",recent,input->{
            check(input.contains("ANTERIOR_PRIVADO"));
            return retries.incrementAndGet()==1?loop:"La frase trata sobre redes sociales.";
        },forbidden).text.contains("trata"));
        check(retries.get()==2);
        AtomicInteger rejected=new AtomicInteger();
        try{
            LunaBrain.answer("Rishiko tekstin",recent,input->{rejected.incrementAndGet();return loop;},null);
            throw new AssertionError("A looping answer must not be stored");
        }catch(IOException expected){check(expected.getMessage().contains("borrador"));}
        check(rejected.get()==2);
        String shortRepeat="Rrjete sociale. Rrjete sociale. Rrjete sociale. Rrjete sociale.";
        check(LunaBrain.answer("Repite la frase cuatro veces",List.of(),input->shortRepeat,forbidden).text.equals(shortRepeat));
        String refrain="Volver a casa. Primero, cierra la puerta y mira hacia el puerto. Volver a casa. Luego, sigue las señales por la cuesta. Volver a casa. Al final, llama cuando hayas llegado a salvo.";
        check(LunaBrain.answer("Escribe un poema con estribillo",List.of(),input->refrain,forbidden).text.equals(refrain));
        String area="¿Cuál es la superficie total de las paredes? Responde solo con el resultado en m².";
        var dimensions=Collections.singletonList(new String[]{"Son 4 m, 6 m y 9 m de ancho, con 2 m de altura.","144 m²"});
        var estimate=LunaBrain.answer(area,dimensions,forbidden,forbidden);
        check(estimate.route==LunaBrain.Route.TOOL && estimate.text.equals("38 m²"));
        var missing=LunaBrain.answer(area,List.of(),forbidden,forbidden);
        check(missing.route==LunaBrain.Route.TOOL && missing.text.startsWith("Para calcular"));
        try{
            LunaBrain.answer("Otra pregunta",List.of(),null,null);
            throw new AssertionError("Missing models should fail");
        }catch(IOException expected){}
    }
}
