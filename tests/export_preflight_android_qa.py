"""Validates real Luna menu and Android DocumentsUI with synthetic chats only."""
from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import uuid

from history_restore_android_qa import adb, shell, screen, tap
from restore_picker_android_qa import wait_text, tap_row, open_picker, supply_password

PKG="org.luna.autonoma"
PASS="SYNTHETIC-only-2026-password"
FILENAME="luna-historial-cifrado.luna"

def clear_fixture():
    assert shell("getprop","ro.kernel.qemu")=="1"
    assert shell("getprop","ro.build.version.sdk")=="35"
    shell("run-as",PKG,"id")  # debug fixture only
    assert shell("pm","clear",PKG)=="Success"

def seed(count):
    clear_fixture()
    with tempfile.TemporaryDirectory(prefix="luna-export-synthetic-") as directory:
        p=Path(directory)/"seed.db"
        with closing(sqlite3.connect(p)) as conn, conn:
            conn.execute("PRAGMA user_version=1")
            conn.execute("CREATE TABLE turns (id INTEGER PRIMARY KEY, uid TEXT NOT NULL UNIQUE, prompt TEXT NOT NULL, reply TEXT NOT NULL)")
            conn.executemany("INSERT INTO turns VALUES (?, ?, ?, ?)", (
                (i+1,str(uuid.uuid4()),"pregunta sintética QA","respuesta de exportación QA") for i in range(count)))
        adb("shell","-T","run-as "+PKG+" sh -c 'umask 077; mkdir -p databases; test ! -e databases/luna-local.db && cat > databases/luna-local.db'",
            data=p.read_bytes())

def start():
    shell("am","start","-W","-n",PKG+"/.MainActivity")
    wait_text("Opciones",seconds=35,match="exact")

def export():
    tap("Opciones")
    tap("Exportar copia de chats")
    wait_text("Cifrar copia de chats")
    fields=[n for n in screen().iter("node") if n.get("class","").endswith("EditText")]
    assert len(fields)==1
    tap_row(("", "", "", fields[0].get("bounds","")))
    shell("input","text",PASS)
    tap("Continuar")

def expect_picker():
    wait_text("Save",seconds=35,match="exact")
    assert any("documentsui" in n.get("package","") for n in screen().iter("node"))

def downloads():
    tap_row(wait_text("Show roots",seconds=15))
    try:
        tap_row(wait_text("Downloads",seconds=8,match="exact"))
    except AssertionError:
        device=shell("getprop","ro.product.model")
        tap_row(wait_text(device,seconds=12,match="exact"))
        tap_row(wait_text("Download",seconds=12,match="exact"))

def main():
    shell("wm","size","900x1600")
    shell("wm","density","280")
    seed(3001)
    start()
    export()
    wait_text("El historial supera el límite de la copia. No se creó ningún archivo.",seconds=35)
    assert not any("documentsui" in n.get("package","") for n in screen().iter("node"))
    assert not shell("find /sdcard/Download -name '"+FILENAME+"'")
    print("LUNA_EXPORT_TOO_MANY_TURNS_NO_PICKER_PASS",flush=True)
    seed(1)
    start()
    export()
    expect_picker()
    shell("input","keyevent","KEYCODE_BACK")
    wait_text("Copia cancelada.")
    assert not shell("find /sdcard/Download -name '"+FILENAME+"'")
    print("LUNA_EXPORT_CANCEL_NO_DOCUMENT_PASS",flush=True)
    export()
    expect_picker()
    downloads()
    tap_row(wait_text("Save",seconds=20,match="exact"))
    wait_text("Copia cifrada guardada.",seconds=35)
    import subprocess
    archive=subprocess.run(["adb","exec-out","cat","/sdcard/Download/"+FILENAME],
                           check=True,capture_output=True,timeout=20).stdout
    assert archive.startswith(b"LUNAAUT\x01") and 64<len(archive)<4096
    assert "respuesta de exportación QA".encode() not in archive
    seed(0)
    start()
    open_picker()
    try: dest=wait_text(FILENAME,seconds=5,match="exact")
    except AssertionError:
        downloads()
        dest=wait_text(FILENAME,seconds=20,match="exact")
    tap_row(dest)
    supply_password(PASS)
    wait_text("Añadidos: 1 · Ya guardados: 0")
    wait_text("respuesta de exportación QA")
    print("LUNA_EXPORT_WRITE_AND_AUTHENTICATED_ROUNDTRIP_PASS",flush=True)

if __name__=="__main__":
    main()
