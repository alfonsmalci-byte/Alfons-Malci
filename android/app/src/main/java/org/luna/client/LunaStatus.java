package org.luna.client;

final class LunaStatus {
    private LunaStatus() {}

    static int speechChunkEnd(String text, int start, int limit) {
        int end = start + Math.min(limit, text.length() - start);
        if (end < text.length() && Character.isSurrogatePair(text.charAt(end - 1), text.charAt(end))) {
            return end - 1;
        }
        return end;
    }

    static String appendDictation(String draft, String transcript) {
        String separator = draft.isEmpty() || Character.isWhitespace(draft.charAt(draft.length() - 1))
                ? "" : " ";
        String combined = draft + separator + transcript;
        return combined.codePointCount(0, combined.length()) <= 6000 ? combined : null;
    }

    static String health(int status, Object ready, Object chatEnabled, Object localOnly) {
        if (status != 200 && status != 503) return error(status, "");
        if (!(ready instanceof Boolean) || !(chatEnabled instanceof Boolean)
                || Boolean.TRUE.equals(ready) != (status == 200)
                || (status == 503 && Boolean.TRUE.equals(chatEnabled))
                || (localOnly != null && !(Boolean.TRUE.equals(localOnly) && Boolean.TRUE.equals(chatEnabled)))) {
            return "El puente no devolvió un estado de conexión válido (HTTP " + status + ").";
        }
        if (status == 503) {
            return "Puente conectado. Vincula primero al propietario en Telegram.";
        }
        if (Boolean.FALSE.equals(chatEnabled)) return "Puente conectado. La conversación gratuita está desactivada.";
        if (Boolean.TRUE.equals(localOnly)) {
            return "Puente conectado en modo local. Prueba un cálculo, la fecha o la hora.";
        }
        return "Puente conectado. La ruta gratuita está configurada. Falta probar una respuesta.";
    }

    static String timeout(boolean health) {
        if (health) return "El puente no respondió a la comprobación de conexión a tiempo.";
        return "Tiempo de espera agotado. La respuesta pudo guardarse. Revisa el historial antes de reenviar.";
    }

    static String error(int status, String code) {
        switch (status) {
            case 401:
                return "El puente rechazó el token. Comprueba el valor configurado en Termux.";
            case 400:
            case 413:
                return "El puente rechazó el mensaje. Envía texto más breve y sin comandos.";
            case 503:
                switch (code) {
                    case "owner_unlinked":
                        return "Vincula primero al propietario en Telegram.";
                    case "chat_disabled":
                        return "La conversación gratuita está desactivada.";
                    default:
                        return "Luna está ocupada o no pudo obtener una respuesta gratuita.";
                }
            default:
                return "El puente no devolvió una respuesta válida (HTTP " + status + ").";
        }
    }
}
