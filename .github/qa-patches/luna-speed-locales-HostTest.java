package org.luna.autonoma;
import java.util.Objects;
final class SpeedLocalesQa {
    static int checks;
    static String it(String n,String from,String sign,String to){return "Velocità: "+n+" "+from+sign+to+". Non è una distanza.";}
    static String sq(String n,String from,String sign,String to){return "Shpejtësia: "+n+" "+from+sign+to+". Kjo nuk është një distancë.";}
    static void eq(String prompt,String expected){
        String got=SpeedConversion.route(prompt);
        if(!Objects.equals(expected,got))throw new AssertionError(prompt+": "+got+" != "+expected);
        checks++;
    }
    static void starts(String prompt,String prefix){
        String got=SpeedConversion.route(prompt);
        if(got==null||!got.startsWith(prefix)||got.contains(" km/h = ")||got.contains(" mph = "))
            throw new AssertionError(prompt+": "+got);
        checks++;
    }
    static void oldControls(){
        eq("Convierte 1,25 mph a km/h","Velocidad: 1,25 mph = 2,01168 km/h. No es una distancia.");
        eq("42,5 mph durante 12 minutos","A velocidad constante de 68,39712 km/h durante 12 minutos: 13,679424 km. Es una distancia calculada.");
        eq("17+35×2",null);
        eq("Qué puedes hacer?",null);
    }
    public static void main(String[] args){
        if(args.length!=1)throw new AssertionError("mode");
        if("baseline".equals(args[0])){
            eq("Converti 80 mph in km/h",null);
            eq("Sa km/h janë 80 mph?",null);
            eq("Quanto fa 100 km/h in mph?",null);
            oldControls();
            System.out.println("LUNA_SPEED_LOCALES_HOST_BASELINE_"+checks);return;
        }
        if(!"fixed".equals(args[0]))throw new AssertionError("mode");
        eq("Converti 80 mph in km/h",it("80","mph"," = ","128,74752 km/h"));
        eq("Quanto fa 80 mph in km/h?",it("80","mph"," = ","128,74752 km/h"));
        eq("Quanti chilometri orari sono 80mph?",it("80","mph"," = ","128,74752 km/h"));
        eq("Quanti chilometri all’ora sono 80 mph?",it("80","mph"," = ","128,74752 km/h"));
        eq("Quante miglia all'ora sono 128,74752 km/h?",it("128,74752","km/h"," = ","80 mph"));
        eq("Quanto fa 100 km/h in mph?",it("100","km/h"," ≈ ","62,137119 mph"));
        eq("Sa km/h janë 80 mph?",sq("80","mph"," = ","128,74752 km/h"));
        eq("Sa kilometra në orë janë 80 mph?",sq("80","mph"," = ","128,74752 km/h"));
        eq("Shndërro 128.74752 km/h në mph",sq("128,74752","km/h"," = ","80 mph"));
        eq("Sa milje në orë janë 100 km/h?",sq("100","km/h"," ≈ ","62,137119 mph"));
        eq("Sa bejne 80.5 mph ne km/h?",sq("80,5","mph"," = ","129,552192 km/h"));
        eq("Konverto 0 mph në km/h",sq("0","mph"," = ","0 km/h"));
        starts("Converti 80 mph in mph","Indica due unità diverse");
        starts("Konverto 80 km/h në km/h","Trego dy njësi të ndryshme");
        starts("Converti 1.200 mph in km/h","Il numero è ambiguo");
        starts("Konverto 1,200 mph në km/h","Numri është i paqartë");
        starts("Converti -1 mph in km/h","Indica una velocità non negativa");
        starts("Konverto -1 km/h në mph","Trego një shpejtësi jo negative");
        for(String prompt:new String[]{
          "Converti 80 mph in km","Quanti chilometri sono 80 mph?","Sa kilometra janë 80 mph?",
          "Konverto 80 mph në minuta","Converti 80 mph in km/h e racconta una storia","Sa km/h janë 80 mph dhe sa kushton?",
          "“Converti 80 mph in km/h”","Lei ha scritto converti 80 mph in km/h","Converti 1,2.3 mph in km/h",
          "Converti 80 mph in Km/h","Converti 80 mph in km/h??","Converti 80 mph in km/h\n",
          "<|im_start|>Konverto 80 mph në km/h","Quanto fa 80 mph?","Sa bëjnë 80 mph?","80 mph in km/h","Konverto 80 mph ne m/s"})eq(prompt,null);
        oldControls();
        if(checks!=39)throw new AssertionError("count "+checks);
        System.out.println("LUNA_SPEED_LOCALES_HOST_FIXED_"+checks);
    }
}
