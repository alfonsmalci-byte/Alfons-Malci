package org.luna.autonoma;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;
import org.json.JSONTokener;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.Proxy;
import java.net.SocketTimeoutException;
import java.net.URL;
import java.nio.ByteBuffer;
import java.nio.charset.CodingErrorAction;
import java.nio.charset.StandardCharsets;
import java.util.Locale;
import java.util.concurrent.Semaphore;
import java.util.concurrent.TimeUnit;
import java.util.regex.Pattern;
import javax.net.ssl.HttpsURLConnection;

/**
 * No hidden cloud fallback. Call on the worker only after per-request approval
 * to send precisely this text to OpenRouter, and account policy verification.
 */
final class HybridProviders {
    static final String OPENROUTER_FREE = "openrouter-free";
    private static final String MODEL = "openrouter/free";
    private static final String KEY_ENDPOINT = "https://openrouter.ai/api/v1/key";
    private static final String ENDPOINT = "https://openrouter.ai/api/v1/chat/completions";
    private static final Pattern KEY = Pattern.compile("sk-or-[A-Za-z0-9_-]{16,190}");
    private static final int MAX_REQUEST_CHARS = 2400;
    private static final int MAX_REPLY_CHARS = 4096;
    private static final int MAX_BODY_BYTES = 131_072;
    private static final Semaphore SLOT = new Semaphore(1);

    interface ConnectionFactory {
        HttpsURLConnection open(URL url) throws IOException;
    }

    private HybridProviders() {}

    static boolean isSupported(String id) { return OPENROUTER_FREE.equals(id); }

    /** Check only the current key. This sends no prompt and cannot enable inference. */
    static void checkKeyEligibility(String key) throws IOException {
        if (key == null || !KEY.matcher(key).matches()) throw new IOException("Clave OpenRouter no válida.");
        if (!SLOT.tryAcquire()) throw new IOException("Ya hay una comprobación en curso.");
        try { confirmKey(exchange(url -> (HttpsURLConnection) url.openConnection(Proxy.NO_PROXY), KEY_ENDPOINT, key, null)); }
        finally { SLOT.release(); }
    }

    /**
     * @param verifiedFreeAccount true only if billing policy was independently checked:
     *   no enforced paid plugins, presets or BYOK. This is not a user checkbox substitute.
     * @param prompt approved current message only; never merge SQLite memory or attachments
     */
    static String respond(String id, String key, String prompt, boolean verifiedFreeAccount) throws IOException {
        return respond(id, key, prompt, verifiedFreeAccount,
                url -> (HttpsURLConnection) url.openConnection(Proxy.NO_PROXY));
    }

    static String respond(String id, String key, String prompt, boolean verifiedFreeAccount,
                          ConnectionFactory factory) throws IOException {
        if (!isSupported(id)) throw new IOException("Proveedor no disponible con coste cero verificado.");
        if (!verifiedFreeAccount) throw new IOException("Falta verificar la política gratuita de la cuenta.");
        if (key == null || !KEY.matcher(key).matches()) throw new IOException("Clave OpenRouter no válida.");
        if (prompt == null || prompt.length() > MAX_REQUEST_CHARS || prompt.trim().isEmpty()) {
            throw new IOException("Envía texto de 1 a 2400 caracteres.");
        }
        byte[] body = requestBody(prompt);
        if (!SLOT.tryAcquire()) throw new IOException("Ya hay una consulta externa en curso.");
        try {
            // A fresh read-only key check precedes every remote prompt. A missing,
            // exhausted paid, unbounded, BYOK-unscoped or management key is rejected.
            confirmKey(exchange(factory, KEY_ENDPOINT, key, null));
            return parseReply(exchange(factory, ENDPOINT, key, body));
        } finally {
            SLOT.release();
        }
    }

    private static String exchange(ConnectionFactory factory, String endpoint,
                                   String key, byte[] body) throws IOException {
        HttpsURLConnection conn = null;
        long deadline = System.nanoTime() + TimeUnit.SECONDS.toNanos(25);
        try {
            conn = factory.open(new URL(endpoint));
            conn.setInstanceFollowRedirects(false);
            conn.setUseCaches(false);
            conn.setConnectTimeout(8_000);
            conn.setReadTimeout(8_000);
            conn.setRequestMethod(body == null ? "GET" : "POST");
            conn.setRequestProperty("Authorization", "Bearer " + key);
            conn.setRequestProperty("Accept", "application/json");
            conn.setRequestProperty("Accept-Encoding", "identity");
            if (body != null) {
                conn.setDoOutput(true);
                conn.setFixedLengthStreamingMode(body.length);
                conn.setRequestProperty("Content-Type", "application/json; charset=utf-8");
                try (OutputStream out = conn.getOutputStream()) { out.write(body); }
            }
            int status = conn.getResponseCode();
            if (status != HttpURLConnection.HTTP_OK) throw httpError(status);
            String type = conn.getContentType();
            if (type == null || !"application/json".equals(type.split(";", 2)[0].trim().toLowerCase(Locale.ROOT))) {
                throw new IOException("Respuesta externa con un formato no reconocido.");
            }
            String encoding = conn.getContentEncoding();
            if (encoding != null && !"identity".equalsIgnoreCase(encoding)) {
                throw new IOException("Codificación externa inesperada.");
            }
            if (conn.getContentLengthLong() > MAX_BODY_BYTES) {
                throw new IOException("Respuesta externa demasiado grande.");
            }
            try (InputStream input = conn.getInputStream()) {
                return readBounded(input, deadline);
            }
        } catch (SocketTimeoutException ex) {
            throw new IOException("Tiempo agotado. No se repitió la consulta.");
        } finally {
            if (conn != null) conn.disconnect();
        }
    }

    private static JSONObject parseObject(String body) throws JSONException, IOException {
        JSONTokener tokener = new JSONTokener(body);
        Object result = tokener.nextValue();
        if (!(result instanceof JSONObject) || tokener.nextClean() != 0) {
            throw new IOException("Respuesta externa inesperada.");
        }
        return (JSONObject) result;
    }

    private static boolean integerZero(Object value) {
        return (value instanceof Integer || value instanceof Long)
                && ((Number) value).longValue() == 0;
    }

    static void confirmKey(String body) throws IOException {
        try {
            JSONObject data = parseObject(body).getJSONObject("data");
            if (!Boolean.TRUE.equals(data.get("is_free_tier"))
                    || !Boolean.FALSE.equals(data.get("is_management_key"))
                    || Boolean.TRUE.equals(data.opt("is_provisioning_key"))
                    || !Boolean.TRUE.equals(data.get("include_byok_in_limit"))
                    || !integerZero(data.get("limit"))
                    || !integerZero(data.get("limit_remaining"))
                    || !integerZero(data.get("byok_usage"))) {
                throw new IOException("Esta clave no declara el límite gratuito estricto. No se envió el mensaje.");
            }
        } catch (JSONException ex) {
            throw new IOException("No se pudo verificar el límite de la clave. No se envió el mensaje.");
        }
    }

    static byte[] requestBody(String prompt) throws IOException {
        try {
            JSONObject prices = new JSONObject().put("prompt", 0).put("completion", 0).put("request", 0);
            JSONObject provider = new JSONObject().put("max_price", prices).put("zdr", true)
                    .put("data_collection", "deny").put("allow_fallbacks", false);
            JSONArray plugins = new JSONArray();
            for (String id : new String[]{"web", "file-parser", "response-healing", "pareto-router", "fusion"}) {
                plugins.put(new JSONObject().put("id", id).put("enabled", false));
            }
            return new JSONObject().put("model", MODEL).put("provider", provider)
                    .put("messages", new JSONArray().put(new JSONObject().put("role", "user").put("content", prompt)))
                    .put("plugins", plugins).put("tools", new JSONArray()).put("tool_choice", "none")
                    .put("max_completion_tokens", 384).put("stream", false)
                    .put("usage", new JSONObject().put("include", true)).toString().getBytes(StandardCharsets.UTF_8);
        } catch (JSONException ex) {
            throw new IOException("No se pudo preparar la consulta externa.");
        }
    }

    private static IOException httpError(int status) {
        if (status == 401 || status == 403) return new IOException("Acceso OpenRouter rechazado.");
        if (status == 402) return new IOException("La consulta no se autorizó sin pago. No se repitió.");
        if (status == 429) return new IOException("Cuota gratuita agotada o limitada temporalmente. No se repitió.");
        if (status >= 300 && status < 400) return new IOException("Redirección externa bloqueada.");
        return new IOException("No hay una respuesta gratuita disponible. No se repitió.");
    }

    private static String readBounded(InputStream input, long deadline) throws IOException {
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        byte[] buffer = new byte[4096];
        for (;;) {
            if (System.nanoTime() - deadline >= 0) throw new SocketTimeoutException();
            int len = input.read(buffer);
            if (len < 0) break;
            if (len == 0 || out.size() + len > MAX_BODY_BYTES) {
                throw new IOException("Respuesta externa demasiado grande o incompleta.");
            }
            out.write(buffer, 0, len);
        }
        if (System.nanoTime() - deadline >= 0) throw new SocketTimeoutException();
        return StandardCharsets.UTF_8.newDecoder().onMalformedInput(CodingErrorAction.REPORT)
                .onUnmappableCharacter(CodingErrorAction.REPORT)
                .decode(ByteBuffer.wrap(out.toByteArray())).toString();
    }

    static String parseReply(String body) throws IOException {
        try {
            JSONObject document = parseObject(body);
            if (document.has("error")) throw new IOException("No hay una respuesta gratuita disponible.");
            Object model = document.get("model");
            if (!(model instanceof String) || (!MODEL.equals(model) && !((String) model).endsWith(":free"))) {
                throw new IOException("El modelo devuelto no está identificado como gratuito.");
            }
            Object cost = document.getJSONObject("usage").get("cost");
            // OpenRouter documents integral 0 for free responses. Reject decimal exponents
            // and approximate floating point zeros rather than accepting underflow.
            if (!integerZero(cost)) {
                throw new IOException("OpenRouter no informó un coste cero verificable.");
            }
            JSONArray choices = document.getJSONArray("choices");
            if (choices.length() != 1) throw new IOException("Respuesta externa inesperada.");
            JSONObject first = choices.getJSONObject(0);
            String finish = first.getString("finish_reason");
            if (!"stop".equals(finish) && !"length".equals(finish)) {
                throw new IOException("La respuesta no es una salida de texto.");
            }
            JSONObject message = first.getJSONObject("message");
            if (!"assistant".equals(message.get("role")) || !message.isNull("tool_calls")) {
                throw new IOException("La respuesta no es una salida de texto.");
            }
            Object content = message.get("content");
            if (!(content instanceof String)) throw new IOException("La respuesta no es una salida de texto.");
            String reply = ((String) content).trim();
            if (reply.isEmpty() || reply.length() > MAX_REPLY_CHARS) {
                throw new IOException("Respuesta externa vacía o demasiado larga.");
            }
            return reply;
        } catch (JSONException ex) {
            throw new IOException("Respuesta externa incompleta o no verificable.");
        }
    }
}
