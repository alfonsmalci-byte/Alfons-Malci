package org.luna.client;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.MalformedURLException;
import java.net.Proxy;
import java.net.URL;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;

final class LunaConnection {
    private LunaConnection() {}

    private static boolean isLoopback(URL target) {
        return "127.0.0.1".equals(target.getHost()) || "localhost".equalsIgnoreCase(target.getHost());
    }

    static URL endpoint(String base, boolean health) throws MalformedURLException {
        URL origin = new URL(base);
        if (origin.getHost().isEmpty() || origin.getUserInfo() != null || origin.getQuery() != null ||
                origin.getRef() != null ||
                !("https".equals(origin.getProtocol()) ||
                        ("http".equals(origin.getProtocol()) && isLoopback(origin)))) {
            throw new MalformedURLException("Configuración de conexión no válida");
        }
        return new URL(base + (health ? "/health" : "/chat"));
    }

    static HttpURLConnection open(URL target) throws IOException {
        return (HttpURLConnection) (isLoopback(target)
                ? target.openConnection(Proxy.NO_PROXY) : target.openConnection());
    }

    static String readResponse(InputStream input) throws IOException {
        ByteArrayOutputStream buffer = new ByteArrayOutputStream();
        try (InputStream stream = input) {
            byte[] chunk = new byte[4096];
            int count;
            while ((count = stream.read(chunk)) != -1) {
                if (buffer.size() + count > 1_048_576) throw new IOException("Respuesta demasiado grande");
                buffer.write(chunk, 0, count);
            }
        }
        return StandardCharsets.UTF_8.newDecoder().decode(ByteBuffer.wrap(buffer.toByteArray())).toString();
    }
}
