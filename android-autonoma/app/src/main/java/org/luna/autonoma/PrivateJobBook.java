package org.luna.autonoma;

import java.io.*;
import java.nio.ByteBuffer;
import java.nio.file.*;
import java.security.GeneralSecurityException;
import java.time.LocalDate;
import java.time.format.DateTimeParseException;
import java.util.*;
import javax.crypto.SecretKey;

/** Bounded encrypted job records, selected by ID. No chat or global-fact fallback. */
final class PrivateJobBook {
    static final int LIMIT=6;
    private static final String VERSION="luna-private-jobs-1";
    private static final UUID SLOT=new UUID(0,3);
    private static final int HEADER=16, OVERHEAD=29;
    enum Field { DATE, PRICE, QUANTITY, STATUS, NOTES }
    record Job(UUID id,int revision,String title,Map<Field,String> fields) {
        Job{fields=Map.copyOf(fields);}
        String get(Field field){return fields.get(field);}
    }
    static String label(Field field){
        return switch(field){
            case DATE -> "Fecha";
            case PRICE -> "Precio";
            case QUANTITY -> "Cantidad";
            case STATUS -> "Estado";
            case NOTES -> "Notas";
        };
    }

    /** Read-only internal summary of one authenticated snapshot. No inference or delivery. */
    static String internalSummary(Job job){
        var summary=new StringBuilder("Encargo: ").append(job.title());
        var missing=new StringJoiner(", ");
        for(var field:Field.values()){
            String value=job.get(field);
            if(value==null)missing.add(label(field));
            else summary.append("\n").append(label(field)).append(": ").append(value);
        }
        if(missing.length()>0)summary.append("\n\nSin confirmar: ").append(missing);
        return summary.append("\n\nResumen privado. No se ha enviado.").toString();
    }

    interface Keys {
        SecretKey open(UUID id)throws IOException,GeneralSecurityException;
        SecretKey create(UUID id)throws IOException,GeneralSecurityException;
    }
    static String workSheet(Job job){
        var text=new StringBuilder("Ficha de encargo\nEncargo: ").append(job.title()).append('\n');
        int facts=0;
        for(var field : new Field[]{Field.DATE, Field.PRICE, Field.QUANTITY, Field.STATUS}){
            String value=job.get(field);
            if(value!=null){
                text.append(label(field)).append(": ").append(value).append('\n');
                facts++;
            }
        }
        if(facts==0)throw new IllegalArgumentException("Confirma al menos un dato antes de guardar una ficha.");
        return text.toString();
    }

    private record State(UUID id,Map<UUID,Job> jobs){}
    private final Path file;
    private final Keys keys;
    PrivateJobBook(Path file,Keys keys){this.file=Objects.requireNonNull(file);this.keys=Objects.requireNonNull(keys);}

    List<Job> list()throws IOException,GeneralSecurityException{
        synchronized(PrivateJobBook.class){return List.copyOf(load().jobs().values());}
    }
    Job get(UUID id)throws IOException,GeneralSecurityException{
        Objects.requireNonNull(id);
        synchronized(PrivateJobBook.class){return load().jobs().get(id);}
    }
    Job create(String name)throws IOException,GeneralSecurityException{
        String title=ConfirmedFacts.label(name);
        synchronized(PrivateJobBook.class){
            State state=load();
            if(state.jobs().size()>=LIMIT)throw new IOException("Ya hay seis encargos privados.");
            var id=UUID.randomUUID();
            if(state.jobs().containsKey(id))throw new IOException("No se pudo asignar un encargo.");
            var job=new Job(id,1,title,Map.of());
            state.jobs().put(id,job);
            replace(state);
            return job;
        }
    }

    /** Updates only the selected field after the caller confirmed the exact revision. */
    Job put(UUID id,int revision,Field field,String input)throws IOException,GeneralSecurityException{
        Objects.requireNonNull(id);
        String data=validated(field,input);
        synchronized(PrivateJobBook.class){
            State state=load();
            Job job=state.jobs().get(id);
            if(job==null||job.revision()!=revision)
                throw new IOException("El encargo cambió. Vuelve a abrirlo antes de guardar.");
            if(data.equals(job.get(field)))return job;
            if(revision==Integer.MAX_VALUE)throw new IOException("Límite de revisiones alcanzado.");
            var fields=new EnumMap<Field,String>(Field.class);
            fields.putAll(job.fields());fields.put(field,data);
            var revised=new Job(id,revision+1,job.title(),fields);
            state.jobs().put(id,revised);
            replace(state);
            return revised;
        }
    }
    static String validated(Field field,String input){
        Objects.requireNonNull(field);
        String data=ConfirmedFacts.value(input);
        switch(field){
            case DATE -> {
                if(!data.matches("[0-9]{4}-[0-9]{2}-[0-9]{2}"))
                    throw new IllegalArgumentException("Usa una fecha confirmada con formato AAAA-MM-DD.");
                try{if(LocalDate.parse(data).getYear()<1)throw new DateTimeParseException("year",data,0);}
                catch(DateTimeParseException bad){throw new IllegalArgumentException("La fecha indicada no existe.");}
            }
            case PRICE -> {
                if(!data.matches("[0-9]{1,9}([.,][0-9]{1,2})? [A-Z]{3}"))
                    throw new IllegalArgumentException("Indica importe y moneda confirmados, por ejemplo 80 EUR.");
                try{if(!Currency.getInstance(data.substring(data.length()-3)).getCurrencyCode().equals(data.substring(data.length()-3)))
                    throw new IllegalArgumentException();}
                catch(IllegalArgumentException bad){throw new IllegalArgumentException("Usa un código de moneda válido.");}
            }
            case QUANTITY -> {
                if(!data.matches("[0-9]{1,8}"))throw new IllegalArgumentException("Indica una cantidad entera.");
            }
            case STATUS -> {
                if(!List.of("Pendiente","En curso","Completado").contains(data))
                    throw new IllegalArgumentException("Usa Pendiente, En curso o Completado.");
            }
            case NOTES -> { }
        }
        return data;
    }

    private State load()throws IOException,GeneralSecurityException{
        byte[] raw;
        try(var in=Files.newInputStream(file)){
            raw=in.readNBytes(HEADER+MemoryEnvelope.MAX_BYTES+OVERHEAD+1);
        }catch(NoSuchFileException missing){return new State(null,new LinkedHashMap<>());}
        if(raw.length<=HEADER+OVERHEAD||raw.length>HEADER+MemoryEnvelope.MAX_BYTES+OVERHEAD)
            throw new IOException("Registro de encargos inválido.");
        var h=ByteBuffer.wrap(raw);
        UUID id=new UUID(h.getLong(),h.getLong());
        byte[] plain=MemoryEnvelope.open(keys.open(id),id,SLOT,MemoryEnvelope.Field.PRIVATE_JOBS,
            Arrays.copyOfRange(raw,HEADER,raw.length));
        try{return new State(id,decode(plain));}
        finally{Arrays.fill(plain,(byte)0);}
    }
    private void replace(State state)throws IOException,GeneralSecurityException{
        UUID id=state.id()==null?UUID.randomUUID():state.id();
        byte[] plain=encode(state.jobs());
        try{
            SecretKey key=state.id()==null?keys.create(id):keys.open(id);
            byte[] encrypted=MemoryEnvelope.seal(key,id,SLOT,MemoryEnvelope.Field.PRIVATE_JOBS,plain);
            Path tmp=Files.createTempFile(file.getParent(),"luna-work-private-",".tmp");
            try{
                try(var out=new FileOutputStream(tmp.toFile())){
                    out.write(ByteBuffer.allocate(HEADER).putLong(id.getMostSignificantBits())
                         .putLong(id.getLeastSignificantBits()).array());
                    out.write(encrypted);out.getFD().sync();
                }
                Files.move(tmp,file,StandardCopyOption.ATOMIC_MOVE,StandardCopyOption.REPLACE_EXISTING);
            }finally{Files.deleteIfExists(tmp);}
        }finally{Arrays.fill(plain,(byte)0);}
    }
    private static byte[] encode(Map<UUID,Job> jobs)throws IOException{
        var buf=new ByteArrayOutputStream();
        try(var out=new DataOutputStream(buf)){
            out.writeUTF(VERSION);out.writeByte(jobs.size());
            for(Job job:jobs.values()){
                out.writeLong(job.id().getMostSignificantBits());out.writeLong(job.id().getLeastSignificantBits());
                out.writeInt(job.revision());out.writeUTF(job.title());out.writeByte(job.fields().size());
                for(Field field:Field.values()){
                    String value=job.get(field);
                    if(value!=null){out.writeUTF(field.name());out.writeUTF(value);}
                }
            }
        }
        byte[] plain=buf.toByteArray();
        if(plain.length>MemoryEnvelope.MAX_BYTES){
            Arrays.fill(plain,(byte)0);throw new IOException("Registro de encargos demasiado grande.");
        }
        return plain;
    }
    private static Map<UUID,Job> decode(byte[] plain)throws IOException{
        var jobs=new LinkedHashMap<UUID,Job>();
        try(var in=new DataInputStream(new ByteArrayInputStream(plain))){
            if(!VERSION.equals(in.readUTF()))throw new IOException("Formato de encargos desconocido.");
            int count=in.readUnsignedByte();
            if(count>LIMIT)throw new IOException("Cantidad de encargos inválida.");
            for(int i=0;i<count;i++){
                UUID id=new UUID(in.readLong(),in.readLong());
                int revision=in.readInt();
                String title=in.readUTF();
                int n=in.readUnsignedByte();
                if(revision<1||n>Field.values().length||!ConfirmedFacts.label(title).equals(title))
                    throw new IOException("Encargo inválido.");
                var fields=new EnumMap<Field,String>(Field.class);
                for(int j=0;j<n;j++){
                    Field field=Field.valueOf(in.readUTF());
                    String value=in.readUTF();
                    if(!validated(field,value).equals(value)||fields.put(field,value)!=null)
                        throw new IOException("Campo de encargo inválido.");
                }
                if(jobs.put(id,new Job(id,revision,title,fields))!=null)
                    throw new IOException("Identificador de encargo repetido.");
            }
            if(in.read()!=-1)throw new IOException("Registro de encargos inválido.");
        }catch(IllegalArgumentException bad){throw new IOException("Registro de encargos inválido.");}
        return jobs;
    }
}
