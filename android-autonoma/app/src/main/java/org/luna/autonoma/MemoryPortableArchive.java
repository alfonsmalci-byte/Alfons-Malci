package org.luna.autonoma;

import java.nio.ByteBuffer;
import java.security.GeneralSecurityException;
import java.security.SecureRandom;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashSet;
import java.util.List;
import java.util.UUID;
import javax.crypto.Cipher;
import javax.crypto.SecretKeyFactory;
import javax.crypto.spec.GCMParameterSpec;
import javax.crypto.spec.PBEKeySpec;
import javax.crypto.spec.SecretKeySpec;

/** Candidate batch export. A portable password, not an Android device key, opens the batch. */
final class MemoryPortableArchive {
    record Entry(UUID id, byte[] prompt, byte[] reply) {}
    private static final byte[] MAGIC = {'L','U','N','A','M','E','M',1};
    private static final int SALT = 16, NONCE = 12, TAG = 16, HEADER = MAGIC.length + SALT + NONCE;
    private static final int LIMIT = 1024 * 1024, ROWS = 1024, ITERATIONS = 600_000;
    private static final SecureRandom RANDOM = new SecureRandom();

    private MemoryPortableArchive() {}

    // Caller owns the password and entries. Call off the UI thread.
    static byte[] seal(List<Entry> entries, char[] password) throws GeneralSecurityException {
        if (entries == null || entries.isEmpty() || entries.size() > ROWS) throw invalid();
        int bytes = Integer.BYTES;
        var ids = new HashSet<UUID>();
        for (Entry e : entries) {
            if (e == null || e.id == null || !ids.add(e.id) || !fieldOk(e.prompt) || !fieldOk(e.reply))
                throw invalid();
            bytes += 24 + e.prompt.length + e.reply.length;
            if (bytes > LIMIT) throw invalid();
        }

        byte[] salt = random(SALT);
        byte[] nonce = random(NONCE);
        byte[] header = ByteBuffer.allocate(HEADER).put(MAGIC).put(salt).put(nonce).array();
        ByteBuffer clear = ByteBuffer.allocate(bytes).putInt(entries.size());
        try {
            for (Entry e : entries) {
                clear.putLong(e.id.getMostSignificantBits()).putLong(e.id.getLeastSignificantBits());
                clear.putInt(e.prompt.length).put(e.prompt);
                clear.putInt(e.reply.length).put(e.reply);
            }
            byte[] encrypted = cipher(Cipher.ENCRYPT_MODE, password, salt, nonce, header).doFinal(clear.array());
            return ByteBuffer.allocate(HEADER + encrypted.length).put(header).put(encrypted).array();
        } finally {
            Arrays.fill(clear.array(), (byte) 0);
        }
    }

    /** Authenticate and validate the ordered batch before returning anything to the caller. */
    static List<Entry> open(byte[] archive, char[] password) throws GeneralSecurityException {
        if (archive == null || archive.length <= HEADER + TAG || archive.length > HEADER + TAG + LIMIT)
            throw invalid();
        if (!Arrays.equals(archive, 0, MAGIC.length, MAGIC, 0, MAGIC.length)) throw invalid();
        byte[] header = Arrays.copyOf(archive, HEADER);
        byte[] salt = Arrays.copyOfRange(header, MAGIC.length, MAGIC.length + SALT);
        byte[] nonce = Arrays.copyOfRange(header, MAGIC.length + SALT, HEADER);
        byte[] clear = cipher(Cipher.DECRYPT_MODE, password, salt, nonce, header)
                .doFinal(archive, HEADER, archive.length - HEADER);
        var result = new ArrayList<Entry>();
        boolean complete = false;
        try {
            ByteBuffer in = ByteBuffer.wrap(clear);
            if (in.remaining() < 4) throw invalid();
            int rows = in.getInt();
            if (rows < 1 || rows > ROWS) throw invalid();
            var ids = new HashSet<UUID>();
            for (int i = 0; i < rows; i++) {
                if (in.remaining() < 16) throw invalid();
                UUID id = new UUID(in.getLong(), in.getLong());
                if (!ids.add(id)) throw invalid();
                byte[] prompt = field(in);
                try { result.add(new Entry(id, prompt, field(in))); }
                catch (GeneralSecurityException e) { Arrays.fill(prompt, (byte)0); throw e; }
            }
            if (in.hasRemaining()) throw invalid();
            List<Entry> answer = List.copyOf(result);
            complete = true;
            return answer;
        } finally {
            Arrays.fill(clear, (byte)0);
            if (!complete) for (Entry e : result) {
                Arrays.fill(e.prompt, (byte)0);
                Arrays.fill(e.reply, (byte)0);
            }
        }
    }

    private static boolean fieldOk(byte[] b) { return b != null && b.length > 0 && b.length <= MemoryEnvelope.MAX_BYTES; }
    private static byte[] field(ByteBuffer in) throws GeneralSecurityException {
        if (in.remaining()<4) throw invalid();
        int n=in.getInt();
        if(n<1||n>MemoryEnvelope.MAX_BYTES||n>in.remaining()) throw invalid();
        byte[] out=new byte[n];
        in.get(out);
        return out;
    }

    private static Cipher cipher(int operation,char[] password,byte[] salt,byte[] nonce,byte[] header)
            throws GeneralSecurityException {
        if (password == null || password.length < 10 || password.length > 256) throw invalid();
        PBEKeySpec spec = new PBEKeySpec(password,salt,ITERATIONS,256);
        byte[] key=null;
        try {
            key=SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256").generateSecret(spec).getEncoded();
            Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");
            cipher.init(operation,new SecretKeySpec(key,"AES"),new GCMParameterSpec(TAG*8,nonce));
            cipher.updateAAD(header);
            return cipher;
        } finally {
            spec.clearPassword();
            if(key!=null) Arrays.fill(key,(byte)0);
        }
    }

    private static byte[] random(int size){ byte[] out=new byte[size]; RANDOM.nextBytes(out); return out; }
    private static GeneralSecurityException invalid(){ return new GeneralSecurityException("Copia de memoria no válida"); }
}
