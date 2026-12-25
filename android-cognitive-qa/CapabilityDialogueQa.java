package org.luna.autonoma;
public final class CapabilityDialogueQa {
    private static void has(String s,String part){if(s==null||!s.contains(part))throw new AssertionError(part+" / "+s);}
    private static void none(String s){if(s!=null)throw new AssertionError("unexpected "+s);}
    public static void main(String[] args){
        String first="Explica en dos frases la diferencia entre leer texto de una foto y reconocer qué objeto sale.";
        String object="y si la foto tiene un reloj sin numeros cual usarias",text="y para leer la hora impresa en numeros",last="y si no esta disponible, que me dirias";
        has(CapabilityDialogue.reply(first,null),"OCR extrae");
        has(CapabilityDialogue.reply(first,null),"esta app no tiene comprobada");
        has(CapabilityDialogue.reply(object,first),"detección de objetos");
        has(CapabilityDialogue.reply(object,first),"No he analizado una foto");
        has(CapabilityDialogue.reply(last,object),"describirme sus rasgos");
        has(CapabilityDialogue.reply(text,first),"Usaría OCR");
        has(CapabilityDialogue.reply(last,text),"Puedes escribirlos");
        String analog="y si quiero leer la hora de las agujas del reloj cual usarias";
        has(CapabilityDialogue.reply(analog,first),"no tiene una comprobación");
        has(CapabilityDialogue.reply(last,analog),"no podré comprobar");
        none(CapabilityDialogue.reply(last,"Mi hermano hizo la lista."));
        none(CapabilityDialogue.reply(text,"Cuál es mi nombre?"));
        none(CapabilityDialogue.intent("Analiza la foto y dime que objeto sale"));
        none(CapabilityDialogue.intent("Instala OCR para leer la foto"));
        none(CapabilityDialogue.reply("Cual usarias para leer el texto o detectar un objeto?",first));
        System.out.println("LUNA_CAPABILITY_DIALOGUE_JAVA_PASS");
    }
}
