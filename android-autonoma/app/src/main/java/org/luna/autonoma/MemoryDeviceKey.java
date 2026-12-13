package org.luna.autonoma;

import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;

import java.io.IOException;
import java.security.GeneralSecurityException;
import java.security.Key;
import java.security.KeyStore;
import java.util.Objects;
import java.util.UUID;
import javax.crypto.KeyGenerator;
import javax.crypto.SecretKey;

/**
 * Device-only keys for a future encrypted memory store, separate from API credentials.
 * The store owner must serialize initialization and pass a fresh random store UUID on creation.
 * An existing store is always opened with its recorded UUID, never through creation.
 */
final class MemoryDeviceKey {
    private static final String PROVIDER = "AndroidKeyStore";
    private static final String PREFIX = "org.luna.autonoma.memory-store.v1.";
    private MemoryDeviceKey() {}

    static synchronized SecretKey createForNewStore(UUID store)
            throws IOException, GeneralSecurityException {
        String alias = alias(store);
        KeyStore keys = load();
        if (keys.containsAlias(alias)) {
            throw new GeneralSecurityException("Ya existe una clave para esta memoria");
        }
        KeyGenerator generator = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, PROVIDER);
        generator.init(new KeyGenParameterSpec.Builder(alias,
                KeyProperties.PURPOSE_ENCRYPT | KeyProperties.PURPOSE_DECRYPT)
                .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
                .setRandomizedEncryptionRequired(true)
                .setKeySize(256)
                .build());
        return generator.generateKey();
    }

    // Only the snapshot coordinator calls this for a reserved UUID before a SQLite file exists.
    static synchronized SecretKey forPendingEmptyStore(UUID store)
            throws IOException, GeneralSecurityException {
        return load().containsAlias(alias(store)) ? openExisting(store) : createForNewStore(store);
    }

    static synchronized SecretKey openExisting(UUID store)
            throws IOException, GeneralSecurityException {
        Key key = load().getKey(alias(store), null);
        if (!(key instanceof SecretKey) || !"AES".equalsIgnoreCase(key.getAlgorithm())) {
            throw new GeneralSecurityException("No está disponible la clave de esta memoria");
        }
        return (SecretKey) key;
    }

    private static KeyStore load() throws IOException, GeneralSecurityException {
        KeyStore keys = KeyStore.getInstance(PROVIDER);
        keys.load(null);
        return keys;
    }

    private static String alias(UUID store) {
        return PREFIX + Objects.requireNonNull(store, "store");
    }
}
