"""Checks the real Android voice entry point; no audible claim on virtual hardware."""
import subprocess
import time
from history_restore_android_qa import screen, shell, tap
from export_preflight_android_qa import start

def result(seconds):
    deadline=time.monotonic()+seconds
    evidence={
        "Android terminó la prueba.": "LUNA_VOICE_ANDROID_CALLBACK_COMPLETE",
        "No hay una voz española instalada sin Internet.": "LUNA_VOICE_ANDROID_NO_SPANISH_PACK_REPORTED",
        "Android aún no tiene disponible la voz local.": "LUNA_VOICE_ANDROID_ENGINE_NOT_READY",
        "Android no completó la voz.": "LUNA_VOICE_ANDROID_ENGINE_ERROR",
        "Android no confirmó que terminara la voz.": "LUNA_VOICE_ANDROID_ENGINE_TIMEOUT",
    }
    while time.monotonic()<deadline:
        try: es=[n.get("text","") for n in screen().iter("node")]
        except (ValueError,subprocess.SubprocessError): continue
        for line in es:
            for expected,marker in evidence.items():
                if expected in line: return marker
        time.sleep(.25)
    raise AssertionError("no final voice status in the real Android view")

def main():
    assert shell("getprop","ro.kernel.qemu")=="1"
    assert shell("getprop","ro.build.version.sdk")=="35"
    start()
    for attempt in range(2):
        tap("Opciones")
        tap("Probar voz sin conexión")
        marker=result(20)
        if marker!="LUNA_VOICE_ANDROID_ENGINE_NOT_READY" or attempt==1:break
        time.sleep(2)
    print(marker,flush=True)
    # Error or timeout remains a test failure: availability is not successful synthesis.
    assert marker in {"LUNA_VOICE_ANDROID_CALLBACK_COMPLETE",
                      "LUNA_VOICE_ANDROID_NO_SPANISH_PACK_REPORTED",
                      "LUNA_VOICE_ANDROID_ENGINE_NOT_READY"}

if __name__=="__main__":
    main()
