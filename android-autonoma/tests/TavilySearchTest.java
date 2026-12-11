package org.luna.autonoma;

import org.json.JSONArray;
import org.json.JSONObject;
import java.util.Set;

public final class TavilySearchTest {
    private static void ok(boolean value){if(!value)throw new AssertionError();}
    private static JSONObject row(String url,String title,String content) throws Exception {
        return new JSONObject().put("url",url).put("title",title).put("content",content);
    }
    private static void rejects(String text) {
        try{TavilySearch.preview(text);throw new AssertionError();}
        catch(IllegalArgumentException expected){}
    }
    public static void main(String[] args) throws Exception {
        String exact=TavilySearch.preview("  recursos públicos de Albania  ");
        JSONObject body=TavilySearch.body(exact);
        ok(body.keySet().equals(Set.of("query","search_depth","max_results",
            "include_answer","include_raw_content","auto_parameters")));
        ok(body.getString("query").equals("recursos públicos de Albania")&&
            body.getString("search_depth").equals("basic")&&!body.getBoolean("auto_parameters")&&
            !body.getBoolean("include_answer")&&!body.getBoolean("include_raw_content")&&body.getInt("max_results")==3);
        rejects("a\nb"); rejects("a\u202Eb"); rejects("a\u2028b"); rejects("a".repeat(241)); rejects(" ");
        try{TavilySearch.body(" no confirmado ");throw new AssertionError();}
        catch(IllegalArgumentException expected){}
        JSONArray fixtures=new JSONArray();
        fixtures.put(row("javascript:alert(1)","bad","bad"));
        fixtures.put(row("https://127.0.0.1/","bad","bad"));
        fixtures.put(row("https://user@www.w3.org/","bad","bad"));
        fixtures.put(row("https://www.w3.org./","bad","bad"));
        fixtures.put(row("https://www.w3.org:1234/","bad","bad"));
        fixtures.put(row("https://www.w3.org/TR/WCAG22","W3C\u202E recommendation","fuente ".repeat(100)));
        fixtures.put(row("https://www.w3.org/2","","Resumen"));
        fixtures.put(row("https://www.w3.org/3","Tercero","Resumen"));
        fixtures.put(row("https://www.w3.org/4","Cuarto","Resumen descartado"));
        var results=TavilySearch.parse(new JSONObject().put("results",fixtures).toString());
        ok(results.size()==3&&results.get(0).url().equals("https://www.w3.org/TR/WCAG22")&&
            !results.get(0).title().contains("\u202E")&&results.get(0).snippet().length()<=420&&
            results.get(1).title().equals("Resultado web")&&results.get(2).title().equals("Tercero"));
        try {
            TavilySearch.parse("{\"error\":{\"message\":\"Try a paid account now.\"}}");
            throw new AssertionError();
        } catch(TavilySearch.Unavailable ex){ok(!ex.getMessage().contains("paid account"));}
        ok(TavilySearch.parse("{\"results\":[]}").isEmpty());
        if(args.length==1&&args[0].equals("--live")){
            var actual=TavilySearch.search(TavilySearch.preview("W3C WCAG 2.2 W3C Recommendation accessibility"));
            ok(actual.stream().anyMatch(x->x.url().contains("w3.org")));
            System.out.printf("TAVILY_KEYLESS_LIVE: %d resultados; fuente W3C encontrada.%n",actual.size());
        }
        System.out.println("TavilySearchTest: exact confirmed payload, no account fields, safe bounded display and blocked error envelope.");
    }
}
