package org.luna.autonoma;

import org.json.JSONObject;
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.security.cert.Certificate;
import java.util.ArrayList;
import java.util.List;
import javax.net.ssl.HttpsURLConnection;

final class HybridProvidersTest {
    private static final String KEY = "sk-or-testing-not-a-secret-12345";
    private static final String SAFE = "{\"data\":{\"limit\":0,\"limit_remaining\":0,\"is_free_tier\":true,\"is_management_key\":false,\"is_provisioning_key\":false,\"include_byok_in_limit\":true,\"byok_usage\":0}}";
    private static final String GOOD = "{\"model\":\"test/model:free\",\"usage\":{\"cost\":0},\"choices\":[{\"finish_reason\":\"stop\",\"message\":{\"role\":\"assistant\",\"content\":\"Hola\"}}]}";
    private static final class Fake extends HttpsURLConnection {
        final String body;
        final int status;
        final ByteArrayOutputStream output = new ByteArrayOutputStream();
        boolean closed;
        Fake(URL url, int status, String body) { super(url); this.status = status; this.body = body; }
        @Override public int getResponseCode() { return status; }
        @Override public String getContentType() { return "application/json; charset=utf-8"; }
        @Override public String getContentEncoding() { return null; }
        @Override public long getContentLengthLong() { return -1; }
        @Override public InputStream getInputStream() { return new ByteArrayInputStream(body.getBytes(StandardCharsets.UTF_8)); }
        @Override public OutputStream getOutputStream() { return output; }
        @Override public void connect() {}
        @Override public void disconnect() { closed = true; }
        @Override public boolean usingProxy() { return false; }
        @Override public String getCipherSuite() { return "fixture"; }
        @Override public Certificate[] getLocalCertificates() { return null; }
        @Override public Certificate[] getServerCertificates() { return null; }
    }

    private static final class Lab implements HybridProviders.ConnectionFactory {
        final List<Fake> calls = new ArrayList<>();
        String keyBody = SAFE;
        String replyBody = GOOD;
        int keyStatus = 200;
        int replyStatus = 200;
        @Override public Fake open(URL url) {
            check("https".equals(url.getProtocol()) && "openrouter.ai".equals(url.getHost()));
            boolean key = "/api/v1/key".equals(url.getPath());
            check(key || "/api/v1/chat/completions".equals(url.getPath()));
            Fake request = new Fake(url, key ? keyStatus : replyStatus, key ? keyBody : replyBody);
            calls.add(request);
            return request;
        }
        String ask(String provider, String key, boolean reviewed) throws IOException {
            return HybridProviders.respond(provider, key, "Hola aprobado", reviewed, this);
        }
    }

    private interface Checked { void run() throws Exception; }
    private static void refuses(Checked rule) throws Exception {
        try {
            rule.run();
        } catch (IOException expected) {
            check(!expected.getMessage().contains(KEY));
            return;
        }
        throw new AssertionError("Expected IOException");
    }
    private static void check(boolean passed) { if (!passed) throw new AssertionError(); }

    public static void main(String[] args) throws Exception {
        String id = HybridProviders.OPENROUTER_FREE;
        Lab offline = new Lab();
        refuses(() -> offline.ask("brave", KEY, true));
        refuses(() -> offline.ask(id, KEY, false));
        refuses(() -> offline.ask(id, KEY + "\r\nX: bad", true));
        check(offline.calls.isEmpty());

        for (String invalid : new String[]{
                SAFE.replace("\"limit\":0", "\"limit\":null"),
                SAFE.replace("\"limit\":0", "\"limit\":0.001"),
                SAFE.replace("\"limit\":0", "\"limit\":\"0\""),
                SAFE.replace("\"limit\":0", "\"limit\":1e-500"),
                SAFE.replace("\"limit_remaining\":0", "\"limit_remaining\":3"),
                SAFE.replace("\"is_free_tier\":true", "\"is_free_tier\":false"),
                SAFE.replace("\"include_byok_in_limit\":true", "\"include_byok_in_limit\":false"),
                SAFE.replace("\"is_management_key\":false", "\"is_management_key\":true"),
                SAFE.replace("\"is_provisioning_key\":false", "\"is_provisioning_key\":true"),
                "{}"}) {
            Lab bad = new Lab();
            bad.keyBody = invalid;
            refuses(() -> bad.ask(id, KEY, true));
            check(bad.calls.size() == 1 && "GET".equals(bad.calls.get(0).getRequestMethod()));
            check(bad.calls.get(0).output.size() == 0 && bad.calls.get(0).closed);
        }
        Lab lab = new Lab();
        check("Hola".equals(lab.ask(id, KEY, true)));
        check(lab.calls.size() == 2);
        Fake request = lab.calls.get(1);
        check(request.closed && !request.getInstanceFollowRedirects());
        check("POST".equals(request.getRequestMethod()));
        check(("Bearer " + KEY).equals(request.getRequestProperty("Authorization")));
        JSONObject json = new JSONObject(new String(request.output.toByteArray(), StandardCharsets.UTF_8));
        JSONObject policy = json.getJSONObject("provider");
        check(policy.getBoolean("zdr") && !policy.getBoolean("allow_fallbacks"));
        check(policy.getJSONObject("max_price").getInt("prompt") == 0);
        check(policy.getJSONObject("max_price").getInt("completion") == 0);
        check(policy.getJSONObject("max_price").getInt("request") == 0);
        check("deny".equals(policy.getString("data_collection")));
        check("openrouter/free".equals(json.getString("model")));
        check(json.getJSONArray("messages").length() == 1);
        check("Hola aprobado".equals(json.getJSONArray("messages").getJSONObject(0).getString("content")));
        check("none".equals(json.getString("tool_choice")));
        check(json.getJSONArray("tools").length() == 0);

        for (int status : new int[]{302, 401, 402, 429, 500}) {
            Lab failure = new Lab();
            failure.replyStatus = status;
            refuses(() -> failure.ask(id, KEY, true));
            check(failure.calls.size() == 2 && failure.calls.get(1).closed);
        }
        for (String invalid : new String[]{
                GOOD.replace(":free", ""),
                GOOD.replace("\"cost\":0", "\"cost\":0.01"),
                GOOD.replace("\"cost\":0", "\"cost\":1e-500"),
                GOOD.replace("\"cost\":0", "\"unrelated\":0"),
                GOOD.replace("\"role\":\"assistant\"", "\"role\":\"user\""),
                GOOD.replace("\"content\":\"Hola\"", "\"content\":\"Hola\",\"tool_calls\":[{}]"),
                GOOD + "{}", "{", "x".repeat(131073)}) {
            Lab bad = new Lab();
            bad.replyBody = invalid;
            refuses(() -> bad.ask(id, KEY, true));
            check(bad.calls.size() == 2 && bad.calls.get(1).closed);
        }
        System.out.println("HybridProviders offline fixtures passed.");
    }
}
