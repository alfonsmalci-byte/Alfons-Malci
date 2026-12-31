package android.content;
import java.io.File;
import android.content.res.AssetManager;
public class Context {
  final File files; final AssetManager assets;
  public Context(File files, AssetManager assets) {this.files=files;this.assets=assets;}
  public File getFilesDir(){return files;}
  public AssetManager getAssets(){return assets;}
}
