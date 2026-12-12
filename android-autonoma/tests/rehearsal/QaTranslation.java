package org.luna.autonoma;

import android.content.Context;
import android.net.ConnectivityManager;
import android.os.Debug;
import com.google.android.gms.tasks.Tasks;
import com.google.mlkit.common.model.DownloadConditions;
import com.google.mlkit.common.model.RemoteModelManager;
import com.google.mlkit.nl.translate.TranslateLanguage;
import com.google.mlkit.nl.translate.TranslateRemoteModel;
import com.google.mlkit.nl.translate.Translation;
import com.google.mlkit.nl.translate.TranslatorOptions;
import java.util.concurrent.TimeUnit;
import java.util.stream.Collectors;

/** Copied into the APK only by the isolated emulator test. */
public final class QaTranslation {
    private static TranslateRemoteModel pack(String tag) {
        if (!tag.equals(TranslateLanguage.fromLanguageTag(tag)))
            throw new IllegalStateException("Unsupported language in this exact SDK: " + tag);
        return new TranslateRemoteModel.Builder(tag).build();
    }

    private static boolean present(TranslateRemoteModel model) throws Exception {
        return Tasks.await(RemoteModelManager.getInstance().isModelDownloaded(model), 10, TimeUnit.SECONDS);
    }

    public static void prepare() throws Exception {
        var conditions = new DownloadConditions.Builder().requireWifi().build();
        var manager = RemoteModelManager.getInstance();
        for (String code : new String[]{"es", "sq"}) {
            var model = pack(code);
            android.util.Log.i("LunaQA", "LUNA_TRANSLATION_PACK_BEFORE=" + code + ":" + present(model));
            Tasks.await(manager.download(model, conditions), 100, TimeUnit.SECONDS);
            if (!present(model)) throw new IllegalStateException("Pack did not become available: " + code);
        }
        var available = Tasks.await(manager.getDownloadedModels(TranslateRemoteModel.class), 10, TimeUnit.SECONDS);
        android.util.Log.i("LunaQA", "LUNA_TRANSLATION_PACKS=" + available.stream()
            .map(TranslateRemoteModel::getLanguage).sorted().collect(Collectors.joining(",")));
    }

    public static void offline(Context context) throws Exception {
        var connectivity = context.getSystemService(ConnectivityManager.class);
        if (connectivity == null || connectivity.getActiveNetwork() != null)
            throw new IllegalStateException("The emulator still has an active network");
        android.util.Log.i("LunaQA", "LUNA_TRANSLATION_NETWORK=NONE");
        try {
            translate("es", "it", "Hola");
            throw new AssertionError("A missing offline pack was not refused");
        } catch (IllegalStateException absent) {
            if (!"PACK_MISSING:it".equals(absent.getMessage())) throw absent;
        }
        android.util.Log.i("LunaQA", "LUNA_TRANSLATION_MISSING_PACK_BLOCKED");
        if (present(pack("it"))) throw new AssertionError("The missing pack was downloaded");
        String[][] cases = {
            {"HELLO", "es", "sq", "Hola"},
            {"DOOR", "es", "sq", "La puerta verde está cerrada."},
            {"NEGATION", "es", "sq", "No tengo una llave."},
            {"NUMBER", "es", "sq", "Necesito 3 llaves."},
            {"REVERSE", "sq", "es", "Përshëndetje"},
            {"REVERSE_DETAIL", "sq", "es", "Dera e gjelbër është e mbyllur."},
            {"HELLO_IN_CONTEXT", "es", "sq", "Hola, ¿cómo estás?"},
            {"REVERSE_UNACCENTED", "sq", "es", "pershendetje"},
            {"CONTRAST_ES_SQ", "es", "sq", "No envíes 12 euros. Envía 3 euros mañana."},
            {"CONTRAST_SQ_ES", "sq", "es", "Mos dërgo 12 euro. Dërgo 3 euro nesër."},
            {"NAME_TIME_ES_SQ", "es", "sq", "Elira llega el jueves a las 16:30."},
            {"NAME_TIME_SQ_ES", "sq", "es", "Elira mbërrin të enjten në orën 16:30."}
        };
        long sampledPss = Debug.getPss();
        for (String[] fixture : cases) {
            long start = System.nanoTime();
            String reply = translate(fixture[1], fixture[2], fixture[3]);
            if (reply.isBlank()) throw new AssertionError("Blank synthetic translation");
            long pss = Debug.getPss();
            sampledPss = Math.max(sampledPss, pss);
            android.util.Log.i("LunaQA", "LUNA_TRANSLATION_CASE=" + fixture[0] + " elapsed_ms="
                + (System.nanoTime() - start) / 1_000_000 + " pss_kib=" + pss + " output=" + reply);
        }
        android.util.Log.i("LunaQA", "LUNA_TRANSLATION_MAX_SAMPLED_APP_PSS_KIB=" + sampledPss);
    }

    private static String translate(String source, String target, String input) throws Exception {
        if (!present(pack(source))) throw new IllegalStateException("PACK_MISSING:" + source);
        if (!present(pack(target))) throw new IllegalStateException("PACK_MISSING:" + target);
        var options = new TranslatorOptions.Builder().setSourceLanguage(source).setTargetLanguage(target).build();
        var translator = Translation.getClient(options);
        try { return Tasks.await(translator.translate(input), 25, TimeUnit.SECONDS); }
        finally { translator.close(); }
    }
}
