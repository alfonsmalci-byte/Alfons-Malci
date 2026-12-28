package org.luna.autonoma;
import java.util.*;
import java.util.concurrent.atomic.AtomicInteger;
final class SocialGroundingHostQa {
    static final String OBSERVED_PRIOR="Que tal te va?",OBSERVED="Yo bien,y tú?",BARE="¿Y tú?";
    static final String[] prior={OBSERVED_PRIOR,"Estoy disponible para conversar."};
    static final String[] priorOther={"Qué es una brújula?","Una brújula indica el norte."};
    static final String[] normal={"¿Cómo estás?","Estoy disponible para conversar."};
    static final String FINAL="Me encuentro preparada para seguir charlando contigo.";
    static void req(boolean value,String what){if(!value)throw new AssertionError(what);}
    static List<String> call(String user,String[] history,String[] verified,boolean forceRetry)throws Exception{
        List<String> prompts=new ArrayList<>();
        LunaBrain.Result got=LunaBrain.answer(user,history==null?List.of():List.<String[]>of(history),input->{
            prompts.add(input);
            if(forceRetry&&prompts.size()==1)return user;
            return FINAL;
        },null,verified);
        req(FINAL.equals(got.text),"fixture result not committed: "+got.text);
        req(prompts.size()==(forceRetry?2:1),"bounded callback count "+prompts.size());
        return prompts;
    }
    static void grounded(List<String> prompts,String user,String previous){
        for(String p:prompts){
            req(p.contains("Mensaje anterior del usuario (referencia): «"+previous+"»"),"actual previous text lost: "+p);
            req(p.contains("Mensaje actual del usuario: «"+user+"»"),"actual current text lost: "+p);
            req(!p.contains("Yo estoy bien."),"invented wellbeing: "+p);
        }
    }
    static void ordinary(List<String> prompts){
        for(String p:prompts){
            req(!p.contains("Mensaje anterior del usuario (referencia):"),"unqualified social history accepted: "+p);
            req(!p.contains("Yo estoy bien."),"invented wellbeing without direct context: "+p);
        }
    }
    public static void main(String[] args)throws Exception{
        if(args[0].equals("baseline")){
            req(!LunaContext.shortSocialContinuation(OBSERVED),"baseline observed direct form unexpectedly recognized");
            req(!LunaContext.shortSocialExchange(OBSERVED,List.<String[]>of(prior)),"baseline expected observed form not routed");
            req(LunaContext.shortSocialTurn(BARE,false).contains("Yo estoy bien."),"baseline fabricated-state helper not reproduced");
            List<String> b=call(OBSERVED,prior,prior,false);
            req(b.get(0).contains(OBSERVED),"baseline literal user input missing");
            req(!b.get(0).contains("Mensaje anterior del usuario (referencia):"),"baseline unexpectedly grounded");
            List<String> bare=call(BARE,normal,normal,false);
            System.out.println("LUNA_SOCIAL_BASELINE_HELPER_FABRICATES_USER_STATE_AND_SCREENSHOT_FORM_MISSED actual_bare_fabrication="+bare.get(0).contains("Yo estoy bien."));
        }else{
            grounded(call(OBSERVED,prior,prior,true),OBSERVED,OBSERVED_PRIOR);
            grounded(call(BARE,normal,normal,false),BARE,normal[0]);
            ordinary(call(BARE,normal,null,false)); // no current direct receipt, even with recent text
            ordinary(call(BARE,normal,priorOther,false)); // unrelated verified predecessor
            ordinary(call(OBSERVED,prior,null,false)); // prior utterance exists but isn't verified
            ordinary(call(BARE,null,null,false));
            req(!LunaContext.shortSocialTurn(BARE,false).contains("Yo estoy bien."),"old helper still invents state");
            req(!LunaContext.shortSocialContinuation("Cita literalmente: Yo bien,y tú?"),"explicit task hijacked");
            System.out.println("LUNA_SOCIAL_HOST_VERIFIED_PRIOR_LITERAL_RETRY_AND_UNQUALIFIED_CONTROLS_PASS");
        }
    }
}
