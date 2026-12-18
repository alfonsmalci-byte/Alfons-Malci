"""Drive the real Android DocumentsUI with only synthetic TXT files."""
from pathlib import Path
import re
import tempfile
import time

from history_restore_android_qa import adb, shell, screen, tap, find, PKG

NOTES = "LUNA-QA-ADJUNTO.txt"
BAD = "LUNA-QA-INVALIDO.txt"
PREFIX = "TXTQA" + "Z" * 3495
INITIAL = "BORRADORQA"

def click_node(root, *, text=None, desc=None):
    for node in root.iter("node"):
        if (text is not None and node.get("text") != text) or (
                desc is not None and node.get("content-desc") != desc):
            continue
        p = list(map(int, re.findall(r"\d+", node.get("bounds", ""))))
        if len(p) == 4 and p[0] < p[2] and p[1] < p[3]:
            shell("input", "tap", str((p[0] + p[2]) // 2), str((p[1] + p[3]) // 2))
            return True
    return False

def picker(name):
    tap("Adjuntar")
    tap("Archivo TXT")
    for attempt in range(10):
        root = screen()
        if click_node(root, text=name):
            return
        if click_node(root, text="Downloads"):
            time.sleep(.5)
            continue
        if click_node(root, desc="Show roots"):
            time.sleep(.5)
            continue
        if click_node(root, text="Descargas"):
            time.sleep(.5)
            continue
        time.sleep(.6)
    labels = [x.get("text") or x.get("content-desc") for x in root.iter("node")]
    raise AssertionError(f"TXT picker did not expose fixture {name}: {labels[:60]}")

def draft():
    edits = [node for node in screen().iter("node") if node.get("class") == "android.widget.EditText"]
    assert len(edits) == 1, len(edits)
    return edits[0].get("text")

def main():
    assert shell("getprop", "ro.kernel.qemu") == "1"
    assert shell("getprop", "ro.build.version.sdk") == "35"
    shell("wm", "size", "900x1600")
    shell("wm", "density", "280")
    shell("mkdir", "-p", "/sdcard/Download")
    with tempfile.TemporaryDirectory(prefix="luna-txt-data-") as work:
        for name, payload in ((NOTES, b"\xef\xbb\xbf" + PREFIX.encode()), (BAD, b"TXTQA\xc3(")):
            source = Path(work) / name
            source.write_bytes(payload)
            adb("push", str(source), "/sdcard/Download/" + name)
            shell("am", "broadcast", "-a", "android.intent.action.MEDIA_SCANNER_SCAN_FILE",
                  "-d", "file:///sdcard/Download/" + name)

    shell("am", "start", "-W", "-n", PKG + "/.MainActivity")
    tap("Escribe a Luna")
    shell("input", "text", INITIAL)
    assert draft() == INITIAL
    picker(NOTES)
    find("Añadí solo un fragmento. Revísalo antes de enviar.")
    expected = INITIAL + "\n\n" + PREFIX[:1600 - len(INITIAL) - 2]
    observed = draft()
    assert observed == expected, (len(observed or ""), len(expected))
    print("LUNA_TXT_REAL_PICKER_CLIPPING_PRESERVES_DRAFT=PASS")
    picker(BAD)
    find("El documento no es texto UTF-8 válido.")
    assert draft() == expected
    find("Hola. Soy Luna.", contains=True)
    print("LUNA_TXT_INVALID_UTF8_PRESERVES_DRAFT_AND_NO_SEND=PASS")

if __name__ == "__main__":
    main()
