package android.content.res;
import java.io.*;
public class AssetManager {
  public final long length;
  public byte[] data;
  public int opens, descriptors;
  public boolean fail;
  public AssetManager(long length,byte[] data){this.length=length;this.data=data;}
  public AssetFileDescriptor openFd(String name){descriptors++; return new AssetFileDescriptor(length);}
  public InputStream open(String name) throws IOException {
    opens++;
    if(fail || data==null) throw new IOException("synthetic asset unavailable");
    return new ByteArrayInputStream(data);
  }
}
