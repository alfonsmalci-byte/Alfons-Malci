package org.luna.autonoma;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import javax.net.ssl.HttpsURLConnection;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.URI;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;

/** Explicit public search only. Never has an account, reads the vault or sees the conversation. */
final class TavilySearch {
    static final int QUERY_LIMIT=240;
    private static final int MAX_BYTES=256*1024, MAX_RESULTS=3;
    private static final URI ENDPOINT=URI.create("https://api.tavily.com/search");

    record Result(String title,String url,String snippet) {}
    static final class Unavailable extends IOException {
        private static final long serialVersionUID=1L;
        Unavailable(String message){super(message);}
    }

    static String preview(String text) {
        if(text==null)throw new IllegalArgumentException("Escribe qué quieres buscar.");
        String query=text.strip();
        if(query.isEmpty()||query.length()>QUERY_LIMIT||
            query.codePoints().anyMatch(c->Character.isISOControl(c)||Character.getType(c)==Character.FORMAT||
                Character.getType(c)==Character.SURROGATE||Character.getType(c)==Character.LINE_SEPARATOR||
                Character.getType(c)==Character.PARAGRAPH_SEPARATOR))
            throw new IllegalArgumentException("Escribe una consulta de una línea, de hasta 240 caracteres.");
        return query;
    }

    static JSONObject body(String confirmed) throws JSONException {
        if(!preview(confirmed).equals(confirmed))throw new IllegalArgumentException("Confirma el texto exacto.");
        return new JSONObject().put("query",confirmed).put("search_depth","basic")
            .put("max_results",MAX_RESULTS).put("include_answer",false).put("include_raw_content",false)
            .put("auto_parameters",false);
    }

    static List<Result> search(String confirmed) throws IOException, JSONException {
        byte[] request=body(confirmed).toString().getBytes(StandardCharsets.UTF_8);
        HttpsURLConnection c=(HttpsURLConnection)ENDPOINT.toURL().openConnection();
        c.setInstanceFollowRedirects(false);
        c.setRequestMethod("POST");
        c.setAllowUserInteraction(false);
        c.setConnectTimeout(6000);
        c.setReadTimeout(10000);
        c.setUseCaches(false);
        c.setRequestProperty("Content-Type","application/json");
        c.setRequestProperty("Accept","application/json");
        c.setRequestProperty("X-Tavily-Access-Mode","keyless");
        c.setDoOutput(true);
        c.setFixedLengthStreamingMode(request.length);
        try {
            try(OutputStream out=c.getOutputStream()){out.write(request);}
            int status=c.getResponseCode();
            if(status==429||status==432||status==433)
                throw new Unavailable("La cuota gratuita de búsqueda se agotó. Luna no cambiará a un servicio de pago.");
            if(status!=200)throw new Unavailable("Búsqueda no disponible (HTTP "+status+").");
            try(InputStream in=c.getInputStream()){return parse(readBounded(in));}
        } finally { c.disconnect(); }
    }

    private static String readBounded(InputStream in) throws IOException {
        ByteArrayOutputStream out=new ByteArrayOutputStream();
        byte[] buffer=new byte[4096];
        int n;
        while((n=in.read(buffer))!=-1) {
            if(out.size()+n>MAX_BYTES)throw new Unavailable("La respuesta de búsqueda es demasiado grande.");
            out.write(buffer,0,n);
        }
        return out.toString(StandardCharsets.UTF_8.name());
    }

    static List<Result> parse(String json) throws JSONException, IOException {
        JSONObject root=new JSONObject(json);
        if(root.has("error")&&!root.isNull("error"))
            throw new Unavailable("La búsqueda gratuita no devolvió resultados. No se usará una cuenta.");
        JSONArray list=root.getJSONArray("results");
        List<Result> results=new ArrayList<>();
        for(int i=0;i<Math.min(list.length(),20)&&results.size()<MAX_RESULTS;i++){
            JSONObject row=list.optJSONObject(i);
            if(row==null)continue;
            String url=publicLink(text(row,"url"));
            if(url==null)continue;
            String title=visible(text(row,"title"),140);
            if(title.isEmpty())title="Resultado web";
            results.add(new Result(title,url,visible(text(row,"content"),420)));
        }
        return List.copyOf(results);
    }

    private static String text(JSONObject row,String field) {
        return row.opt(field) instanceof String value?value:"";
    }

    private static String publicLink(String raw) {
        if(raw.length()>1000||raw.isBlank()||raw.codePoints().anyMatch(c->c<=32||c>=127))return null;
        try {
            URI u=URI.create(raw);
            String h=u.getHost();
            if(!"https".equalsIgnoreCase(u.getScheme())||h==null||!h.contains(".")||
                u.getRawUserInfo()!=null||(u.getPort()!=-1&&u.getPort()!=443)||
                h.endsWith(".")||h.equalsIgnoreCase("localhost")||h.toLowerCase(java.util.Locale.ROOT).endsWith(".local")||
                Character.isDigit(h.charAt(h.lastIndexOf('.')+1)))return null;
            return raw;
        } catch(IllegalArgumentException ex){return null;}
    }

    private static String visible(String text,int limit) {
        StringBuilder out=new StringBuilder();
        text.codePoints().limit(limit).forEach(c->{
            if(Character.isISOControl(c)||Character.getType(c)==Character.FORMAT||
                Character.getType(c)==Character.LINE_SEPARATOR||Character.getType(c)==Character.PARAGRAPH_SEPARATOR)
                out.append(' ');
            else out.appendCodePoint(c);
        });
        return out.toString().strip();
    }
}
