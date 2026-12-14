package org.luna.autonoma;

import android.content.Context;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.file.Files;
import java.nio.file.NoSuchFileException;
import java.nio.file.StandardCopyOption;
import java.security.GeneralSecurityException;
import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Objects;
import java.util.UUID;

/** Device-bound private record. Never reads or changes the chat database. */
final class ConfirmedFactStore {
    private static final String NAME="luna-confirmed-facts.v1";
    private static final UUID SLOT=new UUID(0,2);
    private record State(UUID id,Map<String,String> facts) {}
    private ConfirmedFactStore() {}

    static synchronized String find(Context ctx,String label) throws IOException,GeneralSecurityException {
        return load(file(ctx)).facts().get(ConfirmedFacts.key(label));
    }
    /** One authenticated read for all requested fields, with no writes or model context. */
    static synchronized String sheet(Context ctx,String labels) throws IOException,GeneralSecurityException {
        var requested=ConfirmedFactSheet.parse(labels);
        return ConfirmedFactSheet.render(requested,load(file(ctx)).facts());
    }

    static synchronized void save(Context ctx,String label,String data,String expected)
            throws IOException,GeneralSecurityException {
        String key=ConfirmedFacts.key(label),value=ConfirmedFacts.value(data);
        File dest=file(ctx);
        State prior=load(dest);
        if(!Objects.equals(expected,prior.facts().get(key)))
            throw new IOException("El dato cambió. Vuelve a consultarlo antes de corregirlo.");
        if(value.equals(expected))return;
        if(expected==null&&prior.facts().size()>=ConfirmedFacts.LIMIT)
            throw new IOException("Ya hay 12 datos. Puedes corregir uno con su etiqueta.");
        prior.facts().put(key,value);
        replace(dest,prior);
    }

    /** Removes only a fact whose exact prior value was seen and confirmed by the owner. */
    static synchronized void forget(Context ctx,String label,String expected)
            throws IOException,GeneralSecurityException {
        Objects.requireNonNull(expected,"expected private fact");
        String key=ConfirmedFacts.key(label);
        File dest=file(ctx);
        State prior=load(dest);
        if(!expected.equals(prior.facts().get(key)))
            throw new IOException("El dato cambió. Vuelve a consultarlo antes de olvidarlo.");
        prior.facts().remove(key);
        replace(dest,prior);
    }

    private static void replace(File dest,State prior) throws IOException,GeneralSecurityException {
        UUID id=prior.id()==null?UUID.randomUUID():prior.id();
        var secret=prior.id()==null?MemoryDeviceKey.createForNewStore(id):MemoryDeviceKey.openExisting(id);
        byte[] plain=ConfirmedFacts.encode(prior.facts());
        try {
            byte[] encrypted=MemoryEnvelope.seal(secret,id,SLOT,MemoryEnvelope.Field.CONFIRMED_FACTS,plain);
            File tmp=File.createTempFile(NAME,".tmp",dest.getParentFile());
            try {
                try(var out=new FileOutputStream(tmp)){
                    out.write(ByteBuffer.allocate(16).putLong(id.getMostSignificantBits())
                        .putLong(id.getLeastSignificantBits()).array());
                    out.write(encrypted);
                    out.getFD().sync();
                }
                Files.move(tmp.toPath(),dest.toPath(),StandardCopyOption.ATOMIC_MOVE);
            }finally{if(tmp.isFile())Files.deleteIfExists(tmp.toPath());}
        }finally{Arrays.fill(plain,(byte)0);}
    }
    private static State load(File file) throws IOException,GeneralSecurityException {
        int max=16+MemoryEnvelope.MAX_BYTES+29;
        byte[] raw=new byte[max+1];
        int size=0;
        try(var in=Files.newInputStream(file.toPath())){
            while(size<raw.length){
                int n=in.read(raw,size,raw.length-size);
                if(n<0)break;
                size+=n;
            }
        }catch(NoSuchFileException missing){return new State(null,new LinkedHashMap<>());}
        if(size<46||size>max)throw new IOException("Registro privado inválido.");
        var header=ByteBuffer.wrap(raw);
        UUID id=new UUID(header.getLong(),header.getLong());
        byte[] plain=MemoryEnvelope.open(MemoryDeviceKey.openExisting(id),id,SLOT,
            MemoryEnvelope.Field.CONFIRMED_FACTS,Arrays.copyOfRange(raw,16,size));
        try{return new State(id,ConfirmedFacts.decode(plain));}
        finally{Arrays.fill(plain,(byte)0);}
    }
    private static File file(Context ctx){return new File(ctx.getNoBackupFilesDir(),NAME);}
}
