package org.luna.autonoma;

import static org.luna.autonoma.PrivateJobBook.Field.*;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.security.GeneralSecurityException;
import java.util.Arrays;
import java.util.HashMap;
import java.util.UUID;
import javax.crypto.KeyGenerator;
import javax.crypto.SecretKey;

public final class PrivateJobBookTest {
    static void require(boolean value,String reason){if(!value)throw new AssertionError(reason);}
    public static void main(String[] args)throws Exception{
        var keys=new PrivateJobBook.Keys(){
            final HashMap<UUID,SecretKey> active=new HashMap<>();
            public SecretKey open(UUID id)throws GeneralSecurityException {
                if(!active.containsKey(id))throw new GeneralSecurityException("Missing key");
                return active.get(id);
            }
            public SecretKey create(UUID id)throws GeneralSecurityException {
                if(active.containsKey(id))throw new GeneralSecurityException("Key already exists");
                var factory=KeyGenerator.getInstance("AES");factory.init(256);
                var key=factory.generateKey();active.put(id,key);return key;
            }
        };
        var dir=Files.createTempDirectory("luna-work-fixture-");
        var path=dir.resolve("work.v1");
        try{
            var b=new PrivateJobBook(path,keys);
            require(b.list().isEmpty()&&!Files.exists(path),"read must not create data");
            var a=b.create("Reparar mesa");
            var beta=b.create("Reparar mesa");
            require(!a.id().equals(beta.id()),"same title must not share identity");
            a=b.put(a.id(),a.revision(),DATE,"2027-01-05");
            a=b.put(a.id(),a.revision(),PRICE,"80 EUR");
            beta=b.put(beta.id(),beta.revision(),DATE,"2027-01-07");
            var beforeB=beta;
            int staleA=a.revision();
            var reopened=new PrivateJobBook(path,keys);
            a=reopened.put(a.id(),staleA,DATE,"2027-01-08");
            var corrected=new PrivateJobBook(path,keys);
            require(corrected.get(a.id()).get(DATE).equals("2027-01-08"),"A correction did not survive reopen");
            require(corrected.get(a.id()).get(PRICE).equals("80 EUR"),"exact price changed");
            require(corrected.get(beta.id()).equals(beforeB)&&corrected.get(beta.id()).get(PRICE)==null,
                "B was modified or received a price from A");
            byte[] valid=Files.readAllBytes(path);
            String summaryA=PrivateJobBook.internalSummary(corrected.get(a.id()));
            String summaryB=PrivateJobBook.internalSummary(corrected.get(beta.id()));
            require(summaryA.equals("Encargo: Reparar mesa\nFecha: 2027-01-08\nPrecio: 80 EUR"+
                "\n\nSin confirmar: Cantidad, Estado, Notas\n\nResumen privado. No se ha enviado."),
                "A summary lost exact fields, claimed delivery or added data");
            require(summaryB.equals("Encargo: Reparar mesa\nFecha: 2027-01-07"+
                "\n\nSin confirmar: Precio, Cantidad, Estado, Notas\n\nResumen privado. No se ha enviado."),
                "B summary invented data, reused A price or claimed delivery");
            String raw=new String(valid,StandardCharsets.ISO_8859_1);
            require(!raw.contains("Reparar mesa")&&!raw.contains("80 EUR")&&!raw.contains("2027-01-08"),
                "plaintext work fields persisted");
            try{corrected.put(a.id(),staleA,PRICE,"77 USD");throw new AssertionError("stale edit accepted");}
            catch(IOException expected){}
            try{corrected.put(beta.id(),beta.revision(),DATE,"2027-02-30");throw new AssertionError("invalid date accepted");}
            catch(IllegalArgumentException expected){}
            try{corrected.put(beta.id(),beta.revision(),PRICE,"80 XYZ");throw new AssertionError("unknown currency accepted");}
            catch(IllegalArgumentException expected){}
            require(Arrays.equals(valid,Files.readAllBytes(path)),"rejected actions changed bytes");
            byte[] changed=valid.clone();
            changed[changed.length-1]^=1;Files.write(path,changed);
            try{corrected.put(a.id(),a.revision(),PRICE,"40 EUR");throw new AssertionError("tampered source overwritten");}
            catch(GeneralSecurityException expected){}
            require(Arrays.equals(changed,Files.readAllBytes(path)),"tampered bytes changed");
            Files.write(path,valid);
            require(new PrivateJobBook(path,keys).list().size()==2,"restored fixture inaccessible");
            System.out.println("luna_private_jobs=PASS same-title IDs, correction, missing price, reopen and tamper rejection");
        }finally{Files.deleteIfExists(path);Files.deleteIfExists(dir);}
    }
}
