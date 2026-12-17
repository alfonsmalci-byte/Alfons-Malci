"""Export and reimport the real synthetic upgrade history through Android UI."""
import json
from pathlib import Path
import subprocess
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"android-cognitive-qa"))
from core_rehearsal import read_history
from export_preflight_android_qa import FILENAME, PASS, downloads, expect_picker, export, start
from history_restore_android_qa import shell
from restore_picker_android_qa import open_picker, supply_password, tap_row, wait_text

def main():
    assert shell("getprop","ro.kernel.qemu")=="1"
    assert shell("getprop","ro.build.version.sdk")=="35"
    prior=[tuple(r) for r in json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))]
    observed=read_history()
    assert len(prior)==2 and len(observed)==3 and observed[:2]==prior
    assert not shell("find /sdcard/Download -name '"+FILENAME+"'")
    shell("wm","size","900x1600")
    shell("wm","density","280")
    start()
    export()
    expect_picker()
    downloads()
    tap_row(wait_text("Save",seconds=20,match="exact"))
    wait_text("Copia cifrada guardada.",seconds=35)
    archive=subprocess.run(["adb","exec-out","cat","/sdcard/Download/"+FILENAME],
                           check=True,capture_output=True,timeout=20).stdout
    assert archive.startswith(b"LUNAAUT\x01") and len(archive)>64
    for row in observed:
        assert row[2].encode("utf-8") not in archive
    assert read_history()==observed
    open_picker()
    try: dest=wait_text(FILENAME,seconds=5,match="exact")
    except AssertionError:
        downloads()
        dest=wait_text(FILENAME,seconds=20,match="exact")
    tap_row(dest)
    supply_password(PASS)
    wait_text("Añadidos: 0 · Ya guardados: 3", seconds=35)
    assert read_history()==observed
    print("LUNA_RELEASE_UPGRADE_REAL_BACKUP_AND_IDEMPOTENT_RESTORE_PASS",flush=True)

if __name__=="__main__":
    main()
