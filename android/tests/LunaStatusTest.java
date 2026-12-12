package org.luna.client;

public final class LunaStatusTest {
    public static void main(String[] args) throws java.io.IOException {
        String text = "hola 😀, Luna";
        if (LunaStatus.speechChunkEnd(text, 0, 6) != 5 ||
                LunaStatus.speechChunkEnd(text, 5, 2) != 7 ||
                LunaStatus.speechChunkEnd(text, 7, 20) != text.length()) {
            throw new AssertionError("La división de voz debe preservar caracteres Unicode");
        }
        if (!"un borrador texto".equals(LunaStatus.appendDictation("un borrador", "texto")) ||
                !"un borrador texto".equals(LunaStatus.appendDictation("un borrador ", "texto")) ||
                !"😀".equals(LunaStatus.appendDictation("", "😀")) ||
                LunaStatus.appendDictation("a".repeat(6000), "voz") != null) {
            throw new AssertionError("El dictado debe conservar el borrador y su límite Unicode");
        }
        pruebaDocumento();
        pruebaConexionDirecta();
        pruebaCallbacks();
        contiene(LunaStatus.health(401, false, false, null), "rechazó el token");
        contiene(LunaStatus.health(503, false, false, null), "Vincula primero");
        contiene(LunaStatus.health(200, true, false, null), "desactivada");
        contiene(LunaStatus.health(200, true, true, null), "Falta probar una respuesta");
        contiene(LunaStatus.health(200, "true", true, null), "estado de conexión válido");
        contiene(LunaStatus.health(200, true, null, null), "estado de conexión válido");
        contiene(LunaStatus.health(503, false, true, null), "estado de conexión válido");
        contiene(LunaStatus.health(503, true, false, null), "estado de conexión válido");
        contiene(LunaStatus.health(401, null, null, null), "rechazó el token");
        contiene(LunaStatus.health(200, true, true, true), "modo local");
        contiene(LunaStatus.health(200, true, false, true), "estado de conexión válido");
        contiene(LunaStatus.health(200, true, true, "true"), "estado de conexión válido");
        contiene(LunaStatus.error(503, "chat_disabled"), "desactivada");
        contiene(LunaStatus.error(503, "reply_unavailable"), "ocupada");
        contiene(LunaStatus.error(302, ""), "HTTP 302");
        contiene(LunaStatus.timeout(true), "comprobación de conexión");
        contiene(LunaStatus.timeout(false), "Revisa el historial");
    }

    private static void pruebaDocumento() throws java.io.IOException {
        byte[] text = "\uFEFFHola 😀".getBytes(java.nio.charset.StandardCharsets.UTF_8);
        String decoded = LunaDocument.readText(new java.io.ByteArrayInputStream(text));
        if (!"Hola 😀".equals(decoded) ||
                !"Resume esto\n\nDocumento de texto:\nHola 😀".equals(
                        LunaDocument.appendToDraft("Resume esto", decoded)) ||
                LunaDocument.appendToDraft("x".repeat(6000), decoded) != null) {
            throw new AssertionError("La importación debe respetar el borrador y Unicode");
        }
        for (byte[] invalid : new byte[][]{{1}, {(byte) 0xC3, 0x28}, new byte[24_004]}) {
            try {
                LunaDocument.readText(new java.io.ByteArrayInputStream(invalid));
                throw new AssertionError("Se aceptó un archivo inválido");
            } catch (java.io.IOException expected) {
                // El borrador solo se modifica después de una lectura válida.
            }
        }
    }

    private static void pruebaConexionDirecta() throws java.io.IOException {
        String respuesta = "{\"reply\":\"Luna 🌙\"}";
        if (!respuesta.equals(LunaConnection.readResponse(new java.io.ByteArrayInputStream(
                respuesta.getBytes(java.nio.charset.StandardCharsets.UTF_8))))) {
            throw new AssertionError("La respuesta debe conservar el texto UTF-8");
        }
        for (byte[] cuerpo : new byte[][]{{(byte) 0xC3, 0x28}, new byte[1_048_577]}) {
            try {
                LunaConnection.readResponse(new java.io.ByteArrayInputStream(cuerpo));
                throw new AssertionError("Se aceptó una respuesta fuera del contrato");
            } catch (java.io.IOException expected) {
                // No se presenta una respuesta inválida.
            }
        }
        if (!"/health".equals(LunaConnection.endpoint("http://127.0.0.1:8765", true).getPath()) ||
                !"/chat".equals(LunaConnection.endpoint("https://example.org", false).getPath())) {
            throw new AssertionError("Rutas del puente incorrectas");
        }
        for (String base : new String[] {"http://example.org", "http://localhost.example.org",
                "https://user@127.0.0.1", "http://localhost:8765?credencial=valor"}) {
            try {
                LunaConnection.endpoint(base, true);
                throw new AssertionError("Se aceptó un destino inválido");
            } catch (java.net.MalformedURLException expected) {
                // No enviar credenciales a una URL inválida.
            }
        }
        java.net.URLStreamHandler rutaLocal = new java.net.URLStreamHandler() {
            @Override protected java.net.URLConnection openConnection(java.net.URL target) {
                throw new AssertionError("Una conexión local no debe consultar el proxy");
            }

            @Override protected java.net.URLConnection openConnection(java.net.URL target, java.net.Proxy proxy) {
                if (proxy != java.net.Proxy.NO_PROXY) throw new AssertionError("Se eligió un proxy");
                return new java.net.HttpURLConnection(target) {
                    @Override public void connect() {}
                    @Override public void disconnect() {}
                    @Override public boolean usingProxy() { return false; }
                };
            }
        };
        LunaConnection.open(new java.net.URL(null, "http://127.0.0.1:8765/health", rutaLocal)).disconnect();
        LunaConnection.open(new java.net.URL(null, "http://LOCALHOST:8765/chat", rutaLocal)).disconnect();
    }

    private static void pruebaCallbacks() {
        LunaSpeech speech = new LunaSpeech();
        java.util.List<String> primera = speech.begin(2);
        if (speech.done(primera.get(0)) || speech.done(primera.get(0)) || !speech.active())
            throw new AssertionError("El primer fragmento no completa la lectura");
        java.util.List<String> nueva = speech.begin(1);
        if (speech.done(primera.get(1)) || speech.fail(primera.get(1)) || !speech.contains(nueva.get(0)))
            throw new AssertionError("Ignorar callbacks de una lectura anterior");
        if (!speech.done(nueva.get(0)) || speech.active())
            throw new AssertionError("Solo el callback del último fragmento completa la lectura");
        java.util.List<String> error = speech.begin(2);
        if (!speech.fail(error.get(0)) || speech.active() || speech.done(error.get(1)))
            throw new AssertionError("Un error debe invalidar el resto");
        java.util.List<String> interrumpida = speech.begin(1);
        speech.cancel();
        if (speech.done(interrumpida.get(0)) || speech.active())
            throw new AssertionError("Una pausa no puede convertirse en éxito tardío");
    }

    private static void contiene(String texto, String fragmento) {
        if (!texto.contains(fragmento)) throw new AssertionError(texto);
    }
}
