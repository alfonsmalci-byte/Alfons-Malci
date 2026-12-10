package org.luna.client;

public final class LunaStatusTest {
    public static void main(String[] args) {
        contiene(LunaStatus.health(401, false, false), "rechazó el token");
        contiene(LunaStatus.health(503, false, false), "Vincula primero");
        contiene(LunaStatus.health(200, true, false), "desactivada");
        contiene(LunaStatus.health(200, true, true), "Falta probar una respuesta");
        contiene(LunaStatus.error(503, "chat_disabled"), "desactivada");
        contiene(LunaStatus.error(503, "reply_unavailable"), "ocupada");
        contiene(LunaStatus.error(302, ""), "HTTP 302");
    }

    private static void contiene(String texto, String fragmento) {
        if (!texto.contains(fragmento)) throw new AssertionError(texto);
    }
}
