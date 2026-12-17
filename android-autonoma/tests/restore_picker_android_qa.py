"""Verify the real Files picker across Activity recreation on a disposable Android 15 emulator."""
from pathlib import Path
import subprocess
import sys
import tempfile
import time

from history_restore_android_qa import adb, shell, screen, tap

PKG="org.luna.autonoma"
FIXTURE="Luna-QA-Picker.luna"
PASSWORD="SYNTHETIC-only-2026-password"
TAG="LunaQaLifecycle"

def inject():
    file=Path("android-autonoma/app/src/main/java/org/luna/autonoma/MainActivity.java")
    s=file.read_text()
    for before, after in (
        ("        super.onCreate(saved);", '        super.onCreate(saved);\n        android.util.Log.i("LunaQaLifecycle","created");'),
        ("    @Override protected void onDestroy(){", '    @Override protected void onDestroy(){\n        android.util.Log.i("LunaQaLifecycle","destroyed");'),
    ):
        assert s.count(before)==1
        s=s.replace(before,after,1)
    file.write_text(s)

def wait_text(needle, *, tag=None, seconds=25, match="contains"):
    stop=time.monotonic()+seconds
    last=[]
    while time.monotonic()<stop:
        try:
            last=[(n.get("text",""),n.get("content-desc",""),n.get("resource-id",""),n.get("bounds","")) for n in screen().iter("node")]
        except (ValueError, subprocess.SubprocessError):
            last=[]
        for row in last:
            if tag and tag not in row[2]:continue
            if any((needle.casefold() in x.casefold() if match=="contains" else needle.casefold()==x.casefold()) for x in row[:2]):
                return row
        time.sleep(.3)
    raise AssertionError(f"missing synthetic text {needle!r} in {last[:30]!r}")

def tap_row(row):
    import re
    p=[int(n) for n in re.findall(r"\d+",row[3])]
    assert len(p)==4
    shell("input","tap",str((p[0]+p[2])//2),str((p[1]+p[3])//2))

def logs():
    return adb("logcat","-d","-s",TAG+":I","*:S")

def wait_log(needle, repeats=1):
    for _ in range(25):
        if logs().count(needle)>=repeats:return
        time.sleep(.35)
    raise AssertionError(f"{needle} absent before document selection")

def open_picker():
    tap("Opciones")
    tap("Restaurar copia de chats")
    for _ in range(10):
        nodes=list(screen().iter("node"))
        if any("documentsui" in n.get("package","") for n in nodes):
            assert all("contraseña de la copia" not in n.get("text","").lower() for n in nodes)
            return
        time.sleep(.5)
    raise AssertionError("Android document picker did not become visible")
    
def select_fixture():
    try: found=wait_text(FIXTURE,seconds=4)
    except AssertionError:
        tap_row(wait_text("Show roots",seconds=10))
        try:
            tap_row(wait_text("Downloads",seconds=6,match="exact"))
            found=wait_text(FIXTURE,seconds=5)
        except AssertionError:
            tap_row(wait_text("Show roots",seconds=10))
            dev=shell("getprop","ro.product.model")
            tap_row(wait_text(dev,seconds=12,match="exact"))
            tap_row(wait_text("Download",seconds=12,match="exact"))
            found=wait_text(FIXTURE,seconds=12)
    tap_row(found)

def supply_password(value):
    wait_text("Contraseña de la copia",seconds=20)
    fields=[n for n in screen().iter("node") if n.get("class","").endswith("EditText")]
    assert len(fields)==1
    n=fields[0]
    tap_row((n.get("text",""),"","",n.get("bounds","")))
    shell("input","text",value)
    tap("Continuar")

def main():
    assert shell("getprop","ro.kernel.qemu")=="1"
    assert shell("getprop","ro.build.version.sdk")=="35"
    shell("wm","size","900x1600")
    shell("wm","density","280")
    with tempfile.TemporaryDirectory(prefix="luna-picker-synthetic-") as directory:
        dest=Path(directory)/FIXTURE
        p=subprocess.run(["adb","exec-out","run-as",PKG,"cat","files/"+FIXTURE],
             capture_output=True,check=True,timeout=20)
        assert p.stdout.startswith(b"LUNAAUT\x01") and len(p.stdout)<4096
        dest.write_bytes(p.stdout)
        shell("mkdir","-p","/sdcard/Download")
        adb("push",str(dest),"/sdcard/Download/"+FIXTURE)
        shell("am","broadcast","-a","android.intent.action.MEDIA_SCANNER_SCAN_FILE",
              "-d","file:///sdcard/Download/"+FIXTURE)
    shell("am","force-stop",PKG)
    adb("logcat","-c")
    shell("am","start","-W","-n",PKG+"/.MainActivity")
    wait_log("created")
    before=shell("pidof",PKG)
    assert before.isdigit(), before
    open_picker()
    # Killing only this disposable app PID leaves ActivityTaskManager's pending result intact.
    shell("run-as",PKG,"kill","-KILL",before)
    for _ in range(25):
        if shell("pidof "+PKG+" || true")!=before:break
        time.sleep(.25)
    else: raise AssertionError("emulator fixture process did not exit")
    assert shell("pidof "+PKG+" || true")=="", "app restarted before document selection"
    select_fixture()
    wait_log("created",2)
    after=shell("pidof",PKG)
    assert after.isdigit() and after!=before, after
    supply_password("incorrecta-2026-QA")
    wait_text("Contraseña incorrecta o copia de chats dañada")
    wait_text("Hola. Soy Luna.")
    print("LUNA_PICKER_RECREATED_AND_WRONG_PASSWORD_NO_WRITE_PASS",flush=True)
    open_picker()
    select_fixture()
    supply_password(PASSWORD)
    wait_text("Añadidos: 1 · Ya guardados: 0")
    wait_text("respuesta cifrada del selector QA")
    open_picker()
    select_fixture()
    supply_password(PASSWORD)
    wait_text("Añadidos: 0 · Ya guardados: 1")
    print("LUNA_PICKER_REAL_RESTORE_AND_IDEMPOTENCE_PASS",flush=True)
if __name__=="__main__":
    if "--trace-lifecycle" in sys.argv: inject()
    else: main()
