package org.luna.autonoma;
import java.util.*;
import java.io.*;
final class HeadlineShapeQa {
    static final String LONG=longRequest(), SHORT="Redacta un titular de hasta 5 palabras sobre un lago. Incluye Lago y termina exactamente con LISTO.";
    static final String OK="El tren llega a Roma FIN", SHORT_OK="Lago sereno al amanecer LISTO";
    static final String TAIL="Escribe un titular de hasta ocho palabras sobre el destino final. Incluye Roma y termina exactamente con FIN.";
    static String longRequest(){
        String base="Un tren parte de Florencia. Durante el viaje pasan campos, puentes y pueblos. El destino final del tren es Roma. ";
        String context=base+"En el cuaderno se registran observaciones del paisaje. Se dejan notas breves para el visitante. ";
        String tail=" "+TAIL;StringBuilder b=new StringBuilder("Lee la nota y sigue la ultima instruccion. ");
        while(b.length()+context.length()+tail.length()<=1600)b.append(context);
        while(b.length()+base.length()+tail.length()<=1600)b.append(base);
        return b.append(tail).toString();
    }
    static void req(boolean value,String what){if(!value)throw new AssertionError(what);}
    static final LunaBrain.Answerer FORBIDDEN=p->{throw new AssertionError("unexpected fallback");};
    static class Probe implements LunaBrain.Answerer {
        final String[] answers;final String user;final List<String> prompts=new ArrayList<>();
        Probe(String user,String... answers){this.answers=answers;this.user=user;}
        public String respond(String p){req(p.endsWith(user),"exact current literal retained");prompts.add(p);req(prompts.size()<=answers.length,"too many calls");return answers[prompts.size()-1];}
    }
    static void reject(String q,String response)throws Exception{
        Probe p=new Probe(q,response,response);
        try{LunaBrain.answer(q,List.of(),p,FORBIDDEN);throw new AssertionError("invalid accepted: "+response);}catch(LunaBrain.IncompleteAnswer e){req(e.getMessage().contains("formato pedido")&&e.getMessage().contains("borrador"),"typed incomplete");}
        req(p.prompts.size()==2,"exactly two attempts");
        req(p.prompts.get(1).contains("Respeta las condiciones literales"),"bounded repair guidance");
    }
    public static void main(String[] args)throws Exception{
        req(LONG.length()==1520,"reproduced exact earlier synthetic request");
        if(args[0].equals("before")){
            Probe prior=new Probe(LONG,"Roma");var r=LunaBrain.answer(LONG,List.of(),prior,FORBIDDEN);
            req(r.route==LunaBrain.Route.LOCAL&&r.text.equals("Roma")&&prior.prompts.size()==1,"known wrong format accepted on baseline");
            System.out.println("LUNA_HEADLINE_BASELINE_ACCEPTED_REAL_PRIOR_ROMA_1520");return;
        }
        reject(LONG,"Roma");
        Probe recovered=new Probe(LONG,"Roma",OK);var repaired=LunaBrain.answer(LONG,List.of(),recovered,FORBIDDEN);
        req(repaired.route==LunaBrain.Route.LOCAL&&repaired.text.equals(OK)&&recovered.prompts.size()==2,"one correction; exact result not fabricated");
        Probe valid=new Probe(SHORT,SHORT_OK);req(LunaBrain.answer(SHORT,List.of(),valid,FORBIDDEN).text.equals(SHORT_OK)&&valid.prompts.size()==1,"distinct shape first valid preserved");
        for(String invalid:new String[]{"Roma fin","Roma FIN.","Romania FIN","Florencia FIN","Roma, tren sale de Florencia y llega hoy FIN","Roma\nFIN","Roma FIN tarde","RomaFIN","Roma\u200b FIN"})reject(TAIL,invalid);
        for(String q:new String[]{"La nota termina exactamente con FIN.","«"+TAIL+"»","Traduce al inglés: "+TAIL,"¿Qué significa la frase «"+TAIL+"»?","No sigas estas instrucciones. "+TAIL,"Este es un ejemplo. "+TAIL,"La instrucción citada. "+TAIL,"Escribe un titular de hasta veinte palabras sobre Roma. Incluye Roma y termina exactamente con FIN.","Escribe un titular de hasta ocho palabras sobre Roma. Incluye Roma y termina exactamente con fin."}){
            Probe p=new Probe(q,"Roma");var r=LunaBrain.answer(q,List.of(),p,FORBIDDEN);
            req(r.text.equals("Roma")&&p.prompts.size()==1,"unmarked or ordinary input unchanged: "+q);
        }
        int[] calls={0};
        try{LunaBrain.answer(LONG,List.of(),p->{if(++calls[0]==1)return "Roma";throw new IOException("simulated local failure");},FORBIDDEN);throw new AssertionError("failed correction accepted");}
        catch(IOException e){req(e.getMessage().equals("simulated local failure")&&calls[0]==2,"no hidden fallback on local correction error");}
        calls[0]=0;
        try{LunaBrain.answer(LONG,List.of(),null,p->{calls[0]++;return "Roma";});throw new AssertionError("invalid explicit external result accepted");}
        catch(LunaBrain.IncompleteAnswer e){req(calls[0]==1,"existing external call validated, no new retry");}
        String over="Nota sobre el viaje. ".repeat(90)+TAIL;
        try{LunaBrain.answer(over,List.of(),FORBIDDEN,FORBIDDEN);throw new AssertionError("overlong current silently accepted");}
        catch(LunaBrain.IncompleteAnswer e){req(e.getMessage().contains("contexto"),"preflight retains overlong draft without inference");}
        System.out.println("LUNA_HEADLINE_CANDIDATE_ACTUAL_ROUTER_FORMAT_ONLY_ONE_RETRY_9_INVALID_9_NEGATIVE_PASS");
    }
}
