"""Synthetic Android 15 UI delivery rehearsal. Never uses the owner's key or data."""
import pathlib
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
import zipfile


TARGET = "org.luna.autonoma"
ROOT = "/sdcard/Download/LunaEntregaQA"
MEMBER = "Luna-1.2.2.apk"
ZIP = "Luna-App.zip"
UI = "/sdcard/luna-ui-rehearsal.xml"


def adb(*args, check=True):
    p = subprocess.run(("adb", *args), text=True, capture_output=True, timeout=30)
    if check and p.returncode:
        raise RuntimeError(f"adb {args[0]}: {p.stderr.strip()} {p.stdout.strip()}")
    return p.stdout


def snapshot():
    if "dumped" not in adb("shell", "uiautomator", "dump", UI, check=False).lower():
        return []
    try:
        return list(ET.fromstring(adb("exec-out", "cat", UI)).iter("node"))
    except ET.ParseError:
        return []


def click(labels, *, long=False, packages=(), attempts=3):
    for _ in range(attempts):
        for n in snapshot():
            if packages and not n.get("package", "").startswith(packages):
                continue
            if n.get("text") not in labels and n.get("content-desc") not in labels:
                continue
            coords = re.findall(r"\d+", n.get("bounds", ""))
            if len(coords) != 4:
                continue
            l, t, r, b = map(int, coords)
            if r <= l or b <= t:
                continue
            x, y = str((l+r)//2), str((t+b)//2)
            event = ("swipe", x, y, x, y, "950") if long else ("tap", x, y)
            adb("shell", "input", *event)
            time.sleep(1)
            return True
        time.sleep(0.7)
    return False


def need(labels, **kwargs):
    if not click(labels, **kwargs):
        trace = sorted({(n.get("package", ""), n.get("text") or n.get("content-desc"))
                        for n in snapshot() if n.get("text") or n.get("content-desc")})
        raise RuntimeError(f"Missing control {labels}: {trace}")


def version():
    return re.search(r"\bversionCode=(\d+)", adb("shell", "dumpsys", "package", TARGET)).group(1)


def files():
    adb("shell", "am", "force-stop", PKG)
    adb("shell", "am", "start", "-W", "-n", PKG + "/com.android.documentsui.files.FilesActivity",
        "-a", "android.intent.action.VIEW", "-d", "content://com.android.externalstorage.documents/root/primary")
    if not click(("Download", "Downloads"), packages=(PKG,), attempts=4):
        need(("Show roots", "Open navigation drawer"), packages=(PKG,))
        need(("Downloads",), packages=(PKG,))
    need(("LunaEntregaQA",), packages=(PKG,))


def main():
    global PKG
    source = pathlib.Path(sys.argv[1])
    if adb("shell", "getprop", "ro.kernel.qemu").strip() != "1" or version() != "4":
        raise RuntimeError("Only a clean expected emulator/base build may run this QA.")
    PKG = next((p for p in ("com.google.android.documentsui", "com.android.documentsui")
                if adb("shell", "pm", "path", p, check=False).startswith("package:")), "")
    if not PKG:
        raise RuntimeError("No system Files/DocumentsUI on this image.")
    # In the isolated QA image only, prepare the existing user's per-source
    # installation preference. The Android installer still requires a UI tap.
    adb("shell", "cmd", "appops", "set", PKG, "REQUEST_INSTALL_PACKAGES", "allow")
    adb("shell", "mkdir", "-p", ROOT)
    adb("push", str(source), f"{ROOT}/{ZIP}")
    import hashlib
    with zipfile.ZipFile(source) as bundle:
        if bundle.namelist() != [MEMBER]:
            raise RuntimeError("Expected one APK only.")
        data = bundle.read(MEMBER)
    expected = hashlib.sha256(data).hexdigest()
    files()

    extracted = f"{ROOT}/{MEMBER}"
    need((ZIP,), packages=(PKG,))
    need((MEMBER,), packages=(PKG,), long=True)
    click(("More options",), packages=(PKG,), attempts=1)
    need(("Extract to…", "Extract to...", "Extract files", "Extract"), packages=(PKG,))
    if not click(("LunaEntregaQA",), packages=(PKG,), attempts=2):
        need(("Show roots", "Open navigation drawer"), packages=(PKG,))
        need(("Downloads",), packages=(PKG,))
        need(("LunaEntregaQA",), packages=(PKG,))
    need(("EXTRACT", "Extract", "Extract here"), packages=(PKG,))
    for _ in range(12):
        if adb("shell", "sha256sum", extracted, check=False).startswith(expected+" "):
            print("luna_files_zip_extraction=PASS", flush=True)
            break
        time.sleep(1)
    else:
        raise RuntimeError("The Android-extracted member is missing or does not match the ZIP.")
    files()
    need((MEMBER,), packages=(PKG,))
    need(("Update",), packages=("com.android.packageinstaller", "com.google.android.packageinstaller",
                                "com.android.permissioncontroller", "com.google.android.permissioncontroller"), attempts=8)
    for _ in range(25):
        if version() == "5":
            print("luna_files_native_update=PASS", flush=True)
            click(("Done",), attempts=2)
            return
        time.sleep(1)
    raise RuntimeError("Native confirmation did not update the existing package.")


if __name__ == "__main__":
    main()
