package org.luna.autonoma;

import android.content.Context;
import android.content.SharedPreferences;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.util.Arrays;
import java.util.Base64;
import java.util.UUID;
import javax.crypto.SecretKey;

/** One owner-controlled local preference; separate from identity, credentials and chat exports. */
final class WorkPreference {
    private static final String STORE="luna_work_preference_v1";
    private static final String ID="store_id";
    private static final String SEALED="format_sealed";
    private static final UUID SLOT=new UUID(0,1);

    private WorkPreference() {}

    static synchronized WorkFormat read(Context context) throws IOException,GeneralSecurityException {
        SharedPreferences prefs=prefs(context);
        String rawId=prefs.getString(ID,null), blob=prefs.getString(SEALED,null);
        if(rawId==null && blob==null)return WorkFormat.NONE;
        UUID id=checkedId(rawId);
        if(blob==null || blob.length()>160)throw new IOException("Preferencia privada incompleta");
        byte[] plain=null;
        try {
            plain=MemoryEnvelope.open(MemoryDeviceKey.openExisting(id),id,SLOT,
                MemoryEnvelope.Field.WORK_FORMAT,Base64.getDecoder().decode(blob));
            return WorkFormat.valueOf(new String(plain,StandardCharsets.US_ASCII));
        } catch(IllegalArgumentException ex) {
            throw new IOException("Preferencia privada inválida");
        } finally {
            if(plain!=null)Arrays.fill(plain,(byte)0);
        }
    }

    static synchronized void write(Context context,WorkFormat format) throws IOException,GeneralSecurityException {
        SharedPreferences prefs=prefs(context);
        String rawId=prefs.getString(ID,null);
        boolean fresh=rawId==null;
        if(!fresh || prefs.contains(SEALED))read(context); // Never silently replace unreadable data or its key.
        UUID id=fresh?UUID.randomUUID():checkedId(rawId);
        SecretKey key=fresh?MemoryDeviceKey.createForNewStore(id):MemoryDeviceKey.openExisting(id);
        byte[] plain=format.name().getBytes(StandardCharsets.US_ASCII);
        try {
            byte[] encrypted=MemoryEnvelope.seal(key,id,SLOT,MemoryEnvelope.Field.WORK_FORMAT,plain);
            if(!prefs.edit().putString(ID,id.toString())
                .putString(SEALED,Base64.getEncoder().encodeToString(encrypted)).commit())
                throw new IOException("No se guardó la preferencia privada");
        } finally {Arrays.fill(plain,(byte)0);}
    }

    private static SharedPreferences prefs(Context context) {
        return context.getSharedPreferences(STORE,Context.MODE_PRIVATE);
    }

    private static UUID checkedId(String raw) throws IOException {
        try {
            if(raw==null||raw.length()!=36)throw new IllegalArgumentException();
            UUID id=UUID.fromString(raw);
            if(!id.toString().equals(raw))throw new IllegalArgumentException();
            return id;
        } catch(IllegalArgumentException ex) {throw new IOException("Identificador de preferencia no válido");}
    }
}
