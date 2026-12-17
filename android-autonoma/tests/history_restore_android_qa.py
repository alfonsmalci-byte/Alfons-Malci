"""Read the older chat menu on a disposable Android 15 emulator, using synthetic data."""
from pathlib import Path
import re
import sqlite3
import subprocess
import tempfile
import time
import uuid
import xml.etree.ElementTree as ET

PKG = "org.luna.autonoma"

def adb(*args, data=None, timeout=30):
    return subprocess.run(["adb",*args],input=data,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                          check=True,timeout=timeout).stdout.decode(errors="replace").strip()

def shell(*args): return adb("shell","-n",*args)

def screen():
    # A launch/configuration change can briefly leave UIAutomator without a root.
    # A unique target avoids accepting XML from an earlier screen if dump fails.
    last = None
    for _ in range(5):
        path = "/data/local/tmp/luna-history-" + uuid.uuid4().hex + ".xml"
        try:
            result = shell("uiautomator", "dump", path)
            if path not in result:
                raise RuntimeError("UIAutomator did not confirm a new snapshot")
            root = ET.fromstring(adb("exec-out", "cat", path))
            if root.tag != "hierarchy" or root.find("node") is None:
                raise RuntimeError("UIAutomator snapshot had no current view")
            return root
        except (ET.ParseError, subprocess.SubprocessError, RuntimeError) as exc:
            last = exc
        finally:
            try:
                shell("rm", "-f", path)  # disposable, unique UI snapshot only
            except subprocess.SubprocessError:
                pass
        time.sleep(.45)
    raise RuntimeError("UIAutomator could not read the current view") from last

def find(needle, *, contains=False, optional=False):
    needle=needle.casefold()
    last=[]
    for _ in range(3 if optional else 7):
        try:
            last=[(n.get("text",""),n.get("bounds","")) for n in screen().iter("node")]
        except (ET.ParseError, subprocess.SubprocessError):
            time.sleep(.45)
            continue
        for label,bounds in last:
            if (needle in label.casefold()) if contains else (needle==label.casefold()):
                coords=[int(v) for v in re.findall(r"\d+",bounds)]
                if len(coords)==4 and coords[0]<coords[2] and coords[1]<coords[3]:
                    return (coords[0]+coords[2])//2,(coords[1]+coords[3])//2
        time.sleep(.45)
    if optional:return None
    raise AssertionError(f"expected fixture text {needle!r}; visible={last[:18]!r}")

def tap(needle):
    x,y=find(needle)
    shell("input","tap",str(x),str(y))

def seed():
    with tempfile.TemporaryDirectory(prefix="luna-history-ui-") as directory:
        db=Path(directory)/"sintetico.db"
        import contextlib
        with contextlib.closing(sqlite3.connect(db)) as conn, conn:
            conn.execute("PRAGMA user_version=1")
            conn.execute("CREATE TABLE turns (id INTEGER PRIMARY KEY, uid TEXT NOT NULL UNIQUE, prompt TEXT NOT NULL, reply TEXT NOT NULL)")
            conn.execute("INSERT INTO turns VALUES (?, ?, ?, ?)",(-2,str(uuid.uuid4()),"Turno recuperado sintético","No es memoria personal"))
            conn.executemany("INSERT INTO turns VALUES (?, ?, ?, ?)",(
                (i+1,str(uuid.uuid4()),f"actual {i}",f"respuesta {i}") for i in range(53)))
        shell("am","force-stop",PKG)
        adb("shell","-T","run-as "+PKG+" sh -c 'umask 077; mkdir -p databases; test ! -e databases/luna-local.db && cat > databases/luna-local.db'",
            data=db.read_bytes())

def main():
    assert shell("getprop","ro.kernel.qemu")=="1"
    assert shell("getprop","ro.build.version.sdk")=="35"
    shell("wm","size","900x1600")
    shell("wm","density","280")
    seed()
    shell("am","start","-W","-n",PKG+"/.MainActivity")
    tap("Opciones")
    tap("Historial anterior")
    find("Tú: actual 1",contains=True)
    tap("Más antiguos")
    find("Turno recuperado sintético",contains=True)
    find("Tú: actual 0",contains=True)
    tap("Cerrar")
    find("Opciones")
    print("LUNA_OLDER_HISTORY_ANDROID_MENU_PASS")

if __name__=="__main__":
    main()
