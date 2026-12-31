package org.luna.autonoma;
import java.io.*;
import java.nio.file.*;
import android.content.Context;
import android.content.res.AssetManager;

public class ExactCacheProbe {
 static void require(boolean b,String message){if(!b)throw new AssertionError(message);}
 public static void main(String[] args) throws Exception {
   boolean baseline=args[0].equals("baseline");
   Path files=Files.createTempDirectory("luna-exact-cache-");
   Path dir=Files.createDirectory(files.resolve("luna-gguf"));
   File path=dir.resolve("qwen2.5-q4_k_m-74a4da8c.gguf").toFile();
   try(RandomAccessFile r=new RandomAccessFile(path,"rw")){r.setLength(BundledGguf.MODEL_BYTES);r.seek(123);r.write(42);}
   AssetManager assets=new AssetManager(BundledGguf.MODEL_BYTES,null);
   BundledGguf bundle=new BundledGguf(new Context(files.toFile(),assets));
   long before=System.nanoTime();
   if(baseline) {
      // Only preexisting cache state is simulated. Exact production code reads a real
      // sparse same-size file; its content does not match the production SHA.
      var cache=BundledGguf.class.getDeclaredField("verified"); cache.setAccessible(true);
      cache.set(bundle,path);
      require(bundle.materialize(()->{}).equals(path),"baseline unexpectedly rejected stale cache");
      require(assets.opens==0,"baseline opens source");
      System.out.println("EXACT_BASELINE_STALE_CACHE_ACCEPTS_WRONG_BYTES");
   }else{
      try{bundle.materialize(()->{});throw new AssertionError("candidate returned wrong bytes");}
      catch(IOException e){require(e.getMessage().equals("synthetic asset unavailable"),e.toString());}
      require(assets.opens==1,"candidate must attempt authenticated restoration");
      require(path.length()==BundledGguf.MODEL_BYTES,"old file lost");
      try(RandomAccessFile r=new RandomAccessFile(path,"r")){r.seek(123);require(r.read()==42,"old file damaged");}
      require(Files.list(dir).count()==1,"staging leak");
      System.out.println("EXACT_CANDIDATE_REHASH_REJECTS_WRONG_BYTES_PRESERVES_OLD_MS="+(System.nanoTime()-before)/1000000);
   }
   Files.delete(path.toPath());Files.delete(dir);Files.delete(files);
 }
}
