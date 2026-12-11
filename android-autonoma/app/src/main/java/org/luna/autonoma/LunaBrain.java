package org.luna.autonoma;

import java.io.IOException;
import java.io.InterruptedIOException;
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
    private LunaBrain(){}

    static Result answer(String user,List<String[]> recent,Answerer local,Answerer freeExternal)throws Exception{
        String identity=LunaContext.direct(user);
        if(identity!=null)return new Result(identity,Route.IDENTITY);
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
                   String request=(loop
                       ?"Responde brevemente a la solicitud original, sin repetir frases: "
                       :"Da una respuesta concreta a esta pregunta, sin saludos ni plantillas: ")+user;
                   List<String[]> correctionHistory=(loop||LunaContext.isGenericSalutation(user,response))
                       ?recent:Collections.emptyList();
                   response=clean(local.respond(LunaContext.prompt(request,correctionHistory)));
                   if(unresponsive(user,response,recent))
                       throw new IOException("El modelo no respondió a tu pregunta. Conservé tu borrador.");
                }
                return new Result(response,Route.LOCAL);
            }catch(InterruptedIOException interrupted){throw interrupted;}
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

    private static boolean unresponsive(String user,String reply,List<String[]> recent){
        return repeated(user,reply,recent)||echoesContext(reply)||loopsInside(reply)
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
