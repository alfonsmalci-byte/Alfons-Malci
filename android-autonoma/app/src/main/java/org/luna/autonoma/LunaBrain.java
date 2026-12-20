package org.luna.autonoma;

import java.io.IOException;
import java.io.InterruptedIOException;
import java.text.Normalizer;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Locale;
import java.util.regex.Pattern;

/** Policy: tools and identity never leave the device; local first, then an explicitly armed fallback. */
final class LunaBrain {
    enum Route { TOOL, IDENTITY, LOCAL, FREE_EXTERNAL }
    interface Answerer { String respond(String prompt) throws Exception; }
    static final class Result {
        final String text;
        final Route route;
        Result(String text,Route route){this.text=text;this.route=route;}
    }
    private static final Pattern WORD=Pattern.compile("[\\p{L}\\p{M}\\p{N}]+");
    private static final Pattern COPY_ALLOWED=Pattern.compile(
        "^(?:(?:por favor |please |te lutem )?(?:cita|citar|c[ií]tame|copia|copiar|repite|repetir|transcribe|transcribir|"
            +"traduce|traducir|trad[uú]ceme|quote|repeat|copy|transcribe|translate|cito|kopjo|p[eë]rs[eë]rit|p[eë]rkthe)"
            +"\\b|(?:dime textualmente|como se dice|c[oó]mo se dice)\\b)");
    private static final String WEB_SITE = "(?:youtube|youtu\\.be|google|internet|(?:la )?web)";
    private static final String LOOKUP_ACTION =
        "(?:(?:me )?(?:puedes?|podrias)\\s+|me (?=buscas\\b))?(?:buscar|busca(?:lo|la|me|nos|s)?|"
        + "encuentra(?:me)?|encontrar|consulta(?:r)?)\\b";
    private static final String SHARE_ACTION =
        "(?:dame|pasame|mandame|enviame|comparte(?:me)?)\\s+";
    private static final String SHARE_LINK =
        SHARE_ACTION + "(?:(?:el|un)\\s+)?(?:link|enlace|url)\\b";
    private static final String WEB_MEDIA = "(?:videos?|canciones?|cancion|tutorial(?:es)?)";
    private static final String EXACT_MEDIA_SITE =
        WEB_MEDIA + "\\s+(?:de|en) " + WEB_SITE + "\\b";
    private static final Pattern PUBLIC_WEB_REQUEST = Pattern.compile(
        "^(?:" + LOOKUP_ACTION + ".*\\ben " + WEB_SITE + "\\b"
        + "|en " + WEB_SITE + "\\b[\\s,;:]+(?:" + LOOKUP_ACTION + "|" + SHARE_LINK + ")"
        + "|" + SHARE_LINK + ".*\\b(?:de|a|en) " + WEB_SITE + "\\b"
        + "|" + SHARE_ACTION + "(?:(?:el|la|un|una|algun|alguna)\\s+)?" + EXACT_MEDIA_SITE
        + "|(?:hay|existe(?:n)?)\\s+(?:(?:un|una|algun|alguna)\\s+)?" + EXACT_MEDIA_SITE + ")");
    private static final Pattern LINK_FOLLOW_UP = Pattern.compile(
        "^(?:y )?(?:" + SHARE_LINK + "|(?:el|un)\\s+(?:link|enlace|url))[\\p{P}\\s]*$");
    private static final Pattern FIND_MEDIA = Pattern.compile(
        "^" + LOOKUP_ACTION + "\\s+(?:un|una)\\s+(?:cancion|video)\\b");
    private static final String NO_WEB_RESULT = "No he hecho esa búsqueda. Para buscar información pública, abre Opciones → Aplicaciones y herramientas → Buscar en Internet sin clave cuando tengas conexión. No te puedo dar un enlace verificado desde este chat.";
    private static final String ASK_FOR_MEDIA = "¿Qué título, artista o frase recuerdas? No he buscado ninguna canción o vídeo todavía.";
    // Only an empty generation is safe to retry automatically. Other I/O errors
    // (RAM, heat, model integrity, storage, cancellation) must retain their policy.
    static final class EmptyAnswer extends IOException {
        EmptyAnswer(){super("El motor no devolvió texto. Conservé tu borrador.");}
    }
    private static final class PersistentCopy extends IOException {
        PersistentCopy(){super("El modelo copió tu solicitud. Conservé tu borrador.");}
    }
    private LunaBrain(){}

    static Result answer(String user,List<String[]> recent,Answerer local,Answerer freeExternal)throws Exception{
        if(LunaContext.asksCapabilities(user))
            return new Result(capabilityReport(local!=null,freeExternal!=null),Route.TOOL);
        String identity=LunaContext.direct(user);
        if(identity!=null)return new Result(identity,Route.IDENTITY);
        String publicSearch=publicSearchGuidance(user,recent);
        if(publicSearch!=null)return new Result(publicSearch,Route.TOOL);
        String tool=LocalTools.routeWithHistory(user,recent);
        if(tool!=null)return new Result(tool,Route.TOOL);
        if(Thread.currentThread().isInterrupted())throw new InterruptedIOException();
        String comparison=GroundedComparison.route(user);
        if(comparison!=null)return new Result(comparison,Route.TOOL);
        IOException localFailure=null;
        if(local!=null){
            try{
                LunaPlanShape plan = LunaPlanShape.detect(user);
                if (plan != null) return answerPlan(user,recent,local,plan);
                String response;
                boolean repairedEmpty=false;
                boolean socialOpening=LunaContext.shortSocialOpeningQuestion(user);
                boolean socialExchange=LunaContext.shortSocialExchange(user,recent);
                try {
                    response=clean(local.respond(socialOpening
                        ?LunaContext.shortSocialOpeningPrompt()
                        :socialExchange?LunaContext.shortSocialTurn(user,false):LunaContext.prompt(user,recent)));
                } catch(EmptyAnswer empty) {
                    if(Thread.currentThread().isInterrupted())throw new InterruptedIOException();
                    // The engine has already released its native session. Keep the
                    // original context, and let the next call recheck device limits.
                    repairedEmpty=true;
                    String repairRequest="Responde de forma breve y concreta a esta solicitud: "+user;
                    response=clean(local.respond(socialOpening
                        ?LunaContext.shortSocialOpeningRetry()
                        :socialExchange?LunaContext.shortSocialTurn(user,true):LunaContext.prompt(repairRequest,recent)));
                    // The corrective directive was never requested by the user. Catch its exact
                    // reproduction even when the underlying request is below the long-copy threshold.
                    if(fold(response).equals(fold(repairRequest)))throw new PersistentCopy();
                }
                if(unresponsive(user,response,recent)){
                   if(repairedEmpty)throw new IOException("El modelo no respondió a tu pregunta. Conservé tu borrador.");
                   // One corrective attempt at most; no history written until a substantive answer arrives.
                   boolean loop=loopsInside(response);
                   boolean copy=copiesRequest(user,response);
                   String request=(copy
                       ?"Realiza esta tarea y da el resultado, sin copiar el enunciado: "
                       :loop?"Responde brevemente a la solicitud original, sin repetir frases: "
                       :"Da una respuesta concreta a esta pregunta, sin saludos ni plantillas: ")+user;
                   boolean generic=LunaContext.isGenericSalutation(user,response);
                   // A copied context heading is not a reason to discard the
                   // user's previous turn: a follow-up may depend on it.
                   List<String[]> correctionHistory=(repeated(user,response,recent)||generic)
                       ?LunaContext.withoutRepeatedReply(recent,response)
                       :(loop||copy||echoesContext(response))?recent:Collections.emptyList();
                   if(Thread.currentThread().isInterrupted())throw new InterruptedIOException();
                   String narrative=repeated(user,response,recent)
                       ?LunaContext.narrativeRetry(user,response,recent):null;
                   String retry=narrative!=null?narrative:socialOpening
                       ?LunaContext.shortSocialOpeningRetry()
                       :socialExchange?LunaContext.shortSocialTurn(user,true)
                       :(generic||LunaContext.echoesShortSocialContinuation(user,response))
                           &&LunaContext.shortSocialContinuation(user)
                           ?LunaContext.shortSocialRetry(user):LunaContext.prompt(request,correctionHistory);
                   response=clean(local.respond(retry));
                   if(copiesRequest(user,response)||copy&&copiesRequest(request,response)
                       ||narrative!=null&&copiesRequest(narrative,response))throw new PersistentCopy();
                   if(unresponsive(user,response,recent))
                       throw new IOException("El modelo no respondió a tu pregunta. Conservé tu borrador.");
                }
                return new Result(response,Route.LOCAL);
            }catch(InterruptedIOException interrupted){throw interrupted;}
            catch(PersistentCopy copy){throw copy;}
            catch(IOException unavailable){localFailure=unavailable;}
        }
        if(Thread.currentThread().isInterrupted())throw new InterruptedIOException();
        if(freeExternal!=null){
            // Deliberately omit the SQLite history, device memory, and attached system metadata.
            String response=clean(freeExternal.respond(LunaContext.prompt(user,Collections.emptyList())));
            if(unresponsive(user,response,recent))throw new IOException("El modelo externo no respondió a tu pregunta.");
            return new Result(response,Route.FREE_EXTERNAL);
        }
        if(localFailure!=null)throw localFailure;
        throw new IOException("Prepara el modelo en la app. Sin modelo o respaldo gratuito autorizado no se genera una respuesta.");
    }

    private static Result answerPlan(String user,List<String[]> recent,Answerer local,LunaPlanShape plan)
        throws Exception {
        String first = null;
        try { first = clean(local.respond(plan.firstPrompt(user,recent))); }
        catch (EmptyAnswer ignored) { /* Use the same one-retry budget as ordinary local chat. */ }
        if (first != null && !unresponsive(user,first,recent) && plan.complete(first))
            return new Result(first,Route.LOCAL);
        if (Thread.currentThread().isInterrupted()) throw new InterruptedIOException();
        String options = first != null && !unresponsive(user,first,recent) ? plan.optionsOnly(first) : null;
        String revised = clean(local.respond(plan.retryPrompt(user,recent,options)));
        String combined = options == null || plan.complete(revised) ? revised : options + "\n" + revised;
        if (!plan.complete(combined) || unresponsive(user,combined,recent))
            throw new IOException("No pude completar las opciones y su elección. Conservé tu borrador.");
        return new Result(combined,Route.LOCAL);
    }

    private static String capabilityReport(boolean localFileVisible,boolean externalPermittedForTurn) {
        // A registered local route means the model file was present, not that it loaded or ran.
        // An external route means policy permits a request this turn, not that the provider answered.
        String local=localFileVisible
            ?"Hay un modelo local en el móvil; todavía no he probado que pueda cargarlo para este turno."
            :"No hay un modelo local preparado para conversación general sin Internet.";
        String external=externalPermittedForTurn
            ?"El respaldo externo está habilitado para este mensaje; no he comprobado conexión ni cuota."
            :"El respaldo externo no está habilitado para este mensaje.";
        return "Sin modelo puedo hacer cálculos y dar la fecha y hora del móvil. Desde Adjuntar puedo extraer texto de imágenes y de PDF con texto. "
            +local+" "+external+" No hago búsquedas automáticas desde el chat.";
    }

    private static String searchRequest(String user) {
        return fold(user).replaceAll("\\s+"," ")
            .replaceFirst("^[\\p{P}\\s]*(?:(?:luna|por favor)[\\s,;:]+[\\p{P}\\s]*){0,2}","");
    }

    private static String publicSearchGuidance(String user,List<String[]> recent){
        if(user==null||user.length()>4096)return null;
        String request=searchRequest(user);
        if(PUBLIC_WEB_REQUEST.matcher(request).find())return NO_WEB_RESULT;
        if(FIND_MEDIA.matcher(request).find())return ASK_FOR_MEDIA;
        if(!LINK_FOLLOW_UP.matcher(request).matches())return null;
        // Only the immediate turn qualifies. Exact expected replies avoid treating older,
        // unrelated messages or a model's unverified link as a completed lookup.
        if(recent!=null&&!recent.isEmpty()){
            String[] last=recent.get(recent.size()-1);
            if(last!=null&&last.length>=2&&last[0]!=null&&last[0].length()<=4096){
                String prior=searchRequest(last[0]);
                if(NO_WEB_RESULT.equals(last[1])&&PUBLIC_WEB_REQUEST.matcher(prior).find())
                    return "No tengo un enlace verificado: no he hecho la búsqueda.";
                if(ASK_FOR_MEDIA.equals(last[1])&&FIND_MEDIA.matcher(prior).find())
                    return ASK_FOR_MEDIA;
            }
        }
        return "¿De qué página, vídeo o canción quieres el enlace?";
    }

    private static boolean unresponsive(String user,String reply,List<String[]> recent){
        return repeated(user,reply,recent)||echoesContext(reply)||loopsInside(reply)||copiesRequest(user,reply)
            ||LunaContext.echoesShortSocialContinuation(user,reply)||LunaContext.echoesShortSocialOpening(user,reply)
            ||LunaContext.isGenericSalutation(user,reply);
    }

    /** Reject a dominant uninterrupted loop, not an ordinary repeated word or refrain. */
    private static boolean loopsInside(String reply){
        if(reply.length()<80)return false;
        // Cap work even for an unexpectedly long external reply.
        String sample=reply.substring(0,Math.min(reply.length(),4096)).toLowerCase(Locale.ROOT);
        var matcher=WORD.matcher(sample);
        List<String> words=new ArrayList<>();
        while(matcher.find()&&words.size()<384)words.add(matcher.group());
        int count=words.size();
        if(count<32)return false;
        // Same motif 5+ times, covering at least two thirds of sampled words.
        for(int period=1;period<=8&&5*period<=count;period++){
            int consecutive=0;
            for(int i=period;i<count;i++){
                consecutive=words.get(i).equals(words.get(i-period))?consecutive+1:0;
                if(consecutive>=4*period&&(consecutive+period)*3>=count*2)return true;
            }
        }
        return false;
    }

    /** Detect a mostly contiguous transcription of the long request, not common vocabulary. */
    private static boolean copiesRequest(String request,String reply){
        if(request==null||request.length()<100||reply.length()<100||request.length()>4096||reply.length()>4096)return false;
        String original=fold(request);
        if(COPY_ALLOWED.matcher(original.replaceFirst("^[\\p{P}\\s]+","")).find())return false;
        List<String> from=copyWords(original), got=copyWords(fold(reply));
        if(from.size()<16||got.size()<16)return false;
        int[] run=new int[got.size()+1];
        for(String word:from){
            for(int i=got.size();i>0;i--){
                run[i]=word.equals(got.get(i-1))?run[i-1]+1:0;
                // Require a dominant exact stretch in both, ignoring case, accents and punctuation only.
                if(run[i]>=16&&run[i]*5>=from.size()*4&&run[i]*5>=got.size()*4)return true;
            }
        }
        return false;
    }

    private static String fold(String value){
        return Normalizer.normalize(value.toLowerCase(Locale.ROOT),Normalizer.Form.NFD)
            .replaceAll("\\p{M}+","").strip();
    }

    private static List<String> copyWords(String value){
        var match=WORD.matcher(value);
        List<String> words=new ArrayList<>();
        while(match.find()){
            if(words.size()>=384)return Collections.emptyList();
            words.add(match.group());
        }
        return words;
    }

    private static boolean echoesContext(String reply){
        String lower=reply.toLowerCase(java.util.Locale.ROOT).stripLeading();
        return lower.startsWith("anterior luna:")||lower.startsWith("anterior usuario:")
            ||lower.startsWith("historial citado:")||lower.startsWith("solicitud actual del usuario:")
            ||lower.startsWith("petición anterior (referencia):")
            ||lower.startsWith("última escena (referencia):")||lower.startsWith("petición actual:");
    }

    private static boolean repeated(String user,String reply,List<String[]> recent){
        // Short factual answers can legitimately match across different questions.
        // An explicit continuation, by contrast, must not give the same scene again.
        return (reply.codePointCount(0,reply.length()) >= 24 || LunaContext.asksNarrativeContinuation(user))
            && LunaContext.repeatedForDifferentPrompt(user,reply,recent);
    }

    private static String clean(String answer)throws IOException{
        if(answer==null||answer.isBlank())throw new EmptyAnswer();
        return answer.strip();
    }
}
