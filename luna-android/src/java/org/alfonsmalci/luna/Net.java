package org.alfonsmalci.luna;

import android.text.Html;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URI;
import java.nio.charset.StandardCharsets;
import org.json.JSONArray;
import org.json.JSONObject;

final class Net {
    static final int RESPONSE_LIMIT = 1024 * 1024;
    static final String[] TYPES = {"REST", "OpenAPI", "MCP", "Groq", "Gemini", "Cerebras",
        "OpenRouter", "Hugging Face", "Tavily", "Brave", "GitHub", "Google Drive", "Gmail",
        "Supabase", "Oracle", "Render", "Railway", "Replit"};
    static final String[] URLS = {"", "", "", "https://api.groq.com/openai/v1/chat/completions",
        "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-lite:generateContent",
        "https://api.cerebras.ai/v1/chat/completions", "https://openrouter.ai/api/v1/chat/completions",
        "https://router.huggingface.co/v1/chat/completions", "https://api.tavily.com/search",
        "https://api.search.brave.com/res/v1/web/search", "https://api.github.com/user",
        "https://www.googleapis.com/drive/v3/files?pageSize=10",
        "https://gmail.googleapis.com/gmail/v1/users/me/messages?maxResults=10",
        "", "", "https://api.render.com/v1/services?limit=10",
        "https://backboard.railway.com/graphql/v2", ""};

    static URI address(String value) {
        URI uri = URI.create(value);
        if (!"https".equalsIgnoreCase(uri.getScheme()) || uri.getHost() == null ||
            uri.getUserInfo() != null || uri.getFragment() != null) {
            throw new IllegalArgumentException("Introduce una URL HTTPS válida, sin credenciales ni fragmentos.");
        }
        return uri;
    }

    static HttpURLConnection open(String url) throws IOException {
        HttpURLConnection connection = (HttpURLConnection) address(url).toURL().openConnection();
        connection.setInstanceFollowRedirects(false);
        connection.setConnectTimeout(15000);
        connection.setReadTimeout(30000);
        connection.setRequestProperty("User-Agent", "LunaAndroid/0.1");
        return connection;
    }

    static String read(InputStream input, int limit) throws IOException {
        if (input == null) throw new IOException("No se pudo abrir el archivo.");
        try (InputStream source = input; ByteArrayOutputStream output = new ByteArrayOutputStream()) {
            byte[] buffer = new byte[8192];
            while (output.size() < limit) {
                int count = source.read(buffer, 0, Math.min(buffer.length, limit - output.size()));
                if (count < 0) return output.toString(StandardCharsets.UTF_8.name());
                output.write(buffer, 0, count);
            }
            if (source.read() != -1) throw new IOException("El contenido supera el límite de lectura.");
            return output.toString(StandardCharsets.UTF_8.name());
        }
    }

    record Response(String body, String session) {}

    static Response request(String url, String method, String header, String secret, String body,
                            String session, boolean mcp) throws Exception {
        HttpURLConnection connection = open(url);
        try {
            connection.setRequestMethod(method);
            connection.setRequestProperty("Accept", mcp ? "application/json, text/event-stream" : "*/*");
            if (mcp) connection.setRequestProperty("MCP-Protocol-Version", "2025-03-26");
            if (!session.isEmpty()) connection.setRequestProperty("Mcp-Session-Id", session);
            if (!secret.isEmpty()) connection.setRequestProperty(header, secret);
            if (body != null) {
                byte[] bytes = body.getBytes(StandardCharsets.UTF_8);
                connection.setDoOutput(true);
                connection.setRequestProperty("Content-Type", "application/json");
                connection.setFixedLengthStreamingMode(bytes.length);
                try (var output = connection.getOutputStream()) { output.write(bytes); }
            }
            int code = connection.getResponseCode();
            if (code < 200 || code >= 300) throw new IOException("El destino respondió HTTP " + code);
            String contentType = connection.getContentType();
            String returnedSession = connection.getHeaderField("Mcp-Session-Id");
            if (returnedSession == null) returnedSession = session;
            if (mcp && contentType != null && contentType.startsWith("text/event-stream")) {
                try (var input = new java.io.BufferedInputStream(connection.getInputStream())) {
                    ByteArrayOutputStream line = new ByteArrayOutputStream();
                    StringBuilder event = new StringBuilder();
                    for (int length = 0, value; length < RESPONSE_LIMIT && (value = input.read()) != -1; length++) {
                        if (value != '\n') {
                            line.write(value);
                            continue;
                        }
                        String text = line.toString(StandardCharsets.UTF_8.name()).stripTrailing();
                        line.reset();
                        if (text.startsWith("data:")) event.append(text.substring(5).stripLeading()).append('\n');
                        if (text.isEmpty() && event.length() > 0) {
                            JSONObject message = new JSONObject(event.toString());
                            if (message.has("result") || message.has("error")) return new Response(event.toString(), returnedSession);
                            event.setLength(0);
                        }
                    }
                    throw new IOException("El servidor MCP no devolvió una respuesta JSON-RPC.");
                }
            }
            return new Response(code == 204 || code == 202 ? "" : read(connection.getInputStream(), RESPONSE_LIMIT), returnedSession);
        } finally { connection.disconnect(); }
    }

    static java.util.LinkedHashSet<String> links(String text) {
        java.util.LinkedHashSet<String> links = new java.util.LinkedHashSet<>();
        var matcher = java.util.regex.Pattern.compile("https://[^\\s<>\"]{1,1000}").matcher(text);
        while (links.size() < 12 && matcher.find()) {
            String candidate = matcher.group().replaceFirst("[.,;)]*$", "");
            try { links.add(address(candidate).toString()); }
            catch (IllegalArgumentException ignored) {
                // A URL detected in plain text may have invalid syntax.
            }
        }
        return links;
    }

    private record Page(String body, URI url) {}

    private static Page fetchPage(String url) throws Exception {
        URI location = address(url);
        for (int attempt = 0; attempt < 5; attempt++) {
            HttpURLConnection connection = open(location.toString());
            try {
                int status = connection.getResponseCode();
                if (status >= 200 && status < 300) return new Page(read(connection.getInputStream(), RESPONSE_LIMIT), location);
                String redirect = connection.getHeaderField("Location");
                if (status < 300 || status >= 400 || redirect == null) throw new IOException("El destino respondió HTTP " + status);
                URI next = address(location.resolve(redirect).toString());
                int port = location.getPort() < 0 ? 443 : location.getPort();
                int nextPort = next.getPort() < 0 ? 443 : next.getPort();
                if (!next.getHost().equalsIgnoreCase(location.getHost()) || nextPort != port) {
                    throw new IOException("La página redirige a otro destino. Abre esa URL desde Luna: " + next);
                }
                location = next;
            } finally { connection.disconnect(); }
        }
        throw new IOException("La página tiene demasiadas redirecciones.");
    }

    static String page(String url) throws Exception {
        Page page = fetchPage(url);
        String body = page.body();
        if (body.stripLeading().startsWith("<")) {
            android.text.Spanned html = Html.fromHtml(body.replaceAll("(?is)<(script|style)\\b[^>]*>.*?</\\1\\s*>", ""),
                Html.FROM_HTML_MODE_COMPACT);
            StringBuilder links = new StringBuilder();
            java.util.LinkedHashSet<String> seen = new java.util.LinkedHashSet<>();
            for (var link : html.getSpans(0, html.length(), android.text.style.URLSpan.class)) {
                if (seen.size() >= 12) break;
                try {
                    String target = address(page.url().resolve(link.getURL()).toString()).toString();
                    if (seen.add(target)) links.append('\n').append(target);
                } catch (IllegalArgumentException ignored) {
                    // Ignore non-HTTPS navigation.
                }
            }
            body = Store.shorten(html.toString().strip(), 12000);
            if (!seen.isEmpty()) body += "\n\nEnlaces" + links;
        }
        return Store.shorten(body.strip(), 16000);
    }

    static String wikipedia(String query) throws Exception {
        String url = "https://es.wikipedia.org/w/api.php?action=query&list=search&format=json&srlimit=5&srsearch="
            + java.net.URLEncoder.encode(query, "UTF-8");
        JSONObject response = new JSONObject(request(url, "GET", "", "", null, "", false).body());
        JSONArray pages = response.getJSONObject("query").getJSONArray("search");
        if (pages.length() == 0) return "Wikipedia no encontró resultados.";
        StringBuilder text = new StringBuilder();
        for (int i = 0; i < pages.length(); i++) {
            JSONObject page = pages.getJSONObject(i);
            text.append(page.getString("title")).append('\n')
                .append(Html.fromHtml(page.getString("snippet"), Html.FROM_HTML_MODE_COMPACT)).append('\n')
                .append("https://es.wikipedia.org/?curid=").append(page.getLong("pageid")).append("\n\n");
        }
        return text.toString().strip();
    }

    static JSONObject rpc(int id, String method, JSONObject params) throws Exception {
        JSONObject request = new JSONObject().put("jsonrpc", "2.0").put("method", method);
        if (id > 0) request.put("id", id);
        return params == null ? request : request.put("params", params);
    }

    static JSONObject result(String response) throws Exception {
        JSONObject data = new JSONObject(response);
        if (data.has("error")) throw new IOException("El servidor MCP devolvió un error.");
        return data.getJSONObject("result");
    }

    static JSONObject mcp(JSONObject integration, String tool, JSONObject arguments) throws Exception {
        String url = integration.getString("url");
        String header = integration.getString("header");
        String secret = integration.getString("secret");
        JSONObject info = new JSONObject().put("name", "LunaAndroid").put("version", "0.1.0");
        JSONObject params = new JSONObject().put("protocolVersion", "2025-03-26")
            .put("capabilities", new JSONObject()).put("clientInfo", info);
        Response initialized = request(url, "POST", header, secret, rpc(1, "initialize", params).toString(), "", true);
        if (!"2025-03-26".equals(result(initialized.body()).optString("protocolVersion"))) {
            throw new IOException("El servidor requiere otra versión de MCP.");
        }
        String session = initialized.session();
        request(url, "POST", header, secret, rpc(0, "notifications/initialized", null).toString(), session, true);
        JSONObject requestParams = tool == null ? null : new JSONObject().put("name", tool).put("arguments", arguments);
        return result(request(url, "POST", header, secret,
            rpc(2, tool == null ? "tools/list" : "tools/call", requestParams).toString(), session, true).body());
    }
}
