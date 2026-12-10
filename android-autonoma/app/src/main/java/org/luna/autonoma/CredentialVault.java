package org.luna.autonoma;

import android.content.Context;
import android.content.SharedPreferences;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.security.Key;
import java.security.KeyStore;
import java.util.Arrays;
import java.util.Base64;
import java.util.Set;
import javax.crypto.Cipher;
import javax.crypto.KeyGenerator;
import javax.crypto.SecretKey;
import javax.crypto.spec.GCMParameterSpec;

/** API keys stay in Android Keystore-protected, app-private storage, outside chat backups. */
final class CredentialVault {
    static final String[] IDS={"openrouter","groq","gemini","cerebras","tavily","brave"};
    static final String[] NAMES={"OpenRouter","Groq","Gemini","Cerebras","Tavily","Brave"};
    private static final Set<String> ALLOWED=Set.of(IDS);
    private static final String STORE="AndroidKeyStore", ALIAS="org.luna.autonoma.provider-key.v1";
    private static final String AES="AES/GCM/NoPadding";
    private static final int IV_BYTES=12, MAX_KEY_BYTES=512;
    private static final Object LOCK=new Object();
    private final SharedPreferences encrypted;

    CredentialVault(Context context){
        encrypted=context.getApplicationContext().getSharedPreferences("provider_vault_v1",Context.MODE_PRIVATE);
    }
    private static String slot(String provider) {
        if(!ALLOWED.contains(provider))throw new IllegalArgumentException("Servicio desconocido");
        return "key."+provider;
    }
    boolean has(String provider){return encrypted.contains(slot(provider));}
    private static byte[] aad(String provider){
        return ("LUNA_PROVIDER_V1:"+slot(provider)).getBytes(StandardCharsets.US_ASCII);
    }

    private static SecretKey key(boolean create)throws GeneralSecurityException,IOException{
        KeyStore ks=KeyStore.getInstance(STORE);
        ks.load(null);
        Key key=ks.getKey(ALIAS,null);
        if(key instanceof SecretKey)return (SecretKey)key;
        if(!create)throw new GeneralSecurityException("Credencial local no disponible");
        if(key!=null)throw new GeneralSecurityException("Tipo de clave local no compatible");
        KeyGenerator g=KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES,STORE);
        g.init(new KeyGenParameterSpec.Builder(ALIAS,KeyProperties.PURPOSE_ENCRYPT|KeyProperties.PURPOSE_DECRYPT)
            .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
            .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
            .setRandomizedEncryptionRequired(true).setKeySize(256).build());
        return g.generateKey();
    }
    void put(String provider,char[] chars)throws GeneralSecurityException,IOException{
        String slot=slot(provider);
        if(chars==null||chars.length<8||chars.length>MAX_KEY_BYTES)
            throw new IllegalArgumentException("Longitud incorrecta");
        byte[] plain=new byte[chars.length];
        try{
            for(int i=0;i<chars.length;i++){
                if(chars[i]<'!'||chars[i]>'~')throw new IllegalArgumentException("La clave contiene espacios o caracteres inválidos");
                plain[i]=(byte)chars[i];
            }
            synchronized(LOCK){
                Cipher cipher=Cipher.getInstance(AES);
                cipher.init(Cipher.ENCRYPT_MODE,key(true));
                byte[] nonce=cipher.getIV();
                if(nonce==null||nonce.length!=IV_BYTES)throw new GeneralSecurityException("Núm. aleatorio inválido");
                cipher.updateAAD(aad(provider));
                byte[] ct=cipher.doFinal(plain);
                byte[] record=Arrays.copyOf(nonce,nonce.length+ct.length);
                System.arraycopy(ct,0,record,nonce.length,ct.length);
                if(!encrypted.edit().putString(slot,Base64.getEncoder().encodeToString(record)).commit())
                    throw new IOException("No se pudo guardar la clave protegida");
            }
        }finally{Arrays.fill(plain,(byte)0);}
    }
    String get(String provider)throws GeneralSecurityException,IOException{
        String value=encrypted.getString(slot(provider),null);
        if(value==null)return null;
        if(value.length()>1024)throw new GeneralSecurityException("Registro inválido");
        synchronized(LOCK){
            byte[] record;
            try{record=Base64.getDecoder().decode(value);}
            catch(IllegalArgumentException ex){throw new GeneralSecurityException("Registro inválido");}
            if(record.length<=IV_BYTES+16||record.length>IV_BYTES+16+MAX_KEY_BYTES)
                throw new GeneralSecurityException("Registro inválido");
            Cipher cipher=Cipher.getInstance(AES);
            cipher.init(Cipher.DECRYPT_MODE,key(false),new GCMParameterSpec(128,record,0,IV_BYTES));
            cipher.updateAAD(aad(provider));
            byte[] plain=cipher.doFinal(record,IV_BYTES,record.length-IV_BYTES);
            try{return new String(plain,StandardCharsets.US_ASCII);}
            finally{Arrays.fill(plain,(byte)0);}
        }
    }
    void remove(String provider)throws IOException{
        synchronized(LOCK){if(!encrypted.edit().remove(slot(provider)).commit())
            throw new IOException("No se pudo desconectar el servicio");}
    }
}
