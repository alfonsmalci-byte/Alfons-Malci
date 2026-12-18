package org.luna.autonoma;

import java.io.IOException;
import java.io.InputStream;
import java.nio.ByteBuffer;
import java.nio.charset.CharacterCodingException;
import java.nio.charset.StandardCharsets;

final class LocalAttachmentText {
    static final int MAX_DRAFT = 1600;
    private static final int MAX_BYTES = 6000;

    static final class FormatError extends IOException {
        FormatError(String message) { super(message); }
    }

    record Fragment(String text, boolean clipped) {}

    private LocalAttachmentText() {}

    // The caller owns the stream. Never use partial text after an I/O failure.
    static String read(InputStream source) throws IOException {
        if (source == null) throw new FormatError("No se pudo abrir el documento.");
        byte[] bytes = new byte[MAX_BYTES + 1];
        int used = 0;
        while (used < bytes.length) {
            int read = source.read(bytes, used, bytes.length - used);
            if (read == -1) break;
            if (read == 0) throw new FormatError("El documento no se pudo leer completo.");
            used += read;
        }
        if (used > MAX_BYTES) throw new FormatError("El documento supera el límite de 6000 bytes.");
        boolean bom = used >= 3 && bytes[0] == (byte) 0xef && bytes[1] == (byte) 0xbb && bytes[2] == (byte) 0xbf;
        int offset = bom ? 3 : 0;
        final String text;
        try {
            text = StandardCharsets.UTF_8.newDecoder()
                    .decode(ByteBuffer.wrap(bytes, offset, used - offset)).toString().strip();
        } catch (CharacterCodingException bad) {
            throw new FormatError("El documento no es texto UTF-8 válido.");
        }
        if (text.isBlank() || text.indexOf('\0') >= 0)
            throw new FormatError("El documento no es texto UTF-8 legible.");
        return text;
    }

    static Fragment fit(String current, String attachment, boolean alreadyClipped) {
        int capacity = Math.max(0, MAX_DRAFT - (current.isBlank() ? 0 : current.length() + 2));
        int end = Math.min(capacity, attachment.length());
        if (end > 0 && end < attachment.length() && Character.isHighSurrogate(attachment.charAt(end - 1))) end--;
        return new Fragment(attachment.substring(0, end), alreadyClipped || end < attachment.length());
    }
}
