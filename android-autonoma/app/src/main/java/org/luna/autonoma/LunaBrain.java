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
    // Real-world lodging requests require current evidence; the local model cannot verify dates or price.
    private static final Pattern LODGING_LOOKUP = Pattern.compile(
        "^" + LOOKUP_ACTION + "\\s+(?:(?:un|una|algun|alguna|unos|unas)\\s+)?(?:apartamentos?|casas?|chalets?|chales?|alojamientos?|hoteles?|villas?)\\b"
        + ".*\\b(?:alquiler|alquilar|disponibilidad|disponibles?|precios?|euros?|noches?|cerca|desde|enero|diciembre|airbnb|booking|personas)\\b");
    private static final Pattern SHORT_CHALET_LOOKUP = Pattern.compile(
        "^" + LOOKUP_ACTION + "\\s+(?:(?:un|algun)\\s+)?(?:chales?|chalets?)\\b[\\p{P}\\s]*$");
    private static final String LODGING_DETAIL =
        "(?:(?:el|la|los|las|un|una)\\s+)?(?:precio(?: total| final)?|fotos?|fotografias?|telefono|contacto)";
    private static final Pattern LODGING_FOLLOW_UP = Pattern.compile(
        "^(?:y\\s+)?(?:(?:dime|dame|pasame|mandame|enviame)\\s+)?"
        + LODGING_DETAIL + "(?:\\s+y\\s+" + LODGING_DETAIL + "){0,2}[\\p{P}\\s]*$");
    private static final Pattern LINK_FOLLOW_UP = Pattern.compile(
        "^(?:y )?(?:" + SHARE_LINK + "|(?:el|un)\\s+(?:link|enlace|url))[\\p{P}\\s]*$");
    private static final Pattern FIND_MEDIA = Pattern.compile(
        "^" + LOOKUP_ACTION + "\\s+(?:un|una)\\s+(?:cancion|video)\\b");
    private static final String NO_WEB_RESULT = "No he hecho esa búsqueda. Para buscar información pública, abre Opciones → Aplicaciones y herramientas → Buscar en Internet sin clave cuando tengas conexión. No te puedo dar un enlace verificado desde este chat.";
    private static final String NO_LODGING_DETAILS = "No he hecho esa búsqueda. No tengo un precio, fotos ni contacto verificados.";
    private static final String ASK_FOR_MEDIA = "¿Qué título, artista o frase recuerdas? No he buscado ninguna canción o vídeo todavía.";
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
        IOException localFailure=null;
        if(local!=null){
            try{
                String response=clean(local.respond(LunaContext.prompt(user,recent)));
                if(unresponsive(user,response,recent)){
                   // One corrective attempt at most; no history written until a substantive answer arrives.
                   boolean loop=loopsInside(response);
                   boolean copy=copiesRequest(user,response);
                   String request=(copy
                       ?"Realiza esta tarea y da el resultado, sin copiar el enunciado: "
                       :loop?"Responde brevemente a la solicitud original, sin repetir frases: "
                       :"Da una respuesta concreta a esta pregunta, sin saludos ni plantillas: ")+user;
                   List<String[]> correctionHistory=repeated(user,response,recent)
                       ?LunaContext.withoutRepeatedReply(recent,response)
                       :(loop||copy||LunaContext.isGenericSalutation(user,response))?recent:Collections.emptyList();
                   if(Thread.currentThread().isInterrupted())throw new InterruptedIOException();
                   response=clean(local.respond(LunaContext.prompt(request,correctionHistory)));
                   if(copiesRequest(user,response)||copy&&copiesRequest(request,response))throw new PersistentCopy();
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

    private static boolean lodgingLookup(String request) {
        return LODGING_LOOKUP.matcher(request).find() || SHORT_CHALET_LOOKUP.matcher(request).matches();
    }

    private static String[] recentPair(List<String[]> recent,int back) {
        if(recent==null||recent.size()<=back)return null;
        String[] turn=recent.get(recent.size()-1-back);
        return turn!=null&&turn.length>=2&&turn[0]!=null&&turn[0].length()<=4096 ? turn : null;
    }

    private static boolean unsearchedLodging(String[] turn) {
        return turn!=null&&NO_WEB_RESULT.equals(turn[1])&&lodgingLookup(searchRequest(turn[0]));
    }

    private static String publicSearchGuidance(String user,List<String[]> recent){
        if(user==null||user.length()>4096)return null;
        String request=searchRequest(user);
        if(PUBLIC_WEB_REQUEST.matcher(request).find()||lodgingLookup(request))return NO_WEB_RESULT;
        if(FIND_MEDIA.matcher(request).find())return ASK_FOR_MEDIA;
        String[] last=recentPair(recent,0);
        if(LODGING_FOLLOW_UP.matcher(request).matches()) {
            if(unsearchedLodging(last))return NO_LODGING_DETAILS;
            if(last!=null&&NO_LODGING_DETAILS.equals(last[1])
                &&LODGING_FOLLOW_UP.matcher(searchRequest(last[0])).matches()
                &&unsearchedLodging(recentPair(recent,1)))return NO_LODGING_DETAILS;
        }
        if(!LINK_FOLLOW_UP.matcher(request).matches())return null;
        // Only the immediate turn qualifies. Exact expected replies avoid treating older,
        // unrelated messages or a model's unverified link as a completed lookup.
        if(last!=null){
            String prior=searchRequest(last[0]);
            if(NO_WEB_RESULT.equals(last[1])&&(PUBLIC_WEB_REQUEST.matcher(prior).find()||lodgingLookup(prior)))
                return "No tengo un enlace verificado: no he hecho la búsqueda.";
            if(ASK_FOR_MEDIA.equals(last[1])&&FIND_MEDIA.matcher(prior).find())
                return ASK_FOR_MEDIA;
        }
        return "¿De qué página, vídeo o canción quieres el enlace?";
    }

    private static boolean unresponsive(String user,String reply,List<String[]> recent){
        return repeated(user,reply,recent)||echoesContext(reply)||loopsInside(reply)||copiesRequest(user,reply)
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
            ||lower.startsWith("historial citado:")||lower.startsWith("solicitud actual del usuario:");
    }

    private static boolean repeated(String user,String reply,List<String[]> recent){
        return reply.codePointCount(0,reply.length()) >= 24 && LunaContext.repeatedForDifferentPrompt(user,reply,recent);
    }

    private static String clean(String answer)throws IOException{
        if(answer==null||answer.isBlank())throw new IOException("No llegó una respuesta útil.");
        return answer.strip();
    }
}
