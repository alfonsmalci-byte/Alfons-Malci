package org.luna.autonoma;
import android.content.Context;
import java.security.GeneralSecurityException;
import java.util.UUID;
import javax.crypto.SecretKey;

/** Opens only the private work book in the app's no-backup directory. */
final class AndroidPrivateJobs {
    private AndroidPrivateJobs(){}
    static PrivateJobBook open(Context context){
        return new PrivateJobBook(context.getNoBackupFilesDir().toPath().resolve("luna-private-jobs.v1"),
            new PrivateJobBook.Keys(){
                public SecretKey open(UUID id)throws GeneralSecurityException{return MemoryDeviceKey.openExisting(id);}
                public SecretKey create(UUID id)throws GeneralSecurityException{return MemoryDeviceKey.createForNewStore(id);}
            });
    }
}
