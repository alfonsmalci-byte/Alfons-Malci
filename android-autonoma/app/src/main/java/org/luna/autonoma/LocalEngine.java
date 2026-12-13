package org.luna.autonoma;

import android.app.ActivityManager;
import android.content.Context;
import android.os.Build;
import android.os.Looper;
import android.os.PowerManager;

import com.google.ai.edge.litertlm.Backend;
import com.google.ai.edge.litertlm.Contents;
import com.google.ai.edge.litertlm.Conversation;
import com.google.ai.edge.litertlm.ConversationConfig;
import com.google.ai.edge.litertlm.Engine;
import com.google.ai.edge.litertlm.EngineConfig;
import com.google.ai.edge.litertlm.Message;

import java.io.File;
import java.io.IOException;
import java.util.Collections;
import java.util.concurrent.CancellationException;
import java.util.function.Consumer;

/**
 * Local-only inference. One session at a time; model and session are unloaded after every
 * response. Run generate() on a background executor. The caller owns prompt/history selection.
 */
public final class LocalEngine implements AutoCloseable {
    private static final long MIB = 1024L * 1024L;
    public static final long MAX_MODEL_BYTES = 900L * MIB;
    public static final int MAX_PROMPT_CHARS = 2400;
    private static final int MAX_CONTEXT = 1536;
    private static final int MAX_OUTPUT = 220;

    private final Context context;
    private final Object state = new Object();
    private Conversation active;
    private boolean running;
    private boolean cancelled;
    private boolean closed;

    public LocalEngine(Context context) {
        this.context = context.getApplicationContext();
    }

    enum Stage { OPENING, GENERATING, CLOSING }

    public String generate(File model, String prompt) throws IOException {
        return generate(model, prompt, stage -> {});
    }

    String generate(File model, String prompt, Consumer<Stage> progress) throws IOException {
        return generate(model,new LunaContext.InferenceInput("",prompt),progress);
    }

    String generate(File model, LunaContext.InferenceInput input, Consumer<Stage> progress) throws IOException {
        String prompt=input.userMessage();
        String system=input.system();
        if (Looper.myLooper() == Looper.getMainLooper()) {
            throw new IllegalStateException("El modelo debe ejecutarse fuera de la interfaz.");
        }
        synchronized (state) {
            if (closed) throw new IllegalStateException("Motor cerrado.");
            if (running) throw new IllegalStateException("Ya hay una respuesta local en curso.");
            running = true;
            cancelled = false;
        }
        try {
            File file = validateModel(model);
            if (prompt == null || prompt.trim().isEmpty()) {
                throw new IOException("Escribe un mensaje primero.");
            }
            if ((long) prompt.codePointCount(0, prompt.length()) + system.codePointCount(0, system.length()) > MAX_PROMPT_CHARS) {
                throw new IOException("El mensaje y el contexto son demasiado largos para este modo local.");
            }
            int threads = availableThreads(file.length());
            checkCancelled();
            EngineConfig config = new EngineConfig(file.getPath(), new Backend.CPU(threads, null),
                    null, null, MAX_CONTEXT, null, ":nocache");
            progress.accept(Stage.OPENING);
            try (Engine engine = new Engine(config)) {
                engine.initialize();
                checkCancelled();
                ConversationConfig conversationConfig = new ConversationConfig(system.isBlank()?null:Contents.Companion.of(system),
                        Collections.emptyList(), Collections.emptyList(), null, false);
                try (Conversation conversation = engine.createConversation(conversationConfig)) {
                    synchronized (state) {
                        if (cancelled) throw new CancellationException();
                        active = conversation;
                    }
                    try {
                        progress.accept(Stage.GENERATING);
                        Message answer = conversation.sendMessage(prompt, Collections.emptyMap(),
                                null, null, null, MAX_OUTPUT);
                        checkCancelled();
                        String result = answer.toString().trim();
                        if (result.isEmpty()) throw new IOException("El modelo local no devolvió texto.");
                        progress.accept(Stage.CLOSING);
                        return result;
                    } finally {
                        synchronized (state) {
                            active = null;
                        }
                    }
                }
            }
        } catch (LinkageError e) {
            throw new IOException("Este teléfono no pudo cargar el motor Android de 64 bits.");
        } catch (RuntimeException e) {
            checkCancelled();
            throw new IOException("No se pudo completar la inferencia local. Revisa el modelo y acorta el mensaje.");
        } finally {
            synchronized (state) {
                active = null;
                running = false;
            }
        }
    }

    private File validateModel(File model) throws IOException {
        if (model == null) throw new IOException("Importa un modelo ligero .litertlm en Modelos.");
        File file = model.getCanonicalFile();
        String root = context.getDataDir().getCanonicalPath() + File.separator;
        if (!file.getPath().startsWith(root) || !file.isFile() || !file.getName().endsWith(".litertlm")
                || file.length() < 1024 * 1024L || file.length() > MAX_MODEL_BYTES) {
            throw new IOException("Modelo inválido, no importado o mayor de 900 MiB.");
        }
        boolean armOrX86 = false;
        for (String abi : Build.SUPPORTED_64_BIT_ABIS) {
            if ("arm64-v8a".equals(abi) || "x86_64".equals(abi)) armOrX86 = true;
        }
        if (!armOrX86) throw new IOException("El motor local requiere Android de 64 bits.");
        return file;
    }

    static long minimumFreeBytes(long weightBytes, long systemThreshold) {
        return Math.max(weightBytes + 450L * MIB, Math.max(systemThreshold + 350L * MIB, 768L * MIB));
    }

    private int availableThreads(long weightBytes) throws IOException {
        ActivityManager manager = context.getSystemService(ActivityManager.class);
        if (manager == null) throw new IOException("Android no informó la memoria disponible.");
        ActivityManager.MemoryInfo info = new ActivityManager.MemoryInfo();
        manager.getMemoryInfo(info);
        long minimum = minimumFreeBytes(weightBytes, info.threshold);
        if (info.lowMemory || info.availMem < minimum) {
            throw new IOException("RAM física disponible insuficiente. Cierra otras apps o usa un modelo más pequeño.");
        }
        PowerManager power = context.getSystemService(PowerManager.class);
        if (power == null) return 1;
        int thermal = power.getCurrentThermalStatus();
        if (thermal >= PowerManager.THERMAL_STATUS_SEVERE) {
            throw new IOException("El dispositivo está caliente. Espera antes de volver a generar.");
        }
        return power.isPowerSaveMode() || thermal >= PowerManager.THERMAL_STATUS_MODERATE ? 1 : 2;
    }

    private void checkCancelled() {
        synchronized (state) {
            if (cancelled) throw new CancellationException();
        }
    }

    public void cancel() {
        synchronized (state) {
            if (!running) return;
            cancelled = true;
            if (active != null) {
                try {
                    active.cancelProcess();
                } catch (RuntimeException | LinkageError ignored) {
                    // The decoded result will still be discarded.
                }
            }
        }
    }

    @Override public void close() {
        synchronized (state) {
            closed = true;
            cancel();
        }
    }
}
