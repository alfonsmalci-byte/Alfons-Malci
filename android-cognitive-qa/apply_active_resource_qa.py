"""Apply exact cumulative LocalEngine running resource policy; no native/legacy LiteRT change."""
from pathlib import Path
import subprocess
p=Path("android-autonoma/app/src/main/java/org/luna/autonoma/LocalEngine.java")
assert subprocess.check_output(["git","hash-object",str(p)],text=True).strip()=="af5619c9df4747e80cc54f9b4d0d8616fbf8de9e"
s=p.read_text()
def one(a,b):
    global s
    assert s.count(a)==1,(a,s.count(a))
    s=s.replace(a,b)
one("import android.os.Build;","import android.os.Build;\nimport android.os.BatteryManager;\nimport android.os.SystemClock;")
one("import java.io.IOException;","import java.io.IOException;\nimport java.io.InterruptedIOException;")
one("    private long activeFlag;","    private long activeFlag;\n    private ResourceGuard resourceGuard;")
one("                activeFlag = flag = BundledGguf.newFlag();","""                activeFlag = flag = BundledGguf.newFlag();
                resourceGuard = new ResourceGuard();
                resourceGuard.watcher.start();""")
one("            checkCancelled();\n            if (answer.isBlank())", """            resourceGuard.sampleAndStop();
            checkCancelled();
            if (answer.isBlank())""")
one("""                try {
                    if (activeFlag != 0) BundledGguf.releaseFlag(activeFlag);
                } finally {
                    activeFlag = 0;
                    running = false;
                }""","""                InferenceResourcePolicy.Halt halt = null;
                if (resourceGuard != null) {
                    halt = resourceGuard.halt;
                    resourceGuard.watcher.interrupt();
                    resourceGuard = null;
                }
                try {
                    if (activeFlag != 0) BundledGguf.releaseFlag(activeFlag);
                } finally {
                    activeFlag = 0;
                    running = false;
                }
                // InterruptedIOException is not the EmptyAnswer retry or a provider fallback.
                // Discard all outputs (including any prefix) if the running guard stopped this turn.
                if (halt != null) throw new InterruptedIOException(halt.message);""")
one("            if (cancelled) throw new CancellationException();\n        }\n    }\n\n    public void cancel()", """            if (cancelled || (resourceGuard != null && resourceGuard.halt != null))
                throw new CancellationException();
        }
    }

    /** Per-JNI-session guard; an old watcher cannot touch a released or new native flag.
     * Polling is cooperative, not a hard kill or a promise to prevent all OS freezes.
     */
    private final class ResourceGuard {
        final long started = SystemClock.elapsedRealtime();
        final Thread watcher = new Thread(this::watch, "Luna-GGUF-Resources");
        InferenceResourcePolicy.Halt halt; // guarded by state
        ResourceGuard(){watcher.setDaemon(true);}
        private void watch() {
            try {
                for (;;) {
                    if (!sampleAndStop()) return;
                    Thread.sleep(InferenceResourcePolicy.PERIOD_MS);
                }
            } catch (InterruptedException done) { Thread.currentThread().interrupt(); }
        }
        // Never hold state while asking the Android services (Binder).
        private boolean sampleAndStop() {
            synchronized (state) {
                if (resourceGuard != this || cancelled || halt != null || activeFlag == 0) return false;
            }
            InferenceResourcePolicy.Halt problem;
            try {
                ActivityManager manager = context.getSystemService(ActivityManager.class);
                PowerManager power = context.getSystemService(PowerManager.class);
                if (manager == null || power == null) {
                    problem = InferenceResourcePolicy.Halt.UNKNOWN;
                } else {
                    ActivityManager.MemoryInfo info = new ActivityManager.MemoryInfo();
                    manager.getMemoryInfo(info);
                    final int thermal = power.getCurrentThermalStatus();
                    BatteryManager battery = context.getSystemService(BatteryManager.class);
                    int level = battery == null ? -1 : battery.getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY);
                    boolean charging = battery != null && battery.isCharging();
                    problem = thermal < PowerManager.THERMAL_STATUS_NONE ||
                            thermal > PowerManager.THERMAL_STATUS_SHUTDOWN
                            ? InferenceResourcePolicy.Halt.UNKNOWN
                            : InferenceResourcePolicy.assess(SystemClock.elapsedRealtime()-started,
                                thermal >= PowerManager.THERMAL_STATUS_SEVERE, info.lowMemory,
                                info.availMem, info.threshold, level, charging);
                }
            } catch (RuntimeException | LinkageError unavailable) {
                problem = InferenceResourcePolicy.Halt.UNKNOWN;
            }
            synchronized (state) {
                if (resourceGuard != this || cancelled || halt != null || activeFlag == 0) return false;
                if (problem == null) return true;
                halt = problem;
                BundledGguf.stopFlag(activeFlag);
                return false;
            }
        }
    }

    public void cancel()""")
p.write_text(s)
q=p.with_name("InferenceResourcePolicy.java")
assert not q.exists()
q.write_bytes(Path("android-cognitive-qa/InferenceResourcePolicy.java").read_bytes())
