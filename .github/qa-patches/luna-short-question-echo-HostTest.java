package org.luna.autonoma;
import java.io.IOException;
import java.util.List;
import java.util.concurrent.atomic.AtomicInteger;
import java.lang.reflect.Method;
final class ShortEchoQa {
    static final String[] Q={"Que tal te va?","Come funziona una bussola?","Si funksionon një busull?"};
    static final String[] E={"Que tal te va!","Come funziona una bussola?","Si funksionon një busull."};
    static final String[] A={"Estoy lista para conversar contigo.","Indica il nord magnetico.","Tregon drejtimin e veriut magnetik."};
    static int checks;
    static void req(boolean v,String label){if(!v)throw new AssertionError(label);}
    static LunaBrain.Answerer forbidden(){return prompt->{throw new AssertionError("provider not allowed");};}
    static void testOne(String q,String echo,String valid,boolean fixed)throws Exception{
        AtomicInteger n=new AtomicInteger();
        var result=LunaBrain.answer(q,List.of(),p->{
            int call=n.incrementAndGet();
            req(p.contains(q),"literal question preserved");
            if(call==2)req(p.contains("sin copiar el enunciado"),"corrective retry instruction");
            return call==1?echo:valid;
        },forbidden());
        req(result.route==LunaBrain.Route.LOCAL&&result.text.equals(fixed?valid:echo)&&n.get()==(fixed?2:1),"actual router echo contrast "+q+" "+result.text+" "+n.get());checks++;
    }
    static void validFirst(String q,String a)throws Exception {
        AtomicInteger n=new AtomicInteger();
        var r=LunaBrain.answer(q,List.of(),p->{n.incrementAndGet();return a;},forbidden());
        req(n.get()==1&&r.route==LunaBrain.Route.LOCAL&&r.text.equals(a),"valid first answer unchanged: "+q);checks++;
    }
    static boolean scope(String q,String a)throws Exception {
        Method m=LunaBrain.class.getDeclaredMethod("copiesShortQuestion",String.class,String.class);
        m.setAccessible(true);return (Boolean)m.invoke(null,q,a);
    }
    public static void main(String[] args)throws Exception{
        req(args.length==1,"mode");
        boolean fixed=args[0].equals("fixed");
        req(fixed||args[0].equals("baseline"),"mode");
        for(int i=0;i<Q.length;i++)testOne(Q[i],E[i],A[i],fixed);
        if(!fixed){System.out.println("LUNA_SHORT_ECHO_HOST_BASELINE_ACTUAL_3");return;}
        testOne("¿Qué función tiene una brújula?","QUÉ FUNCIÓN TIENE UNA BRÚJULA!","Ayuda a orientarse respecto al norte.",true);
        AtomicInteger n=new AtomicInteger();
        try{
            LunaBrain.answer("Dónde está la estación central?",List.of(),p->{n.incrementAndGet();return "Dónde está la estación central!";},forbidden());
            throw new AssertionError("double echo accepted");
        }catch(IOException expected){
            req(n.get()==2&&expected.getMessage().contains("copió tu solicitud")&&expected.getMessage().contains("borrador"),"double echo retained no fallback");checks++;
        }
        try{
            LunaBrain.answer("Qué función tiene una brújula?",List.of(),null,p->"Qué función tiene una brújula!");
            throw new AssertionError("external echo accepted");
        }catch(IOException expected){req(expected.getMessage().contains("externo"),"existing authorized external guard callback only");checks++;}
        validFirst("Qué es un faro?","Un faro emite luz para orientar embarcaciones.");
        validFirst("Repite literalmente esta pregunta: ¿Qué tal te va?","¿Qué tal te va?");
        validFirst("Cómo se dice «buen viaje» en italiano?","Buon viaggio.");
        validFirst("Que tal te va?","Estoy lista para conversar contigo.");
        for(String[] pair:new String[][]{
            {"¿Qué función tiene una brújula?","Qué función tiene una brújula!"},
            {"¿Qué tal te va?","¡QUÉ TAL TE VA!"},
            {"Come funziona una bussola?","Come  funziona una bussola."},
            {"Si funksionon një busull?","Si funksionon një busull"},
            {"What does a compass show?","What does a compass show!"}}){
            req(scope(pair[0],pair[1]),"eligible exact question "+pair[0]);checks++;
        }
        for(String[] pair:new String[][]{
            {"Que tal te va","Que tal te va!"},
            {"¿Qué tal te va?","Que tal te va!"},
            {"¿Qué tal te va?","Qué tal te va hoy?"},
            {"¿Qué tal te va?","Todo bien. Qué tal te va!"},
            {"«Qué tal te va?»","Qué tal te va!"},
            {"Qué tal, te va?","Qué tal, te va!"},
            {"Qué tal te va? Cómo estás?","Qué tal te va? Cómo estás?"},
            {"Qué tal te va?\n","Qué tal te va!"},
            {"Qué tal te va?","Qué tal te va!\n"},
            {"Cómo se dice buen viaje en italiano?","Cómo se dice buen viaje en italiano?"},
            {"Qué frase debo copiar?","Qué frase debo copiar!"},
            {"Come posso tradurre questa frase?","Come posso tradurre questa frase!"},
            {"Cila fjalë duhet të përsëris?","Cila fjalë duhet të përsëris!"},
            {"How do I repeat this phrase?","How do I repeat this phrase!"},
            {"Describe una brújula.","Describe una brújula."},
            {"Qué es un faro?","Qué es un faro en la costa?"}
        }){
            // Preserve a difference in accents/internal punctuation, quotes,
            // compound/control or legitimate literal/meta scope.
            req(!scope(pair[0],pair[1]),"out of strict scope "+pair[0]+" / "+pair[1]);checks++;
        }
        System.out.println("LUNA_SHORT_ECHO_HOST_FIXED_CHECKS "+checks);
    }
}
