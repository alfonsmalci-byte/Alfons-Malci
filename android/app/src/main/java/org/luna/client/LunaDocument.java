package org.luna.client;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;

final class LunaDocument {
    private static final int MAX_BYTES = 24_003;

    private LunaDocument() {}

    static String readText(InputStream input) throws IOException {
        if (input == null) throw new IOException("Documento inaccesible");
        ByteArrayOutputStream bytes = new ByteArrayOutputStream();
        byte[] chunk = new byte[4096];
        try (InputStream stream = input) {
            int count;
            while ((count = stream.read(chunk)) != -1) {
                if (bytes.size() + count > MAX_BYTES) throw new IOException("Documento demasiado grande");
                bytes.write(chunk, 0, count);
            }
        }
        String text = StandardCharsets.UTF_8.newDecoder().decode(ByteBuffer.wrap(bytes.toByteArray())).toString();
        if (text.startsWith("\uFEFF")) text = text.substring(1);
        if (text.trim().isEmpty() || text.codePoints().anyMatch(
                c -> Character.isISOControl(c) && c != '\t' && c != '\r' && c != '\n')) {
            throw new IOException("El archivo no contiene solo texto");
        }
        return text;
    }

    static String appendToDraft(String draft, String text) {
        String separator = draft.isEmpty() ? "" : "\n\n";
        String result = draft + separator + "Documento de texto:\n" + text;
        return result.codePointCount(0, result.length()) <= 6000 ? result : null;
    }
}
