package org.luna.autonoma;

import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.GeneralSecurityException;
import java.util.Arrays;
import java.util.HashMap;
import java.util.UUID;
import javax.crypto.KeyGenerator;
import javax.crypto.SecretKey;
import static org.luna.autonoma.PrivateJobBook.Field.*;

public final class PrivateJobPriceCorrectionQA {
    private static void verify(boolean condition, String reason) {
        if (!condition) throw new AssertionError(reason);
    }
    public static void main(String[] args) throws Exception {
        Path caseDir = Files.createTempDirectory("luna-price-correction-qa-");
        Path records = caseDir.resolve("fixture.v1");
        PrivateJobBook.Keys keys = new PrivateJobBook.Keys() {
            private final HashMap<UUID, SecretKey> map = new HashMap<>();
            @Override public SecretKey open(UUID id) throws GeneralSecurityException {
                if (!map.containsKey(id)) throw new GeneralSecurityException("Wrong fixture key");
                return map.get(id);
            }
            @Override public SecretKey create(UUID id) throws GeneralSecurityException {
                if (map.containsKey(id)) throw new GeneralSecurityException("Duplicate fixture key");
                var factory = KeyGenerator.getInstance("AES");
                factory.init(256);
                var key = factory.generateKey(); map.put(id, key); return key;
            }
        };
        try {
            var book = new PrivateJobBook(records, keys);
            var a = book.create("Mesa QA");
            var b = book.create("Mesa QA");
            verify(!a.id().equals(b.id()), "Homonymous jobs share an identity");
            a = book.put(a.id(), a.revision(), DATE, "2027-01-05");
            a = book.put(a.id(), a.revision(), PRICE, "17 EUR");
            a = book.put(a.id(), a.revision(), NOTES, "QA_PRIVADO_A");
            b = book.put(b.id(), b.revision(), DATE, "2027-01-06");
            b = book.put(b.id(), b.revision(), NOTES, "QA_PRIVADO_B");
            String old = PrivateJobBook.workSheet(a);
            verify(old.contains("Precio: 17 EUR\n"), "Initial amount did not affect the shareable output");
            int oldVersion = a.revision();
            var amended = book.put(a.id(), oldVersion, PRICE, "23 EUR");
            verify(amended.revision() > oldVersion, "Original revision remains current");
            byte[] written = Files.readAllBytes(records);

            // A new book reloads from the actual encrypted file; no chat or model is involved.
            var reopened = new PrivateJobBook(records, keys);
            var readA = reopened.get(a.id());
            var readB = reopened.get(b.id());
            verify(readA.equals(amended) && readB.equals(b), "Reopening changed scoped records");
            verify(!PrivateJobBook.workSheet(readA).equals(old), "Stale price is still shareable");
            verify(PrivateJobBook.workSheet(readA).equals(
                    "Ficha de encargo\nEncargo: Mesa QA\nFecha: 2027-01-05\nPrecio: 23 EUR\n"),
                    "A leaked a note, stale price, or data from B");
            verify(PrivateJobBook.workSheet(readB).equals(
                    "Ficha de encargo\nEncargo: Mesa QA\nFecha: 2027-01-06\n"),
                    "B leaked a note or an unconfirmed price");
            verify(PrivateJobBook.internalSummary(readB).contains("Sin confirmar: Precio,"),
                    "Private view does not identify the missing amount");
            String disk = new String(written, StandardCharsets.ISO_8859_1);
            verify(!disk.contains("QA_PRIVADO") && !disk.contains("23 EUR") && !disk.contains("Mesa QA"),
                    "Fixture fields appeared in the encrypted file");
            verify(Arrays.equals(written, Files.readAllBytes(records)), "Reading computed outputs wrote to memory");
            System.out.println("LUNA_SCOPE_PRICE_CORRECTION_CHANGED_SHAREABLE_TEXT_PASS");
        } finally {
            Files.deleteIfExists(records);
            Files.deleteIfExists(caseDir);
        }
    }
}
