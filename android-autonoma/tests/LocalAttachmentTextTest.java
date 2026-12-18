package org.luna.autonoma;
import java.io.ByteArrayInputStream;
import java.io.InputStream;
import java.io.IOException;
import java.nio.charset.StandardCharsets;

public final class LocalAttachmentTextTest {
    @FunctionalInterface interface Action { void run() throws IOException; }
    static void yes(boolean b) { if (!b) throw new AssertionError(); }
    static void rejects(Action f) throws Exception {
        try { f.run(); } catch (LocalAttachmentText.FormatError e) { return; }
        throw new AssertionError("invalid input accepted");
    }
    static String read(String s) throws IOException {
        return LocalAttachmentText.read(new ByteArrayInputStream(s.getBytes(StandardCharsets.UTF_8)));
    }
    public static void main(String[] args) throws Exception {
        yes(read("\ufeff  Çmimi: 80 € \n").equals("Çmimi: 80 €"));
        yes(read("x".repeat(6000)).length() == 6000);
        rejects(() -> read("x".repeat(6001)));
        rejects(() -> read("\ufeff "));
        rejects(() -> read("texto\0mezclado"));
        rejects(() -> LocalAttachmentText.read(new ByteArrayInputStream(new byte[]{(byte)0xC3, 0x28})));
        rejects(() -> LocalAttachmentText.read(new InputStream() {
            int calls;
            public int read() { return -1; }
            public int read(byte[] b, int off, int len) {
                if (calls++ > 0) return 0;
                b[off] = 'a';
                return 1;
            }
        }));
        String existing = "x".repeat(1595);
        var emoji = LocalAttachmentText.fit(existing, "AB🙂CD", false);
        yes(emoji.text().equals("AB") && emoji.clipped());
        var longDoc = LocalAttachmentText.fit(" ", "z".repeat(3500), false);
        yes(longDoc.text().length() == 1600 && longDoc.clipped());
        yes(LocalAttachmentText.fit("x".repeat(1600), "texto", false).text().isEmpty());
        yes(LocalAttachmentText.fit("", "PDF parcial", true).clipped());
        yes(!LocalAttachmentText.fit("Existente", "Documento breve", false).clipped());
        System.out.println("LUNA_LOCAL_ATTACHMENT_TEXT=PASS cases=12");
    }
}
