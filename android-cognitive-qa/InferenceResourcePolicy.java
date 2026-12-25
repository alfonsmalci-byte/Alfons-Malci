package org.luna.autonoma;

/** Bounded, local-only GGUF running-session policy, not hardware temperature estimation. */
final class InferenceResourcePolicy {
    static final long MIB=1024L*1024;
    static final long PERIOD_MS=1000;
    static final long MAX_SESSION_MS=120000;
    enum Halt {
        TIME("Detuve el modelo por límite de tiempo. El borrador sigue aquí."),
        THERMAL("Detuve el modelo por aviso térmico de Android. El borrador sigue aquí."),
        RAM("Detuve el modelo por memoria disponible baja. El borrador sigue aquí."),
        BATTERY("Detuve el modelo por batería muy baja. El borrador sigue aquí."),
        UNKNOWN("Detuve el modelo porque Android no informó los recursos. El borrador sigue aquí.");
        final String message;
        Halt(String message){this.message=message;}
    }
    // Input is available memory *while loaded*, not a fresh-model allocation budget.
    // 128 MiB above OS kill threshold and 384 MiB absolute reserve are conservative QA policy,
    // not vendor specifications or guarantees against low-memory kills.
    static Halt assess(long elapsed, boolean thermalSevere, boolean lowMemory,
                       long available, long threshold, int batteryPct, boolean charging) {
        if(elapsed>=MAX_SESSION_MS)return Halt.TIME;
        if(elapsed<0||available<0||threshold<0||threshold>Long.MAX_VALUE-128*MIB)return Halt.UNKNOWN;
        if(thermalSevere)return Halt.THERMAL;
        if(lowMemory||available<Math.max(384*MIB,threshold+128*MIB))return Halt.RAM;
        if(batteryPct>=0&&batteryPct<=8&&!charging)return Halt.BATTERY;
        return null;
    }
}
