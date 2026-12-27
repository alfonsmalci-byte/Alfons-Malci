package org.luna.autonoma;

import java.text.Normalizer;
import java.util.HashMap;
import java.util.Locale;
import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** Finite offline lookup, not a model or a live source. Wikidata CC0; GeoNames CC BY 4.0 corroboration.
 * Revision-specific source records and SHA-256s: .github/qa-patches/luna-offline-capitals-snapshot.json.
 * Wikidata licensing: https://www.wikidata.org/wiki/Wikidata:Licensing
 * GeoNames: https://www.geonames.org/ ; https://download.geonames.org/export/dump/readme.txt
 * Data cutoff 2026-12-27. Albanian grammatical genitives and explicit accent-free input aliases
 * are local parser curation; answer spellings are the exact sourced labels, not transliterations.
 * Countries without exactly one eligible current P36 claim were not added.
 */
final class OfflineCapitals {
    static final String STATUS = "Consulta local · Wikidata + GeoNames · corte 2026-12-27";
    private static final String CUTOFF="2026-12-27";
    private static final String ARG="([\\p{IsLatin}\\p{M}][\\p{IsLatin}\\p{M}\\h-]{0,80})";
    private static final Pattern ES=Pattern.compile("(?iu)^(?:(responde\\h+(?:solo|s[oó]lo|solamente)\\h+con\\h+el\\h+nombre\\h+de\\h+la\\h+ciudad:)\\h*)?¿?\\h*(cu[aá]l\\h+es\\h+la\\h+capital|cu[aá]les\\h+son\\h+las\\h+capitales|dime\\h+la\\h+capital)\\h+(de(?:l\\h+pa[ií]s|\\h+la)?)\\h+"+ARG+"\\h*\\??$");
    private static final Pattern IT=Pattern.compile("(?iu)^(?:(rispondi\\h+(?:solo|soltanto)\\h+con\\h+il\\h+nome\\h+della\\h+citt[aà]:)\\h*)?(qual\\h+[eè]\\h+la\\h+capitale|quali\\h+sono\\h+le\\h+capitali|dimmi\\h+la\\h+capitale)\\h+(di\\h+|del\\h+paese\\h+|del\\h+|della\\h+|dell['’]\\h*)"+ARG+"\\h*\\??$");
    private static final Pattern SQ=Pattern.compile("(?iu)^(?:(p[eë]rgjigju\\h+vet[eë]m\\h+me\\h+emrin\\h+e\\h+qytetit:)\\h*)?(cili\\h+[eë]sht[eë]\\h+kryeqyteti|cilat\\h+jan[eë]\\h+kryeqytetet)\\h+(i\\h+shtetit|e\\h+shtetit|i|e)\\h+"+ARG+"\\h*\\??$");
    private static final Pattern[] FORMS={ES,IT,SQ};
    private static final Pattern[] MULTIPLE={
        Pattern.compile("(?iu)\\h+y\\h+"),Pattern.compile("(?iu)\\h+e\\h+"),Pattern.compile("(?iu)\\h+dhe\\h+")};
    private static final String[][] NO_SINGLE={
        {"Congo","Palestina","Israel","Taiwán","Sáhara Occidental","Kosovo","Sudáfrica","Bolivia","Países Bajos","Suiza","Francia","Alemania","Grecia","Portugal","Noruega","Polonia"},
        {"Congo","Palestina","Israele","Taiwan","Sahara Occidentale","Kosovo","Sudafrica","Bolivia","Paesi Bassi","Svizzera","Francia","Germania","Grecia","Portogallo","Norvegia","Polonia"},
        {"Kongos","Palestinës","Izraelit","Tajvanit","Saharasë Perëndimore","Kosovës","Afrikës së Jugut","Bolivisë","Holandës","Zvicrës","Francës","Gjermanisë","Greqisë","Portugalisë","Norvegjisë","Polonisë"}};
    private static final Pattern NOT_GEOGRAPHIC=Pattern.compile("(?iu)^(?:mi|mis|tu|tus|su|sus|una|un|nuestro|nuestra|vuestro|vuestra|mio|mia|tuo|tua|suo|sua|nostro|nostra|questo|questa|quello|quella|empresa|sociedad|riesgo|trabajo|inversión|inversion|negocio|producción|produccion|impresa|azienda|rischio|lavoro|investimento|impresa|capitale|familia|famiglia|biznesit|kompanisë|kompanise|tij|saj|këtij|ketij)(?:\\h|$).*");
    private static final Pattern OTHER_SCOPE=Pattern.compile("(?iu)(?:^|\\h)(?:que|qué|che|q[eë]|seg[uú]n|secondo|sipas|ahora|adesso|tani|actualmente|hoy|oggi|sot|antes|prima|më\\h+parë|me\\h+pare|hist[oó]rica|storica)(?:\\h|$)");
    private static final class Country {
        final String[][] aliases;
        final String[] capitals;
        Country(String[][] aliases,String[] capitals){this.aliases=aliases;this.capitals=capitals;}
    }
    private static final Country[] TABLE={
        // Wikidata Q222 rev 2588589979, P36 q222$10130659-B24B-4A50-B2B1-5E216B3ED30E; Q19689 rev 2583290508. GeoNames AL corroborated.
        new Country(new String[][]{{"Albania"},{"Albania"},{"Shqipërisë"}},new String[]{"Tirana","Tirana","Tirana"}),
        // Wikidata Q38 rev 2588323841, P36 q38$D5EB0888-3275-4B9F-A371-ED66DA7CAAB2; Q220 rev 2588500142. GeoNames IT corroborated.
        new Country(new String[][]{{"Italia"},{"Italia"},{"Italisë"}},new String[]{"Roma","Roma","Romë"}),
        // Wikidata Q29 rev 2587509186, P36 q29$946C671C-6198-4B49-B8E5-A9E616E125BF; Q2807 rev 2588675943. GeoNames ES corroborated.
        new Country(new String[][]{{"España"},{"Spagna"},{"Spanjës"}},new String[]{"Madrid","Madrid","Madridi"}),
        // Wikidata Q218 rev 2587511498, P36 q218$B9CA8F0B-6E15-4F28-9FF6-297D55DC3A93; Q19660 rev 2588695187. GeoNames RO corroborated.
        new Country(new String[][]{{"Rumania"},{"Romania"},{"Rumanisë"}},new String[]{"Bucarest","Bucarest","Bukureshti"}),
        // Wikidata Q40 rev 2589026058, P36 q40$5FCB125A-CAA5-4351-82AD-4ABD595E7A98; Q1741 rev 2588332062. GeoNames AT corroborated.
        new Country(new String[][]{{"Austria"},{"Austria"},{"Austrisë"}},new String[]{"Viena","Vienna","Vjena"}),
        // Wikidata Q33 rev 2588323588, P36 q33$D0472690-0F96-4CD5-9275-01DE9246835A; Q1757 rev 2588572278. GeoNames FI corroborated.
        new Country(new String[][]{{"Finlandia"},{"Finlandia"},{"Finlandës"}},new String[]{"Helsinki","Helsinki","Helsinki"}),
        // Wikidata Q34 rev 2588323636, P36 Q34$29dffe8a-4325-956d-eb86-87b763bfb638; Q1754 rev 2588332092. GeoNames SE corroborated.
        new Country(new String[][]{{"Suecia"},{"Svezia"},{"Suedisë"}},new String[]{"Estocolmo","Stoccolma","Stokholmi"}),
        // Wikidata Q16 rev 2588585159, P36 q16$B77FAC7C-4711-4C6E-8500-37A0F6EB5590; Q1930 rev 2588607649. GeoNames CA corroborated.
        new Country(new String[][]{{"Canadá"},{"Canada"},{"Kanadasë"}},new String[]{"Ottawa","Ottawa","Ottawa"}),
        // Wikidata Q31 rev 2588323502, P36 q31$9B8AB21C-B781-48FC-B5BB-32056C1B7C06; Q239 rev 2583269290. GeoNames BE corroborated.
        new Country(new String[][]{{"Bélgica"},{"Belgio"},{"Belgjikës"}},new String[]{"Bruselas","Bruxelles","Brukseli"}),
        // Wikidata Q224 rev 2588325902, P36 q224$03EB33A0-5668-47BB-A348-9ABAC14DA421; Q1435 rev 2583198888. GeoNames HR corroborated.
        new Country(new String[][]{{"Croacia"},{"Croazia"},{"Kroacisë"}},new String[]{"Zagreb","Zagabria","Zagrebi"}),
        // Wikidata Q215 rev 2589026344, P36 q215$574447C5-B38A-48E4-93E8-A2AC97AD8ABC; Q437 rev 2588666406. GeoNames SI corroborated.
        new Country(new String[][]{{"Eslovenia"},{"Slovenia"},{"Sllovenisë"}},new String[]{"Liubliana","Lubiana","Lubjana"}),
        // Wikidata Q214 rev 2589041678, P36 q214$38C3C689-4016-435B-9D9A-489FD3222A3F; Q1780 rev 2589041608. GeoNames SK corroborated.
        new Country(new String[][]{{"Eslovaquia"},{"Slovacchia"},{"Sllovakisë"}},new String[]{"Bratislava","Bratislava","Bratisllava"}),
        // Wikidata Q213 rev 2588325699, P36 q213$1E56D764-BD62-4E9C-9A9C-BEA65531C905; Q1085 rev 2583198528. GeoNames CZ corroborated.
        new Country(new String[][]{{"República Checa","Chequia"},{"Repubblica Ceca","Cechia"},{"Republikës Çeke","Çekisë"}},new String[]{"Praga","Praga","Praga"}),
        // Wikidata Q35 rev 2588323683, P36 q35$BCF86804-9AC0-46FF-9DF6-6048212BD7C7; Q1748 rev 2588332077. GeoNames DK corroborated.
        new Country(new String[][]{{"Dinamarca"},{"Danimarca"},{"Danimarkës"}},new String[]{"Copenhague","Copenaghen","Kopenhagen"}),
        // Wikidata Q28 rev 2588662644, P36 q28$5F675EBB-D9B0-4107-9576-A81A2A9CA4E6; Q1781 rev 2588332124. GeoNames HU corroborated.
        new Country(new String[][]{{"Hungría"},{"Ungheria"},{"Hungarisë"}},new String[]{"Budapest","Budapest","Budapesti"}),
        // Wikidata Q27 rev 2589026176, P36 q27$C16D1E57-4D91-48E5-9BEB-0084216D7DEA; Q1761 rev 2588500778. GeoNames IE corroborated.
        new Country(new String[][]{{"Irlanda"},{"Irlanda"},{"Republikës së Irlandës","Irlandës"}},new String[]{"Dublín","Dublino","Dublini"}),
    };
    @SuppressWarnings("unchecked")
    private static final Map<String,Country>[] INDEX=new Map[]{new HashMap<>(),new HashMap<>(),new HashMap<>()};
    static {
        for(Country row:TABLE) for(int lang=0;lang<3;lang++) for(String name:row.aliases[lang]){
            put(lang,name,row);put(lang,asciiAlias(name),row);
        }
    }
    private OfflineCapitals(){}
    static int coverage(){return TABLE.length;}
    private static String key(String s){
        return Normalizer.normalize(s,Normalizer.Form.NFC).strip().replaceAll("\\h+"," ").toLowerCase(Locale.ROOT);
    }
    private static String asciiAlias(String s){
        return Normalizer.normalize(s,Normalizer.Form.NFD).replaceAll("\\p{M}+","");
    }
    private static void put(int lang,String name,Country row){
        Country existing=INDEX[lang].putIfAbsent(key(name),row);
        if(existing!=null&&existing!=row)throw new IllegalStateException("Ambiguous curated country alias");
    }
    private static boolean unsupported(int lang,String name){
        String k=key(name);
        for(String n:NO_SINGLE[lang])if(k.equals(key(n))||k.equals(key(asciiAlias(n))))return true;
        return false;
    }
    private static boolean knownGeographic(int lang,String name){
        return INDEX[lang].containsKey(key(name))||unsupported(lang,name);
    }
    private static String missing(int lang){
        switch(lang){
            case 1:return "Non ho una capitale unica verificata per questa richiesta nella tabella locale di "+coverage()+" paesi. Non ho consultato Internet.";
            case 2:return "Nuk kam një kryeqytet të vetëm të verifikuar për këtë pyetje në tabelën lokale me "+coverage()+" vende. Nuk kam kërkuar në internet.";
            default:return "No tengo una capital única verificada para esa consulta en mi tabla local de "+coverage()+" países. No he consultado Internet.";
        }
    }
    private static String answer(int lang,String city,boolean only){
        if(only)return city;
        switch(lang){
            case 1:return city+". Fonte locale: Wikidata e GeoNames, dati del "+CUTOFF+".";
            case 2:return city+". Burimi lokal: Wikidata dhe GeoNames, të dhëna të datës "+CUTOFF+".";
            default:return city+". Fuente local: Wikidata y GeoNames, datos del "+CUTOFF+".";
        }
    }
    static String route(String user){
        if(user==null||user.length()>240||user.indexOf('\n')>=0||user.indexOf('\r')>=0)return null;
        String raw=Normalizer.normalize(user,Normalizer.Form.NFC).strip();
        for(int lang=0;lang<FORMS.length;lang++){
            Matcher match=FORMS[lang].matcher(raw);
            if(!match.matches())continue;
            String name=match.group(4).strip(),k=key(name),head=key(match.group(2)),preposition=key(match.group(3));
            Country row=INDEX[lang].get(k);
            boolean only=match.group(1)!=null;
            boolean plural=head.startsWith("cuáles")||head.startsWith("cuales")||head.startsWith("quali ")||head.startsWith("cilat ");
            if(row!=null)return plural?missing(lang):answer(lang,row.capitals[lang],only);
            // Do not turn a quoted/compound request or an ordinary financial prompt into a geographic lookup.
            if(NOT_GEOGRAPHIC.matcher(k).matches()||OTHER_SCOPE.matcher(k).find())return null;
            if(unsupported(lang,name))return missing(lang);
            String[] parts=MULTIPLE[lang].split(name,-1);
            if(parts.length>1){
                if(parts.length>4)return null;
                for(String part:parts)if(!knownGeographic(lang,part))return null;
                return missing(lang); // no partial answer for a multi-country request
            }
            boolean countryMarker=preposition.contains("país")||preposition.contains("pais")
                ||preposition.contains("paese")||preposition.contains("shtetit");
            // Syntactically explicit country marker, Albanian "kryeqyteti" (capital city),
            // or a short standalone strict geographic question: admit no factual guess.
            if(countryMarker||lang==2||(k.split(" ").length<=3))
                return missing(lang);
            return null;
        }
        return null;
    }
}
