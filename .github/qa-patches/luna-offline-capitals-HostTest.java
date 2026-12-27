package org.luna.autonoma;
import java.util.Objects;
public final class OfflineCapitalsTest {
    static int checks=0;
    static void eq(String prompt,String expected){
        String got=OfflineCapitals.route(prompt);
        if(!Objects.equals(got,expected))throw new AssertionError(prompt+": "+got+" != "+expected);
        checks++;
    }
    static void missing(String prompt,String prefix){
        String got=OfflineCapitals.route(prompt);
        if(got==null||!got.startsWith(prefix)||!got.contains("16"))throw new AssertionError(prompt+": "+got);
        checks++;
    }
    public static void main(String[] args){
        if(OfflineCapitals.coverage()!=16)throw new AssertionError("finite coverage");
        eq("Responde solo con el nombre de la ciudad: ¿Cuál es la capital de Albania?","Tirana");
        eq("Rispondi solo con il nome della città: Qual è la capitale di Albania?","Tirana");
        eq("Përgjigju vetëm me emrin e qytetit: Cili është kryeqyteti i Shqipërisë?","Tirana");
        eq("Responde solo con el nombre de la ciudad: ¿Cuál es la capital de Italia?","Roma");
        eq("Rispondi solo con il nome della città: Qual è la capitale di Italia?","Roma");
        eq("Përgjigju vetëm me emrin e qytetit: Cili është kryeqyteti i Italisë?","Romë");
        eq("Responde solo con el nombre de la ciudad: ¿Cuál es la capital de España?","Madrid");
        eq("Rispondi solo con il nome della città: Qual è la capitale di Spagna?","Madrid");
        eq("Përgjigju vetëm me emrin e qytetit: Cili është kryeqyteti i Spanjës?","Madridi");
        eq("Responde solo con el nombre de la ciudad: ¿Cuál es la capital de Rumania?","Bucarest");
        eq("Rispondi solo con il nome della città: Qual è la capitale di Romania?","Bucarest");
        eq("Përgjigju vetëm me emrin e qytetit: Cili është kryeqyteti i Rumanisë?","Bukureshti");
        eq("Responde solo con el nombre de la ciudad: ¿Cuál es la capital de Austria?","Viena");
        eq("Rispondi solo con il nome della città: Qual è la capitale di Austria?","Vienna");
        eq("Përgjigju vetëm me emrin e qytetit: Cili është kryeqyteti i Austrisë?","Vjena");
        eq("Responde solo con el nombre de la ciudad: ¿Cuál es la capital de Finlandia?","Helsinki");
        eq("Rispondi solo con il nome della città: Qual è la capitale di Finlandia?","Helsinki");
        eq("Përgjigju vetëm me emrin e qytetit: Cili është kryeqyteti i Finlandës?","Helsinki");
        eq("Responde solo con el nombre de la ciudad: ¿Cuál es la capital de Suecia?","Estocolmo");
        eq("Rispondi solo con il nome della città: Qual è la capitale di Svezia?","Stoccolma");
        eq("Përgjigju vetëm me emrin e qytetit: Cili është kryeqyteti i Suedisë?","Stokholmi");
        eq("Responde solo con el nombre de la ciudad: ¿Cuál es la capital de Canadá?","Ottawa");
        eq("Rispondi solo con il nome della città: Qual è la capitale di Canada?","Ottawa");
        eq("Përgjigju vetëm me emrin e qytetit: Cili është kryeqyteti i Kanadasë?","Ottawa");
        eq("Responde solo con el nombre de la ciudad: ¿Cuál es la capital de Bélgica?","Bruselas");
        eq("Rispondi solo con il nome della città: Qual è la capitale di Belgio?","Bruxelles");
        eq("Përgjigju vetëm me emrin e qytetit: Cili është kryeqyteti i Belgjikës?","Brukseli");
        eq("Responde solo con el nombre de la ciudad: ¿Cuál es la capital de Croacia?","Zagreb");
        eq("Rispondi solo con il nome della città: Qual è la capitale di Croazia?","Zagabria");
        eq("Përgjigju vetëm me emrin e qytetit: Cili është kryeqyteti i Kroacisë?","Zagrebi");
        eq("Responde solo con el nombre de la ciudad: ¿Cuál es la capital de Eslovenia?","Liubliana");
        eq("Rispondi solo con il nome della città: Qual è la capitale di Slovenia?","Lubiana");
        eq("Përgjigju vetëm me emrin e qytetit: Cili është kryeqyteti i Sllovenisë?","Lubjana");
        eq("Responde solo con el nombre de la ciudad: ¿Cuál es la capital de Eslovaquia?","Bratislava");
        eq("Rispondi solo con il nome della città: Qual è la capitale di Slovacchia?","Bratislava");
        eq("Përgjigju vetëm me emrin e qytetit: Cili është kryeqyteti i Sllovakisë?","Bratisllava");
        eq("Responde solo con el nombre de la ciudad: ¿Cuál es la capital de República Checa?","Praga");
        eq("Rispondi solo con il nome della città: Qual è la capitale di Repubblica Ceca?","Praga");
        eq("Përgjigju vetëm me emrin e qytetit: Cili është kryeqyteti i Republikës Çeke?","Praga");
        eq("Responde solo con el nombre de la ciudad: ¿Cuál es la capital de Dinamarca?","Copenhague");
        eq("Rispondi solo con il nome della città: Qual è la capitale di Danimarca?","Copenaghen");
        eq("Përgjigju vetëm me emrin e qytetit: Cili është kryeqyteti i Danimarkës?","Kopenhagen");
        eq("Responde solo con el nombre de la ciudad: ¿Cuál es la capital de Hungría?","Budapest");
        eq("Rispondi solo con il nome della città: Qual è la capitale di Ungheria?","Budapest");
        eq("Përgjigju vetëm me emrin e qytetit: Cili është kryeqyteti i Hungarisë?","Budapesti");
        eq("Responde solo con el nombre de la ciudad: ¿Cuál es la capital de Irlanda?","Dublín");
        eq("Rispondi solo con il nome della città: Qual è la capitale di Irlanda?","Dublino");
        eq("Përgjigju vetëm me emrin e qytetit: Cili është kryeqyteti i Republikës së Irlandës?","Dublini");
        eq("¿Cuál es la capital de Bélgica?","Bruselas. Fuente local: Wikidata y GeoNames, datos del 2026-12-27.");
        eq("¿Cuál es la capital de Espana?","Madrid. Fuente local: Wikidata y GeoNames, datos del 2026-12-27.");
        eq("Qual è la capitale dell'Italia?","Roma. Fonte locale: Wikidata e GeoNames, dati del 2026-12-27.");
        eq("Qual è la capitale dell’Austria?","Vienna. Fonte locale: Wikidata e GeoNames, dati del 2026-12-27.");
        eq("Cili është kryeqyteti i Italisë?","Romë. Burimi lokal: Wikidata dhe GeoNames, të dhëna të datës 2026-12-27.");
        eq("Përgjigju vetëm me emrin e qytetit: Cili eshte kryeqyteti i Shqiperise?","Tirana");
        missing("¿Cuál es la capital de Congo?","No tengo una capital única verificada");
        missing("¿Cuáles son las capitales de Italia y España?","No tengo una capital única verificada");
        missing("¿Cuál es la capital de Italia y Francia?","No tengo una capital única verificada");
        missing("¿Cuál es la capital del país Atlantis?","No tengo una capital única verificada");
        missing("¿Cuál es la capital de china?","No tengo una capital única verificada");
        missing("¿Cuál es la capital de Roma?","No tengo una capital única verificada");
        missing("Qual è la capitale di Atlantide?","Non ho una capitale unica verificata");
        missing("Quali sono le capitali di Italia e Spagna?","Non ho una capitale unica verificata");
        missing("Cili është kryeqyteti i Kosovës?","Nuk kam një kryeqytet të vetëm");
        missing("Cilat janë kryeqytetet e Shqipërisë dhe Italisë?","Nuk kam një kryeqytet të vetëm");
        for(String q:new String[]{"“¿Cuál es la capital de Italia?”","Repite ¿Cuál es la capital de Italia?",
            "Traduce: ¿Cuál es la capital de Italia?","¿Cuál era la capital de Italia?","¿Cuál es la capital de Italia según la Wikipedia?",
            "¿Cuál es la capital de mi empresa?","¿Cuál es la capital de trabajo?","¿Cuál es la capital de Italia y cuánto vale mi casa?",
            "¿Cuál es la capital de Italia y dime el tiempo?","¿Cuál es la capital de Italia? Y dime una receta","La capital de Italia es Roma.",
            "Ciao, dimmi la capitale della Spagna e raccontami una storia","Qual è la capitale di rischio?",
            "Traduci «Qual è la capitale di Italia?»","Cili ishte kryeqyteti i Shqipërisë?","Cili është kryeqyteti i Shqipërisë dhe çfarë ore është?",
            "Përkthe: Cili është kryeqyteti i Shqipërisë?","Hola, ¿cómo estás?","¿Cuál es la capital de Iтalia?"}){
            // A non-Latin homograph must not map to the real country; no guess.
            eq(q,null);
        }
        System.out.println("LUNA_OFFLINE_CAPITALS_HOST_CHECKS="+checks+" EXACT_SOURCE_LABELS=48");
    }
}
