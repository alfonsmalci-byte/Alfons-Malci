package org.luna.autonoma;

import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.util.Arrays;
import java.util.List;
import java.util.UUID;
import javax.crypto.KeyGenerator;
import javax.crypto.SecretKey;

public final class MemoryPortableArchiveTest {
    interface Checked { void run() throws Exception; }
    static void reject(Checked work) throws Exception {
        try { work.run(); } catch(GeneralSecurityException expected) { return; }
        throw new AssertionError("Invalid archive or key accepted");
    }
    static void check(boolean yes) { if(!yes) throw new AssertionError(); }
    public static void main(String[] args) throws Exception {
        char[] password="sólo prueba portátil 2026".toCharArray();
        UUID source=UUID.randomUUID(), destination=UUID.randomUUID(), a=UUID.randomUUID(), b=UUID.randomUUID();
        byte[] canary="qa-Memoria confirmada: 1489 përshëndetje".getBytes(StandardCharsets.UTF_8);
        var kg=KeyGenerator.getInstance("AES"); kg.init(256);
        SecretKey oldKey=kg.generateKey(), newKey=kg.generateKey();
        var field=MemoryEnvelope.Field.PROMPT;
        byte[] oldCipher=MemoryEnvelope.seal(oldKey,source,a,field,canary);
        var rows=List.of(new MemoryPortableArchive.Entry(a,MemoryEnvelope.open(oldKey,source,a,field,oldCipher),new byte[]{1,2}),
            new MemoryPortableArchive.Entry(b,new byte[]{3},new byte[]{4,5}));
        byte[] zip=MemoryPortableArchive.seal(rows,password);
        check(!Arrays.equals(zip,MemoryPortableArchive.seal(rows,password)));
        for(int i=0;i<=zip.length-canary.length;i++)
            check(!Arrays.equals(zip,i,i+canary.length,canary,0,canary.length));
        var imported=MemoryPortableArchive.open(zip,password);
        check(imported.size()==2 && imported.get(0).id().equals(a) && imported.get(1).id().equals(b));
        check(Arrays.equals(imported.get(0).prompt(),canary));
        check(Arrays.equals(imported.get(1).reply(),new byte[]{4,5}));
        byte[] restored=MemoryEnvelope.seal(newKey,destination,a,field,imported.get(0).prompt());
        check(Arrays.equals(canary,MemoryEnvelope.open(newKey,destination,a,field,restored)));
        reject(()->MemoryEnvelope.open(oldKey,destination,a,field,restored));
        reject(()->MemoryPortableArchive.open(zip,"wrong-password".toCharArray()));
        for(int index:new int[]{7,8,24,zip.length-1}){
            byte[] damaged=zip.clone(); damaged[index]^=1;
            reject(()->MemoryPortableArchive.open(damaged,password));
        }
        reject(()->MemoryPortableArchive.open(Arrays.copyOf(zip,zip.length-1),password));
        reject(()->MemoryPortableArchive.seal(List.of(rows.get(0),rows.get(0)),password));
        reject(()->MemoryPortableArchive.seal(List.of(new MemoryPortableArchive.Entry(a,new byte[0],canary)),password));
        reject(()->MemoryPortableArchive.seal(List.of(new MemoryPortableArchive.Entry(a,canary,new byte[24577])),password));
        System.out.println("LUNA_AUTHENTICATED_PORTABLE_MEMORY_PASS");
    }
}
