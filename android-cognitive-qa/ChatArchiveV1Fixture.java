// Creates only a synthetic historical-format v1 chat archive.
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.security.SecureRandom;
import javax.crypto.*;
import javax.crypto.spec.*;

class ChatArchiveV1Fixture {
    public static void main(String[] args) throws Exception {
        byte[] magic = {'L','U','N','A','A','U','T',1};
        byte[] salt = new byte[16], nonce = new byte[12];
        SecureRandom rng = new SecureRandom();
        rng.nextBytes(salt);
        rng.nextBytes(nonce);
        ByteArrayOutputStream bytes = new ByteArrayOutputStream();
        try (DataOutputStream out = new DataOutputStream(bytes)) {
            for (int i=1;i<=2;i++) {
                out.writeByte(1);
                out.writeBytes("70000000-0000-4000-8000-00000000000"+i);
                for (String text : new String[]{"Pregunta histórica QA "+i, "Respuesta histórica QA "+i}) {
                    byte[] utf8 = text.getBytes(StandardCharsets.UTF_8);
                    out.writeInt(utf8.length);
                    out.write(utf8);
                }
            }
            out.writeByte(0);
        }
        byte[] key = SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256")
            .generateSecret(new PBEKeySpec("lunaQAarchive2026".toCharArray(),salt,600_000,256)).getEncoded();
        Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
        cipher.init(Cipher.ENCRYPT_MODE,new SecretKeySpec(key,"AES"),new GCMParameterSpec(128,nonce));
        cipher.updateAAD(magic);
        try (var file = Files.newOutputStream(Path.of(args[0]))) {
            file.write(magic);
            file.write(salt);
            file.write(nonce);
            file.write(cipher.doFinal(bytes.toByteArray()));
        }
    }
}
