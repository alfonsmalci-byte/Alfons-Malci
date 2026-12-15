package org.luna.autonoma;

import android.content.ContentResolver;
import android.content.ContentValues;
import android.net.Uri;
import android.os.Environment;
import android.provider.MediaStore;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.UUID;

/** Creates a new local download only after the user previews and confirms the exact content. */
final class PrivateJobSheetFile {
    private PrivateJobSheetFile(){}

    static String write(ContentResolver resolver,String approved) throws IOException {
        byte[] bytes=approved.getBytes(StandardCharsets.UTF_8);
        if(bytes.length==0||bytes.length>4096)throw new IOException("Ficha de tamaño inválido.");
        String name="Luna-Encargo-"+UUID.randomUUID()+".txt";
        ContentValues meta=new ContentValues();
        meta.put(MediaStore.Downloads.DISPLAY_NAME,name);
        meta.put(MediaStore.Downloads.MIME_TYPE,"text/plain");
        meta.put(MediaStore.Downloads.RELATIVE_PATH,Environment.DIRECTORY_DOWNLOADS+"/Luna/");
        meta.put(MediaStore.Downloads.IS_PENDING,1);
        Uri item=resolver.insert(MediaStore.Downloads.getContentUri(MediaStore.VOLUME_EXTERNAL_PRIMARY),meta);
        if(item==null)throw new IOException("Android no pudo guardar la ficha.");
        boolean published=false;
        try{
            try(var out=resolver.openOutputStream(item,"w")){
                if(out==null)throw new IOException("Android no pudo abrir el archivo de la ficha.");
                out.write(bytes);
            }
            ContentValues ready=new ContentValues();
            ready.put(MediaStore.Downloads.IS_PENDING,0);
            if(resolver.update(item,ready,null,null)!=1)throw new IOException("Android no pudo confirmar el archivo.");
            published=true;
            return name;
        }finally{
            java.util.Arrays.fill(bytes,(byte)0);
            // Remove only this new incomplete staging item; never touch any existing download.
            if(!published)try{resolver.delete(item,null,null);}catch(RuntimeException ignored){}
        }
    }
}
