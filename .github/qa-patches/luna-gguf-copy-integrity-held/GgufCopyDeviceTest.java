package org.luna.autonoma;

import android.app.Instrumentation;
import android.content.Context;
import android.os.Bundle;
import java.io.*;
import java.nio.file.*;
import java.util.Arrays;
import java.util.concurrent.CancellationException;
import java.util.concurrent.atomic.AtomicInteger;

public final class GgufCopyDeviceTest extends Instrumentation {
    private boolean candidate;
    @Override public void onCreate(Bundle args) {
        candidate = "true".equals(args.getString("candidate"));
        start();
    }
    static void require(boolean value,String label) {
        if(!value) throw new AssertionError(label);
    }
    static void same(Path file,byte[] expected) throws IOException {
        require(Arrays.equals(expected,Files.readAllBytes(file)),"content mismatch");
    }
    static void change(Path file) throws IOException {
        try(RandomAccessFile r=new RandomAccessFile(file.toFile(),"rw")) {
            r.seek(4); r.write(0);
        }
    }
    static void noStages(Path root) throws IOException {
        try(var list=Files.list(root)) {
            require(list.noneMatch(p->p.toString().endsWith(".tmp")),"staging leak");
        }
    }
    static void expectIo(BundledGguf bundle) throws IOException {
        try {
            bundle.materialize(()->{});
            throw new AssertionError("unexpected accepted path");
        } catch(IOException expected) { }
    }
    @Override public void onStart() {
        Bundle result=new Bundle();
        try {
            Context context=getTargetContext();
            Path files=context.getFilesDir().toPath();
            byte[] good=new byte[(int)BundledGguf.MODEL_BYTES];
            for(int i=0;i<good.length;i++)good[i]=(byte)(i*37+11);
            byte[] bad=good.clone(); bad[4]=0;
            byte[] sentinel={88,39,12};
            Path unrelated=files.resolve("synthetic-history");
            Path root=files.resolve("luna-gguf");
            Path path=root.resolve("qwen2.5-q4_k_m-74a4da8c.gguf");
            BundledGguf model=new BundledGguf(context);
            require(model.available(),"uncompressed synthetic fixture absent");
            if(!candidate) {
                Files.write(unrelated,sentinel,StandardOpenOption.CREATE_NEW);
                require(!Files.exists(path),"not clean baseline");
                require(model.materialize(()->{}).toPath().equals(path),"materialize first");
                same(path,good);
                change(path); same(path,bad);
                require(model.materialize(()->{}).toPath().equals(path),"baseline cache route");
                same(path,bad);same(unrelated,sentinel);
                result.putString("receipt","ANDROID_BASELINE_ACTUAL_COPY_MUTATE_STALE_CACHE_PASS");
            } else {
                // In-place QA update: preserve actual baseline bytes before repair.
                same(path,bad);same(unrelated,sentinel);
                require(model.materialize(()->{}).toPath().equals(path),"repair after update");
                same(path,good); same(unrelated,sentinel);noStages(root);
                require(model.materialize(()->{}).toPath().equals(path),"verified reuse");
                change(path);same(path,bad);
                AtomicInteger calls=new AtomicInteger();
                try {
                    model.materialize(()->{if(calls.incrementAndGet()==7)throw new CancellationException();});
                    throw new AssertionError("cancel ignored");
                } catch(CancellationException expected) { }
                same(path,bad);noStages(root);same(unrelated,sentinel);
                try {
                    model.materialize(()->{throw new CancellationException();});
                    throw new AssertionError("pre-cancel ignored");
                } catch(CancellationException expected) { }
                same(path,bad);noStages(root);
                require(model.materialize(()->{}).toPath().equals(path),"post-cancel repair");
                same(path,good);noStages(root);
                // This is the same instance and same-length mutation that baseline accepted.
                change(path);same(path,bad);
                model.materialize(()->{});same(path,good);
                Path backup=root.resolve("fixture-copy");
                Files.move(path,backup);
                Files.createSymbolicLink(path,unrelated);
                expectIo(model);require(Files.isSymbolicLink(path),"link overwritten");same(unrelated,sentinel);
                Files.delete(path);Files.move(backup,path);
                Path outside=Files.createDirectory(files.resolve("outside"));
                Path held=files.resolve("held-root");
                Files.move(root,held); Files.createSymbolicLink(root,outside);
                expectIo(model);require(Files.isSymbolicLink(root),"root link overwritten");
                try(var children=Files.list(outside)){require(children.count()==0,"write escaped root");}
                same(held.resolve(path.getFileName()),good);same(unrelated,sentinel);
                Files.delete(root);Files.move(held,root);Files.delete(outside);
                same(path,good);noStages(root);same(unrelated,sentinel);
                result.putString("receipt","ANDROID_CANDIDATE_ACTUAL_REHASH_REPAIR_CANCEL_LINKS_AND_PRESERVATION_PASS");
            }
            finish(-1,result);
        } catch(Throwable failure) {
            result.putString("failure",failure.toString());
            android.util.Log.e("LUNA_GGUF_COPY_QA","HELD",failure);
            finish(0,result);
        }
    }
}
