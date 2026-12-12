package org.luna.autonoma;

import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.util.Arrays;
import java.util.UUID;
import javax.crypto.KeyGenerator;
import javax.crypto.SecretKey;

public final class MemoryEnvelopeTest {
    private interface Attempt { byte[] run() throws GeneralSecurityException; }
    private static void rejected(Attempt f) throws Exception {
        try { f.run(); } catch (GeneralSecurityException expected) { return; }
        throw new AssertionError("Unexpected unauthenticated memory");
    }
    private static void check(boolean ok) {
        if (!ok) throw new AssertionError("Authenticated memory invariant");
    }
    public static void main(String[] args) throws Exception {
        KeyGenerator kg = KeyGenerator.getInstance("AES");
        kg.init(256);
        SecretKey key = kg.generateKey(), wrongKey = kg.generateKey();
        UUID store = UUID.randomUUID(), turn = UUID.randomUUID(), other = UUID.randomUUID();
        var prompt = MemoryEnvelope.Field.PROMPT;
        var reply = MemoryEnvelope.Field.REPLY;
        byte[] text = "synthetic-only | ë, ñ, €".getBytes(StandardCharsets.UTF_8);
        byte[] one = MemoryEnvelope.seal(key, store, turn, prompt, text);
        byte[] two = MemoryEnvelope.seal(key, store, turn, prompt, text);
        check(!Arrays.equals(Arrays.copyOfRange(one, 1, 13), Arrays.copyOfRange(two, 1, 13)));
        check(Arrays.equals(text, MemoryEnvelope.open(key, store, turn, prompt, one)));
        check(Arrays.equals(text, MemoryEnvelope.open(key, store, turn, prompt, two)));
        byte[] max = new byte[MemoryEnvelope.MAX_BYTES];
        check(Arrays.equals(max, MemoryEnvelope.open(key, store, turn, reply,
                MemoryEnvelope.seal(key, store, turn, reply, max))));
        rejected(() -> MemoryEnvelope.open(wrongKey, store, turn, prompt, one));
        rejected(() -> MemoryEnvelope.open(key, other, turn, prompt, one));
        rejected(() -> MemoryEnvelope.open(key, store, other, prompt, one));
        rejected(() -> MemoryEnvelope.open(key, store, turn, reply, one));
        rejected(() -> MemoryEnvelope.open(key, store, turn, prompt, Arrays.copyOf(one, one.length - 1)));
        rejected(() -> MemoryEnvelope.open(key, store, turn, prompt, text));
        rejected(() -> MemoryEnvelope.open(key, store, turn, prompt, new byte[MemoryEnvelope.MAX_BYTES + 30]));
        rejected(() -> MemoryEnvelope.seal(key, store, turn, prompt, new byte[0]));
        rejected(() -> MemoryEnvelope.seal(key, store, turn, prompt, new byte[MemoryEnvelope.MAX_BYTES + 1]));
        for (int offset : new int[]{0, 1, 13, one.length - 1}) {
            byte[] altered = one.clone();
            altered[offset] ^= 0x20;
            rejected(() -> MemoryEnvelope.open(key, store, turn, prompt, altered));
        }
        System.out.println("LUNA_AUTHENTICATED_MEMORY_ENVELOPE_PASS");
    }
}
