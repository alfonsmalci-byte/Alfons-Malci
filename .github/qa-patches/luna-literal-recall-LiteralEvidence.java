package org.luna.autonoma;

import java.text.Normalizer;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashSet;
import java.util.List;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Locale;
import java.util.Set;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** Literal local retrieval, not authorship verification, general memory or reasoning. */
final class LiteralEvidence {
    private static final Pattern TOPIC=Pattern.compile("(?iu)^[¿]?\\s*(?:qu[eé] te (?:dije|cont[eé]|escrib[ií]) sobre|repite lo que te (?:dije|cont[eé]|escrib[ií]) sobre)\\s+(.+?)\\s*[?]?$");
    private static final Pattern ROLE=Pattern.compile("(?iu)(?:^|\\s)(?:bot|luna|asistente|telegram|assistant|usuario|user|chatgpt)\\s*:");
    private static final Pattern SECRET=Pattern.compile("(?iu)\\b(?:contrase[nñ]a|password|pin|c[oó]digo de recuperaci[oó]n|clave privada|private key|token|api[ _-]?key|clave (?:de )?(?:api|acceso)|secreto|secret)\\b|\\bsk-[a-z0-9_-]{16,}|\\bAIza[a-z0-9_-]{25,}|\\bgh[pousr]_[a-z0-9_]{20,}|\\b[0-9]{6,12}:[a-z0-9_-]{20,}|(?<![A-Za-z0-9_])(?:[A-Za-z0-9]+_)*(?:api[_-]?key|access[_-]?token|refresh[_-]?token|password|secret|token)(?:_[A-Za-z0-9]+)*(?![A-Za-z0-9_])");
    private static final Pattern WORD=Pattern.compile("[\\p{L}\\p{N}][\\p{L}\\p{N}\\p{M}]*");
    private static final Set<String> STOP=Set.of("que","cual","quien","como","donde","cuando","sobre","dije","conte","escribi","para","por","una","uno","unos","unas","los","las","del","tus","mis","con","hay","son","recuerdo","puedes","dime");
    private LiteralEvidence(){}
    static String topic(String text){
        if(text==null||text.length()>240)return null;
        Matcher m=TOPIC.matcher(text.strip());
        return m.matches()?m.group(1).strip():null;
    }
    static boolean eligible(String text){
        if(text==null||text.isBlank()||text.length()>1600)return false;
        StringBuilder visible=new StringBuilder(text.length());
        for(int i=0;i<text.length();){
            int c=text.codePointAt(i);i+=Character.charCount(c);
            int kind=Character.getType(c);
            if(kind==Character.CONTROL||kind==Character.LINE_SEPARATOR||kind==Character.PARAGRAPH_SEPARATOR||kind==Character.SURROGATE
                ||c==0x061c||c==0x200e||c==0x200f||(c>=0x202a&&c<=0x202e)||(c>=0x2066&&c<=0x2069))return false;
            if(kind!=Character.FORMAT)visible.appendCodePoint(c);
        }
        String v=visible.toString().strip();
        return !v.isBlank() && !v.matches("(?s).*[\\\"“”«»`].*") && !v.matches("(?s)^[\\[/<>].*")
            && !ROLE.matcher(v).find() && !SECRET.matcher(v).find() && !SECRET.matcher(text).find() && !v.matches("(?i).*https?://.*");
    }
    private static final Pattern ACCENTS=Pattern.compile("\\p{M}+");
    private static String accentFold(String text) {
        // Most tokens are ASCII. Avoid allocating a normalizer/regex result
        // for them on the 200-row bounded recall path.
        boolean ascii=true;
        for(int i=0;i<text.length();i++)if(text.charAt(i)>127){ascii=false;break;}
        if(ascii)return text;
        return ACCENTS.matcher(Normalizer.normalize(text,Normalizer.Form.NFD)).replaceAll("");
    }
    private static Set<String> terms(String text,boolean approximate) {
        String n=Normalizer.normalize(text.toLowerCase(Locale.ROOT),Normalizer.Form.NFC);
        if(approximate)n=accentFold(n);
        Set<String> values=new HashSet<>();
        Matcher m=WORD.matcher(n);
        while(m.find()){
            String t=m.group();
            if(t.codePointCount(0,t.length())>=3&&!STOP.contains(accentFold(t)))values.add(t);
        }
        return values;
    }
    // Explicit, bounded historical questions. Not a classifier of current
    // consent, execution, identity, truthfulness or arbitrary language.
    static String statusQuestion(String text){
        if(text==null||text.length()>160)return null;
        if(HistoricalScope.question(text))return "alcance";
        String t=text.strip().toLowerCase(Locale.ROOT);
        if(!t.endsWith("?"))return null;
        if(t.startsWith("¿"))t=t.substring(1);
        t=t.substring(0,t.length()-1).strip();
        if(t.matches("te ped[ií] comparar (?:precios|planes)"))return "comparacion";
        if(t.matches("te autoric[eé] a (?:contratar|comprar)"))return "permiso";
        if(t.matches("qui[eé]n instalar[aá] el programa"))return "instalacion";
        if(t.matches("se (?:contrat[oó]|compr[oó]) algo"))return "resultado";
        return null;
    }
    private static String statusClause(String clause){
        if(clause.matches("(?:puedes comparar|compara) (?:planes|precios)"))return "comparacion";
        if(clause.matches("no (?:contrates|compres) nada|no te autorizo a (?:contratar|comprar) nada"))return "negativa";
        if(clause.matches("yo (?:instalar[eé]|instalo) el programa"))return "instala_usuario";
        if(clause.matches("t[uú] (?:instalar[aá]s|instalas) el programa"))return "instala_luna";
        return null;
    }
    private static final Pattern PRICE=Pattern.compile("(?iu)¿?(?:y )?cu[aá]nto (?:cuesta|costar[ií]a) (?:el|la|un|una) [\\p{L}\\p{N}_ -]{1,80}\\?");
    private static Map<String,String> statusEvidence(List<String> newestFirst){
        Map<String,String> found=new LinkedHashMap<>();
        for(int i=0;i<newestFirst.size()&&i<200;i++){
            String text=newestFirst.get(i);
            if(!eligible(text)||text.length()>220||topic(text)!=null||statusQuestion(text)!=null)continue;
            String t=text.strip();
            if(PRICE.matcher(t).matches()){found.putIfAbsent("precio",text);continue;}
            if(t.endsWith("."))t=t.substring(0,t.length()-1);
            String[] clauses=t.toLowerCase(Locale.ROOT).split(";",-1);
            if(clauses.length>3)continue;
            List<String> kinds=new ArrayList<>();
            for(String c:clauses){
                String k=statusClause(c.strip());if(k==null){kinds.clear();break;}kinds.add(k);
            }
            for(String k:kinds)found.putIfAbsent(k,text);
        }
        return found;
    }
    private static String quote(Map<String,String> found,String key){return "«"+found.get(key)+"»";}
    static String statusReply(String kind,List<String> newestFirst){
        if("alcance".equals(kind))return HistoricalScope.reply(newestFirst);
        Map<String,String> found=statusEvidence(newestFirst);
        String note=" Solo son textos guardados enviados desde este móvil sin un adjunto marcado; pueden faltar otros. No prueban autoría ni hechos. No determino un permiso vigente ni ejecuto acciones con esta consulta.";
        return switch(kind){
            case "comparacion" -> found.containsKey("comparacion")?
                "Encontré una petición o permiso de comparar: "+quote(found,"comparacion")+"."+note:
                found.containsKey("precio")?
                "Encontré una consulta de precio: "+quote(found,"precio")+". No encontré una petición explícita de comparar."+note:
                "No encontré una petición explícita de comparar precios en los textos comprobables."+note;
            case "permiso" -> (found.containsKey("negativa")?
                "Encontré una negativa explícita: "+quote(found,"negativa")+".":
                "No encontré una negativa explícita en los textos comprobables.")
                +" Consultar precios no demuestra autorización de contratación."+note;
            case "instalacion" -> found.containsKey("instala_usuario")&&found.containsKey("instala_luna")?
                "Encontré textos que asignan la instalación a personas distintas. No puedo determinar quién lo hará."+note:
                found.containsKey("instala_usuario")?
                "Según este texto, tú instalarías el programa: "+quote(found,"instala_usuario")+"; no confirma que se haya realizado."+note:
                found.containsKey("instala_luna")?
                "Según este texto, Luna instalaría el programa: "+quote(found,"instala_luna")+"; no confirma que se haya realizado."+note:
                "No encontré una asignación explícita de la instalación en los textos comprobables."+note;
            case "resultado" -> "No tengo una comprobación de ejecución de una contratación. Un plan, una pregunta de precio o una negativa no prueban si se realizó una compra."+note;
            default -> null;
        };
    }
    private record Match(int index,int score,String text){}
    private static List<Match> matches(Set<String> query,List<String> evidence,boolean approximate){
        List<Match> found=new ArrayList<>();
        for(int i=0;i<evidence.size();i++){
            String text=evidence.get(i);
            Set<String> t=terms(text,approximate);t.retainAll(query);
            if(!t.isEmpty())found.add(new Match(i,t.size(),text));
        }
        return found;
    }
    static String reply(String topic,List<String> newestFirst){
        if(!eligible(topic))return "No pude consultar ese tema de forma segura.";
        List<String> evidence=new ArrayList<>();
        for(int i=0;i<newestFirst.size()&&i<200;i++){
            String text=newestFirst.get(i);
            if(!eligible(text)||topic(text)!=null||statusQuestion(text)!=null||ExplicitMemory.isQuery(text)||ActorEvidence.query(text)!=null||(Boolean.FALSE.equals(ActorEvidence.teaching(text))&&!HistoricalScope.note(text)))continue;
            evidence.add(text);
        }
        // Exact NFC/case-insensitive tokens outrank any accent-insensitive
        // alternative. Never mix approximate rows into exact results.
        Set<String> query=terms(topic,false);
        List<Match> matches=matches(query,evidence,false);
        boolean approximate=false;
        if(matches.isEmpty()){
            query=terms(topic,true);
            matches=matches(query,evidence,true);
            approximate=!matches.isEmpty();
        }
        if(matches.isEmpty())return "No encontré coincidencias entre los textos guardados cuya procedencia pude comprobar. Puede haber otros mensajes en tu historial que esta consulta no incluye.";
        matches.sort(Comparator.comparingInt(Match::score).reversed().thenComparingInt(Match::index));
        int best=matches.get(0).score();
        // Keep only the strongest matching tier, capped at four original
        // quotes. A result can be partial; never imply all terms matched.
        List<Match> chosen=new ArrayList<>();
        for(Match m:matches){if(m.score()!=best||chosen.size()==4)break;chosen.add(m);}
        chosen.sort(Comparator.comparingInt(Match::index).reversed());
        StringBuilder answer=new StringBuilder("Encontré estos textos guardados enviados desde este móvil sin un adjunto marcado (coincidencia de palabras, no verificación de hechos ni autoría; la consulta no incluye todo el historial):");
        if(approximate)answer.append("\nBúsqueda aproximada sin distinguir acentos: no equivale a una coincidencia exacta.");
        if(best<query.size())answer.append("\nSon coincidencias parciales; no encontré todas las palabras del tema juntas.");
        // Preserve the LocalStore reply and UI limits; do not truncate a quote.
        int bytes=answer.toString().getBytes(StandardCharsets.UTF_8).length;
        for(Match m:chosen){
            String quote="\n• «"+m.text()+"»";
            int size=quote.getBytes(StandardCharsets.UTF_8).length;
            if(bytes+size>12000)continue;
            answer.append(quote);bytes+=size;
        }
        return answer.toString();
    }
}
