package android.content.res;
import java.io.*;
import android.os.ParcelFileDescriptor;
public class AssetFileDescriptor implements AutoCloseable {
 final long length;
 public AssetFileDescriptor(long length){this.length=length;}
 public long getLength(){return length;}
 public long getStartOffset(){return 64;}
 public ParcelFileDescriptor getParcelFileDescriptor(){return new ParcelFileDescriptor();}
 public InputStream createInputStream(){return InputStream.nullInputStream();}
 public void close() throws IOException {}
}
