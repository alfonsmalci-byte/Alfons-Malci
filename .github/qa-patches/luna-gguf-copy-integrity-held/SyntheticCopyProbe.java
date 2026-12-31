package org.luna.autonoma;
import java.io.*;
import java.util.Arrays;
import java.util.concurrent.CancellationException;
import java.util.concurrent.atomic.AtomicInteger;
import java.nio.file.*;
import android.content.Context;
import android.content.res.AssetManager;
public class SyntheticCopyProbe {
 static void require(boolean b,String message){if(!b)throw new AssertionError(message);}
 static void same(Path p,byte[] data){try{require(Arrays.equals(data,Files.readAllBytes(p)),"content mismatch "+p.getFileName());}catch(IOException e){throw new AssertionError(e);}}
 static void expectIo(BundledGguf g) throws Exception {
   try{g.materialize(()->{});throw new AssertionError("unexpected file accepted");}catch(IOException expected){}
 }
 static void noStage(Path root) throws IOException{try(var files=Files.list(root)){require(files.noneMatch(p->p.getFileName().toString().endsWith(".tmp")),"staging leak");}}
 static void change(Path path,int position,int value) throws IOException {try(RandomAccessFile r=new RandomAccessFile(path.toFile(),"rw")){r.seek(position);r.write(value);}}
 public static void main(String[] args) throws Exception {
   boolean baseline=args[0].equals("baseline");
   byte[] original=new byte[(int)BundledGguf.MODEL_BYTES];for(int i=0;i<original.length;i++) original[i]=(byte)(i*37+11);
   byte[] other={88,39,12};
   Path home=Files.createTempDirectory("luna-fixture-copy-");
   Path unrelated=Files.write(home.resolve("saved-private-other"),other);
   AssetManager assets=new AssetManager(original.length,original);
   BundledGguf g=new BundledGguf(new Context(home.toFile(),assets));
   Path file=g.materialize(()->{}).toPath();same(file,original);
   require(assets.opens==1,"first asset read");
   require(g.materialize(()->{}).toPath().equals(file),"valid reuse");same(file,original);
   require(assets.opens==1,"valid reuse must not read asset");
   change(file,4,0);byte[] corrupted=Files.readAllBytes(file);
   require(!Arrays.equals(original,corrupted),"mutation ineffective");
   if(baseline) {
      require(g.materialize(()->{}).toPath().equals(file),"stale returned file");
      same(file,corrupted);require(assets.opens==1,"baseline recopy");
      System.out.println("FIXTURE_BASELINE_REAL_HASH_COPY_THEN_STALE_BYTES_ACCEPTED");
   }else{
      require(g.materialize(()->{}).toPath().equals(file),"restore path");
      same(file,original);require(assets.opens==2,"restore must read source");
      noStage(file.getParent());same(unrelated,other);
      change(file,4,0);assets.fail=true;
      expectIo(g);same(file,corrupted);noStage(file.getParent());
      assets.fail=false;
      assets.data=corrupted;expectIo(g);same(file,corrupted);noStage(file.getParent());
      assets.data=original;
      AtomicInteger calls=new AtomicInteger();
      try{g.materialize(()->{if(calls.incrementAndGet()==7)throw new CancellationException();});throw new AssertionError("cancel ignored");}
      catch(CancellationException expected){}
      same(file,corrupted);noStage(file.getParent());
      int count=assets.opens;int descriptors=assets.descriptors;
      try{g.materialize(()->{throw new CancellationException();});throw new AssertionError("pre-cancel ignored");}
      catch(CancellationException expected){}
      require(assets.opens==count&&assets.descriptors==descriptors,"pre-cancel opened asset");
      g.materialize(()->{});same(file,original);noStage(file.getParent());
      Files.move(file,file.resolveSibling("original-fixture"));
      Files.createSymbolicLink(file,unrelated);
      expectIo(g);require(Files.isSymbolicLink(file),"symlink removed");same(unrelated,other);
      Files.delete(file);
      Files.move(file.resolveSibling("original-fixture"),file);
      Path outside=Files.createDirectory(home.resolve("outside"));
      Path root=file.getParent();
      Path old=root.resolveSibling("old-root");Files.move(root,old);
      Files.createSymbolicLink(root,outside);
      expectIo(g);require(Files.isSymbolicLink(root),"root link removed");same(old.resolve(file.getFileName()),original);
      try(var files=Files.list(outside)){require(files.count()==0,"write escaped root");}
      same(unrelated,other);
      System.out.println("FIXTURE_CANDIDATE_COPY_VALID_REHASH_REPAIR_BAD_ASSET_CANCEL_LINKS_AND_PRESERVATION_PASS");
   }
   try(var paths=Files.walk(home)){for(Path p:paths.sorted(java.util.Comparator.reverseOrder()).toList())Files.delete(p);}
 }
}
