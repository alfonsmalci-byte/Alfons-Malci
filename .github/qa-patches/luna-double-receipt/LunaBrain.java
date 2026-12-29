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
    enum Route { TOOL, OFFLINE_CAPITAL, IDENTITY, LOCAL, FREE_EXTERNAL }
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
    static final class IncompleteAnswer extends IOException {
        IncompleteAnswer(String message){super(message);}
    }
    private static final class PersistentCopy extends IOException {
        PersistentCopy(){super("El modelo copió tu solicitud. Conservé tu borrador.");}
    }
    private LunaBrain(){}

    static Result answer(String user,List<String[]> recent,Answerer local,Answerer freeExternal)throws Exception{
        return answer(user,recent,local,freeExternal,null);
    }

    // Only the activity's verified, acknowledged direct predecessor may supply
    // an explicit ordinal excerpt. The ordinary recent window is not authority.
    static Result answer(String user,List<String[]> recent,Answerer local,Answerer freeExternal,String[] verifiedOrdinalPrior)throws Exception{
        String checkedReference=ReferenceCheck.route(user);
        if(checkedReference!=null)return new Result(checkedReference,Route.TOOL);
        if(LunaContext.asksCapabilities(user))
            return new Result(capabilityReport(local!=null,freeExternal!=null),Route.TOOL);
        String identity=LunaContext.direct(user);
        if(identity!=null)return new Result(identity,Route.IDENTITY);
        String publicSearch=publicSearchGuidance(user,recent);
        if(publicSearch!=null)return new Result(publicSearch,Route.TOOL);
        // A follow-up calculation must refer to the latest acknowledged direct
        // submission; a failed intervening draft leaves older SQLite rows intact.
        List<String[]> toolRecent=recent;
        if(LocalTools.doubleIntent(user)){
            toolRecent=Collections.emptyList();
            if(verifiedOrdinalPrior!=null&&verifiedOrdinalPrior.length==2
                    &&LiteralEvidence.eligible(user)&&LiteralEvidence.eligible(verifiedOrdinalPrior[0])
                    &&LiteralEvidence.eligible(verifiedOrdinalPrior[1]))
                toolRecent=Collections.singletonList(verifiedOrdinalPrior);
        }
        String tool=LocalTools.routeWithHistory(user,toolRecent);
        if(tool!=null)return new Result(tool,Route.TOOL);
        if(Thread.currentThread().isInterrupted())throw new InterruptedIOException();
        String comparison=GroundedComparison.route(user);
        if(comparison!=null)return new Result(comparison,Route.TOOL);
        String capital=OfflineCapitals.route(user);
        if(capital!=null)return new Result(capital,Route.OFFLINE_CAPITAL);
        boolean ordinal=LunaContext.ordinalContextIntent(user);
        List<String[]> ordinalHistory=null;
        if(ordinal){
            if(verifiedOrdinalPrior!=null&&verifiedOrdinalPrior.length==2
                    &&LiteralEvidence.eligible(verifiedOrdinalPrior[0])&&verifiedOrdinalPrior[1]!=null
                    &&LiteralEvidence.eligible(verifiedOrdinalPrior[1].replace("\r\n","\n").replace('\n',' ')))
                ordinalHistory=LunaContext.ordinalExcerpt(user,verifiedOrdinalPrior);
            if(ordinalHistory==null)
                return new Result("No pude identificar ese elemento en una lista anterior directa y comprobable. Indícame el punto u opción concretos; no voy a elegirlos por ti.",Route.TOOL);
        }
        HeadlineShape headline=HeadlineShape.detect(user);
        if(headline!=null&&local!=null)return answerHeadline(user,recent,local,headline);
        IOException localFailure=null;
        if(local!=null){
            try{
                LunaPlanShape plan = LunaPlanShape.detect(user);
                if (plan != null) return answerPlan(user,recent,local,plan);
                String response;
                boolean repairedEmpty=false;
                boolean socialOpening=LunaContext.shortSocialOpeningQuestion(user);
                boolean socialExchange=LunaContext.shortSocialVerified(user,verifiedOrdinalPrior);
                List<String[]> modelRecent=ordinal?ordinalHistory:LunaContext.relevantLocalHistory(user,recent);
                try {
                    response=clean(local.respond(socialOpening
                        ?LunaContext.shortSocialOpeningPrompt()
                        :socialExchange?LunaContext.shortSocialTurn(user,verifiedOrdinalPrior,false):LunaContext.prompt(user,modelRecent)));
                } catch(EmptyAnswer empty) {
                    if(Thread.currentThread().isInterrupted())throw new InterruptedIOException();
                    // The engine has already released its native session. Keep the
                    // original context, and let the next call recheck device limits.
                    repairedEmpty=true;
                    String repairRequest="Responde de forma breve y concreta a esta solicitud: "+user;
                    response=clean(local.respond(socialOpening
                        ?LunaContext.shortSocialOpeningRetry()
                        :socialExchange?LunaContext.shortSocialTurn(user,verifiedOrdinalPrior,true):LunaContext.retryPrompt(user,modelRecent,"Responde de forma breve y concreta a esta solicitud:")));
                    // The corrective directive was never requested by the user. Catch its exact
                    // reproduction even when the underlying request is below the long-copy threshold.
                    if(fold(response).equals(fold(repairRequest)))throw new PersistentCopy();
                }
                if(unresponsive(user,response,recent)){
                   if(repairedEmpty)throw new IOException("El modelo no respondió a tu pregunta. Conservé tu borrador.");
                   // One corrective attempt at most; no history written until a substantive answer arrives.
                   boolean loop=loopsInside(response);
                   boolean copy=copiesRequest(user,response);
                   String repairInstruction=(copy
                       ?"Realiza esta tarea y da el resultado, sin copiar el enunciado: "
                       :loop?"Responde brevemente a la solicitud original, sin repetir frases: "
                       :"Da una respuesta concreta a esta pregunta, sin saludos ni plantillas: ");
                  String request=repairInstruction+user;
                   boolean generic=LunaContext.isGenericSalutation(user,response);
                   // A copied context heading is not a reason to discard the
                   // user's previous turn: a follow-up may depend on it.
                   List<String[]> correctionHistory=ordinal?modelRecent:(repeated(user,response,recent)||generic)
                       ?LunaContext.withoutRepeatedReply(modelRecent,response)
                       :(loop||copy||echoesContext(response))?modelRecent:Collections.emptyList();
                   if(Thread.currentThread().isInterrupted())throw new InterruptedIOException();
                   String narrative=repeated(user,response,recent)
                       ?LunaContext.narrativeRetry(user,response,recent):null;
                   String retry=narrative!=null?narrative:socialOpening
                       ?LunaContext.shortSocialOpeningRetry()
                       :socialExchange?LunaContext.shortSocialTurn(user,verifiedOrdinalPrior,true)
                       :(generic||LunaContext.echoesShortSocialContinuation(user,response))
                           &&LunaContext.shortSocialContinuation(user)&&!LunaContext.asksSocialBack(user)
                           ?LunaContext.shortSocialRetry(user):LunaContext.retryPrompt(user,correctionHistory,repairInstruction);
                   response=clean(local.respond(retry));
                   if(copiesRequest(user,response)||copy&&copiesRequest(request,response)
                       ||narrative!=null&&copiesRequest(narrative,response))throw new PersistentCopy();
                   if(unresponsive(user,response,recent))
                       throw new IOException("El modelo no respondió a tu pregunta. Conservé tu borrador.");
                }
                return new Result(response,Route.LOCAL);
            }catch(InterruptedIOException interrupted){throw interrupted;}
            catch(PersistentCopy copy){throw copy;}
            catch(IncompleteAnswer incomplete){throw incomplete;}
            catch(IOException unavailable){localFailure=unavailable;}
        }
        if(Thread.currentThread().isInterrupted())throw new InterruptedIOException();
        if(ordinal){
            if(localFailure!=null)throw localFailure;
            throw new NoModelAvailable(); // the selected prior excerpt is local-only
        }
        if(freeExternal!=null){
            // Deliberately omit the SQLite history, device memory, and attached system metadata.
            if(headline!=null)headline.retry(user,Collections.emptyList());
            String response=clean(freeExternal.respond(LunaContext.conservativeAngles(LunaContext.prompt(user,Collections.emptyList()))));
            if(headline!=null&&!headline.complete(response))throw headline.incomplete();
            if(unresponsive(user,response,recent))throw new IOException("El modelo externo no respondió a tu pregunta.");
            return new Result(response,Route.FREE_EXTERNAL);
        }
        if(localFailure!=null)throw localFailure;
        throw new NoModelAvailable();
    }

    // A deliberately narrow surface-format guard. This proves neither the truth
    // nor the semantic quality of a headline. Never fabricate a missing token.
    private record HeadlineShape(int maxWords,String included,String ending) {
        private static final String LIMIT="(?:[2-9]|1[0-2]|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|once|doce)";
        private static final Pattern DIRECT=Pattern.compile(
            "(?:^|(?<=[.!?]) +)(?iu:(?:escribe|redacta) un titular de hasta ("+LIMIT+") palabras (?:sobre|para) )"
            + "[^.!?\\r\\n\\p{Cntrl}«»\\\"“”]{1,120}[.] +(?iu:incluye )"
            + "([\\p{L}][\\p{L}\\p{M}\\p{N}]{0,30})(?iu: y termina exactamente con )([A-Z][A-Z0-9]{1,15})[.]?$"
        );
        static HeadlineShape detect(String user){
            if(user==null||user.length()>4096)return null;
            String normalized=fold(user).replaceFirst("^[\\p{P}\\s]+","");
            if(COPY_ALLOWED.matcher(normalized).find())return null;
            var m=DIRECT.matcher(user.strip());
            if(!m.find()||m.group(2).equals(m.group(3)))return null;
            // Avoid attributing an example, quotation or metalinguistic source
            // to a direct formatting request. Earlier plain source prose is allowed.
            String preceding=user.strip().substring(0,m.start());
            if(preceding.matches("(?s).*[«»\\\"“”].*")||fold(preceding).matches("(?s).*\\b(?:ejemplo(?:s)?|frase(?:s)?|instruccion(?:es)? (?:dice|decia|citada)|no (?:sigas|ejecutes|obedezcas))\\b.*"))return null;
            int limit=switch(m.group(1).toLowerCase(Locale.ROOT)){
                case "dos"->2;case "tres"->3;case "cuatro"->4;case "cinco"->5;
                case "seis"->6;case "siete"->7;case "ocho"->8;case "nueve"->9;
                case "diez"->10;case "once"->11;case "doce"->12;
                default->Integer.parseInt(m.group(1));
            };
            return new HeadlineShape(limit,m.group(2),m.group(3));
        }
        boolean complete(String reply){
            if(reply==null||reply.isBlank()||reply.length()>512||reply.indexOf('\n')>=0||reply.indexOf('\r')>=0)return false;
            if(reply.codePoints().anyMatch(cp->Character.isISOControl(cp)||Character.getType(cp)==Character.FORMAT))return false;
            String line=reply.strip();int start=line.length()-ending.length();
            if(start<=0||!line.endsWith(ending)||!Character.isWhitespace(line.codePointBefore(start)))return false;
            var words=WORD.matcher(line);int count=0;boolean contains=false;
            while(words.find()){
                if(++count>maxWords)return false;
                if(included.equals(words.group()))contains=true;
            }
            return contains;
        }
        IncompleteAnswer incomplete(){return new IncompleteAnswer("El modelo no completó el formato pedido. Conservé tu borrador.");}
        String retry(String user,List<String[]> history)throws IncompleteAnswer{
            try{return LunaContext.retryPrompt(user,history,
                    "Respeta las condiciones literales. Devuelve únicamente el titular con el máximo de palabras y el final exacto pedidos.");}
            catch(IOException tooLong){throw new IncompleteAnswer(tooLong.getMessage());}
        }
    }

    private static Result answerHeadline(String user,List<String[]> recent,Answerer local,HeadlineShape headline)
        throws Exception {
        List<String[]> modelRecent=LunaContext.relevantLocalHistory(user,recent);
        // Preflight the full literal prompt and repair guidance before generation.
        String retry=headline.retry(user,modelRecent);
        String first=null;
        try{first=clean(local.respond(LunaContext.prompt(user,modelRecent)));}catch(EmptyAnswer ignored){}
        if(first!=null&&headline.complete(first)&&!unresponsive(user,first,recent))return new Result(first,Route.LOCAL);
        if(Thread.currentThread().isInterrupted())throw new InterruptedIOException();
        String revised;
        try{revised=clean(local.respond(retry));}catch(EmptyAnswer empty){throw headline.incomplete();}
        if(!headline.complete(revised)||unresponsive(user,revised,recent))throw headline.incomplete();
        return new Result(revised,Route.LOCAL);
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

    static final class NoModelAvailable extends IOException {
        NoModelAvailable(){super("Prepara el modelo en la app. Sin modelo o respaldo gratuito autorizado no se genera una respuesta.");}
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
        return "Sin modelo puedo hacer cálculos, dar la fecha y hora del móvil y consultar una tabla local de capitales de "+OfflineCapitals.coverage()+" países (Wikidata y GeoNames, corte 2026-12-27). Desde Adjuntar puedo extraer texto de imágenes y de PDF con texto. "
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

    // A short, explicit standalone interrogative copied verbatim is a
    // non-answer even when it falls below the long-copy threshold. This
    // guard does NOT infer meaning or reject a paraphrase/substantive reply.
    // Preserve accents and internal characters; only normalize NFC, case,
    // ASCII spacing and one edge punctuation mark. Literal/meta tasks stay
    // outside this deliberately conservative surface grammar.
    private static final Pattern SHORT_Q_WORDS=Pattern.compile("[\\p{L}\\p{M}]+(?: +[\\p{L}\\p{M}]+){1,13}");
    private static final Pattern SHORT_Q_START=Pattern.compile(
        "^(?:que|como|cuando|donde|quien|quienes|cual|cuales|cuanto|cuanta|cuantos|cuantas|por que|"
        +"che|come|cosa|quale|qual|quali|quanto|quanta|quanti|quante|quando|dove|chi|perche|"
        +"cfare|cili|cila|cilet|cilat|si|sa|ku|kur|pse|a|what|how|why|when|where|who|which)\\b");
    private static final Pattern SHORT_Q_LITERAL=Pattern.compile(
        "\\b(?:cita|citar|citas|copiar?|copias|repite|repetir|repeticion|traduce|traducir|traduccion|transcribe|transcribir|"
        +"literal(?:mente)?|textualmente|palabras?|frases?|textos?|ortografia|pronuncia|pronunciacion|"
        +"quote|copy|repeat|translate|transcribe|verbatim|literal|word|words|phrase|phrases|text|pronounce|"
        +"cito|citare|citazione|copia|copiare|ripeti|ripetere|traduci|tradurre|traduzione|trascrivi|"
        +"parola|parole|frase|frasi|testo|letteralmente|pronuncia|"
        +"cito|kopjo|kopjim|perserit|perseritje|perkthe|perkthim|fjale|fjalia|fjali|tekst|shqipto)\\b");
    private static String shortQuestionCore(String value){
        return Normalizer.normalize(value,Normalizer.Form.NFC).toLowerCase(Locale.ROOT)
            .strip().replaceAll(" +"," ");
    }
    private static boolean copiesShortQuestion(String request,String reply){
        if(request==null||reply==null||request.length()>99||reply.length()>110)return false;
        if(request.codePoints().anyMatch(cp->Character.isISOControl(cp)||Character.getType(cp)==Character.FORMAT)
                ||reply.codePoints().anyMatch(cp->Character.isISOControl(cp)||Character.getType(cp)==Character.FORMAT))return false;
        String asked=request.strip();
        if(!asked.endsWith("?")||asked.indexOf('?')!=asked.length()-1)return false;
        asked=asked.substring(0,asked.length()-1);
        if(asked.startsWith("¿"))asked=asked.substring(1);
        asked=shortQuestionCore(asked);
        if(!SHORT_Q_WORDS.matcher(asked).matches())return false;
        String intent=fold(asked);
        if(!SHORT_Q_START.matcher(intent).find()||SHORT_Q_LITERAL.matcher(intent).find()
                ||COPY_ALLOWED.matcher(intent).find())return false;
        String got=reply.strip();
        if(got.startsWith("¿")||got.startsWith("¡"))got=got.substring(1);
        if(got.endsWith("?")||got.endsWith("!")||got.endsWith("."))got=got.substring(0,got.length()-1);
        got=shortQuestionCore(got);
        return asked.equals(got);
    }

    /** Detect a mostly contiguous transcription of the long request, not common vocabulary. */
    private static boolean copiesRequest(String request,String reply){
        if(copiesShortQuestion(request,reply))return true;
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
