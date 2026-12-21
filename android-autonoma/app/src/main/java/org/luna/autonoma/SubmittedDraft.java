package org.luna.autonoma;

import android.content.Context;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;

import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.NoSuchFileException;
import java.nio.file.StandardCopyOption;
import java.security.GeneralSecurityException;
import java.security.Key;
import java.security.KeyStore;
import java.util.Arrays;
import java.util.UUID;
import javax.crypto.AEADBadTagException;
import javax.crypto.Cipher;
import javax.crypto.KeyGenerator;
import javax.crypto.SecretKey;
import javax.crypto.spec.GCMParameterSpec;

/** Last submitted draft only. Local, no backup, no network and no automatic replay. */
final class SubmittedDraft {
    static final int MAX_CHARS = 1600;
    private static final int MAX_UTF8 = MAX_CHARS * 4;
    private static final int NONCE = 12, TAG = 16, META = 17;
    private static final byte[] FORMAT = {'L','U','N','A','D','R','F',1};
    private static final String STORE = "AndroidKeyStore";
    private static final String ALIAS = "org.luna.autonoma.submitted-draft.v1";
    private static final String CIPHER = "AES/GCM/NoPadding";
    private static final int MAX_RECORD = FORMAT.length + NONCE + META + TAG + MAX_UTF8;
    private static final Object LOCK = new Object();
    private final File file;

    SubmittedDraft(Context context) {
        file = new File(context.getNoBackupFilesDir(), "luna-submitted-draft.v1");
    }

    static final class Entry {
        final UUID id;
        final boolean attachment;
        final String text;

        private Entry(UUID id, boolean attachment, String text) {
            this.id=id; this.attachment=attachment; this.text=text;
        }
    }

    private static SecretKey key(boolean create) throws IOException, GeneralSecurityException {
        KeyStore ks=KeyStore.getInstance(STORE);
        ks.load(null);
        Key key=ks.getKey(ALIAS,null);
        if(key instanceof SecretKey)return (SecretKey)key;
        if(!create||key!=null)throw new GeneralSecurityException("Borrador protegido no disponible");
        KeyGenerator g=KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES,STORE);
        g.init(new KeyGenParameterSpec.Builder(ALIAS,KeyProperties.PURPOSE_ENCRYPT|KeyProperties.PURPOSE_DECRYPT)
            .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
            .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
            .setRandomizedEncryptionRequired(true).setKeySize(256).build());
        return g.generateKey();
    }

    Entry read() throws IOException, GeneralSecurityException {
        synchronized(LOCK){return readRecord();}
    }

    private static final class InvalidRecord extends IOException {
        InvalidRecord() {super("Registro de borrador no válido");}
    }

    // Only after explicit UI confirmation. Never discard an unreadable record,
    // move one on transient I/O failure, or replace the previous archived copy.
    boolean isolateInvalid() throws IOException, GeneralSecurityException {
        synchronized(LOCK) {
            try {
                readRecord();
                return false;
            } catch(InvalidRecord|AEADBadTagException invalid) {
                File archive=new File(file.getParentFile(),"luna-submitted-draft.v1.invalid");
                if(!Files.notExists(archive.toPath()))throw new IOException("Ya existe un borrador apartado");
                Files.move(file.toPath(),archive.toPath(),StandardCopyOption.ATOMIC_MOVE);
                return true;
            }
        }
    }

    private Entry readRecord() throws IOException, GeneralSecurityException {
        final byte[] record;
        try(InputStream in=Files.newInputStream(file.toPath())) {
            record=in.readNBytes(MAX_RECORD+1);
        } catch(NoSuchFileException absent) {return null;}
        if(record.length<=FORMAT.length+NONCE+META+TAG||record.length>MAX_RECORD||
                !Arrays.equals(FORMAT,0,FORMAT.length,record,0,FORMAT.length))
            throw new InvalidRecord();
        Cipher cipher=Cipher.getInstance(CIPHER);
        cipher.init(Cipher.DECRYPT_MODE,key(false),new GCMParameterSpec(TAG*8,record,FORMAT.length,NONCE));
        cipher.updateAAD(FORMAT);
        int start=FORMAT.length+NONCE;
        byte[] plain=cipher.doFinal(record,start,record.length-start);
        try {
            ByteBuffer data=ByteBuffer.wrap(plain);
            UUID id=new UUID(data.getLong(),data.getLong());
            int attachment=data.get();
            if(id.version()!=4||id.variant()!=2||attachment<0||attachment>1)
                throw new InvalidRecord();
            final String text;
            try {text=StandardCharsets.UTF_8.newDecoder().decode(data).toString();}
            catch(java.nio.charset.CharacterCodingException invalid){throw new InvalidRecord();}
            if(text.isBlank()||text.length()>MAX_CHARS)throw new InvalidRecord();
            return new Entry(id,attachment==1,text);
        } finally {Arrays.fill(plain,(byte)0);}
    }

    Entry save(String text, boolean attachment) throws IOException, GeneralSecurityException {
        if(text==null||text.isBlank()||text.length()>MAX_CHARS)
            throw new IOException("Límite del borrador protegido");
        byte[] bytes=text.getBytes(StandardCharsets.UTF_8);
        byte[] plain=null;
        try {
            if(bytes.length>MAX_UTF8||!text.equals(new String(bytes,StandardCharsets.UTF_8)))
                throw new IOException("Texto de borrador no válido");
            synchronized(LOCK) {
                readRecord(); // Never overwrite an unreadable or unauthenticated prior record.
                UUID id=UUID.randomUUID();
                plain=ByteBuffer.allocate(META+bytes.length).putLong(id.getMostSignificantBits())
                    .putLong(id.getLeastSignificantBits()).put((byte)(attachment?1:0)).put(bytes).array();
                Cipher cipher=Cipher.getInstance(CIPHER);
                cipher.init(Cipher.ENCRYPT_MODE,key(true));
                byte[] nonce=cipher.getIV();
                if(nonce==null||nonce.length!=NONCE)throw new GeneralSecurityException("Nonce no válido");
                cipher.updateAAD(FORMAT);
                byte[] encrypted=cipher.doFinal(plain);
                File stage=File.createTempFile("luna-draft-", ".pending", file.getParentFile());
                try {
                    try(FileOutputStream out=new FileOutputStream(stage)) {
                        out.write(FORMAT); out.write(nonce); out.write(encrypted); out.getFD().sync();
                    }
                    Files.move(stage.toPath(),file.toPath(),StandardCopyOption.ATOMIC_MOVE,
                        StandardCopyOption.REPLACE_EXISTING);
                } finally { Files.deleteIfExists(stage.toPath()); }
                return new Entry(id,attachment,text);
            }
        } finally {
            Arrays.fill(bytes,(byte)0);
            if(plain!=null)Arrays.fill(plain,(byte)0);
        }
    }
}
