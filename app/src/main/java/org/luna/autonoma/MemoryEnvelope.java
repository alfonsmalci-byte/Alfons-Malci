package org.luna.autonoma;

import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.util.Objects;
import java.util.UUID;
import javax.crypto.Cipher;
import javax.crypto.SecretKey;
import javax.crypto.spec.GCMParameterSpec;

/** Authenticated envelope with separate purposes for fields and the snapshot manifest. */
final class MemoryEnvelope {
    enum Field { PROMPT, REPLY, SNAPSHOT_MANIFEST, WORK_FORMAT, CONFIRMED_FACTS, PRIVATE_JOBS }
    static final int MAX_BYTES = 24 * 1024;
    private static final byte VERSION = 1;
    private static final int IV_BYTES = 12;
    private static final int TAG_BYTES = 16;
    private static final int HEADER_BYTES = 1 + IV_BYTES;
    private static final String TRANSFORM = "AES/GCM/NoPadding";
    private static final byte[] PURPOSE = "org.luna.autonoma.memory.field".getBytes(StandardCharsets.US_ASCII);

    private MemoryEnvelope() {}

    static byte[] seal(SecretKey key, UUID store, UUID turn, Field field, byte[] plain)
            throws GeneralSecurityException {
        Objects.requireNonNull(key, "key");
        Objects.requireNonNull(plain, "plain");
        if (plain.length < 1 || plain.length > MAX_BYTES)
            throw new GeneralSecurityException("Memoria fuera del límite");
        Cipher cipher = Cipher.getInstance(TRANSFORM);
        // Let the security provider generate a fresh random IV, including Android Keystore.
        cipher.init(Cipher.ENCRYPT_MODE, key);
        byte[] iv = cipher.getIV();
        if (iv == null || iv.length != IV_BYTES)
            throw new GeneralSecurityException("Formato de nonce no compatible");
        cipher.updateAAD(aad(store, turn, field));
        byte[] payload = cipher.doFinal(plain);
        if (payload.length != plain.length + TAG_BYTES)
            throw new GeneralSecurityException("Longitud de etiqueta no compatible");
        return ByteBuffer.allocate(HEADER_BYTES + payload.length).put(VERSION).put(iv).put(payload).array();
    }

    static byte[] open(SecretKey key, UUID store, UUID turn, Field field, byte[] envelope)
            throws GeneralSecurityException {
        Objects.requireNonNull(key, "key");
        Objects.requireNonNull(envelope, "envelope");
        if (envelope.length <= HEADER_BYTES + TAG_BYTES
                || envelope.length > HEADER_BYTES + TAG_BYTES + MAX_BYTES || envelope[0] != VERSION)
            throw new GeneralSecurityException("Formato de memoria no válido");
        Cipher cipher = Cipher.getInstance(TRANSFORM);
        cipher.init(Cipher.DECRYPT_MODE, key,
                new GCMParameterSpec(TAG_BYTES * 8, envelope, 1, IV_BYTES));
        cipher.updateAAD(aad(store, turn, field));
        // Authentication must complete before returning any plaintext. No plaintext fallback.
        return cipher.doFinal(envelope, HEADER_BYTES, envelope.length - HEADER_BYTES);
    }

    private static byte[] aad(UUID store, UUID turn, Field field) {
        Objects.requireNonNull(store, "store");
        Objects.requireNonNull(turn, "turn");
        byte purpose = switch (field) {
            case PROMPT -> 0x01;
            case REPLY -> 0x02;
            case SNAPSHOT_MANIFEST -> 0x03;
            case WORK_FORMAT -> 0x04;
            case CONFIRMED_FACTS -> 0x05;
            case PRIVATE_JOBS -> 0x06;
        };
        return ByteBuffer.allocate(PURPOSE.length + 34).put(PURPOSE).put(VERSION)
            .putLong(store.getMostSignificantBits()).putLong(store.getLeastSignificantBits())
            .putLong(turn.getMostSignificantBits()).putLong(turn.getLeastSignificantBits())
            .put(purpose).array();
    }
}
