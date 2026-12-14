#!/usr/bin/env python3
"""Test Android consent and history after a large verified download in a disposable emulator."""
import hashlib
import pathlib
import re
import sqlite3
import subprocess
import sys
import tempfile

from installer_upgrade import activity, expect, source_allowed
from ui_rehearsal import APP, SYSTEM_INSTALL, adb, click, find, launch, need, tap

CORE = "org.luna.autonoma"
VERSION = "1.3.0-qa"
TITLE = "Luna grande QA"

def select(home):
    launch(home, restart=True)
    click(("Catálogo",), {APP})
    click(("Consultar catálogo",), {APP})
    need(("Catálogo verificado.",), {APP}, prefix=True, timeout=35)
    sizes = re.findall(r"(\d+)x(\d+)", adb("shell", "wm", "size"))
    w, h = map(int, sizes[-1])
    seen = False
    for _ in range(6):
        seen |= find((TITLE,), {APP}, timeout=3) is not None
        button = find(("Descargar e instalar",), {APP}, timeout=3) if seen else None
        if button is not None:
            tap(button)
            return
        adb("shell", "input", "swipe", str(w//2), str(h*79//100), str(w//2), str(h*46//100), "400")
    raise AssertionError("Authenticated test offer missing")

def partial_size():
    out = adb("shell", "run-as", APP, "ls", "-1", "cache")
    parts = [n for n in out.splitlines() if re.fullmatch(r"luna-[0-9a-f]{64}\.part", n)]
    assert len(parts) == 1, "Exactly one private partial expected"
    return int(adb("shell", "run-as", APP, "stat", "-c", "%s", "cache/" + parts[0]).strip())

def states():
    with tempfile.TemporaryDirectory(prefix="luna-large-history-") as work:
        base = pathlib.Path(work) / "installer_history.sqlite"
        for suffix in ("", "-wal"):
            p = subprocess.run(("adb", "exec-out", "run-as", APP, "cat",
                                "databases/installer_history.sqlite" + suffix),
                               capture_output=True, timeout=15)
            if p.returncode == 0:
                pathlib.Path(str(base) + suffix).write_bytes(p.stdout)
        if not base.exists():
            return []
        try:
            with sqlite3.connect(base.as_uri() + "?mode=ro", uri=True) as db:
                return [a[0] for a in db.execute("SELECT state FROM events WHERE code=6 ORDER BY _id")]
        except sqlite3.Error:
            return []

def package_path():
    info = adb("shell", "pm", "path", CORE, check=False).strip().splitlines()
    if not info:
        return None
    assert len(info) == 1 and info[0].startswith("package:/data/app/")
    return info[0].removeprefix("package:")

def main(root, log, sdk):
    assert adb("shell", "getprop", "ro.kernel.qemu").strip() == "1"
    assert adb("shell", "getprop", "ro.build.version.sdk").strip() == "35"
    assert package_path() is None
    adb("shell", "appops", "set", APP, "REQUEST_INSTALL_PACKAGES", "allow")
    assert source_allowed()
    adb("shell", "pm", "grant", APP, "android.permission.POST_NOTIFICATIONS")
    home = activity()
    select(home)
    need(("Descarga rechazada:",), {APP}, prefix=True, timeout=55)
    saved = partial_size()
    assert 0 < saved <= 20 * 1024**2
    expect(lambda: "Descarga rechazada" in states(), "No interruption in history", timeout=15)
    select(home)
    need(("Install",), SYSTEM_INSTALL, timeout=65)
    assert package_path() is None, "Install must not complete before real Android consent"
    log_lines = log.read_text().splitlines()
    resumed = [l for l in log_lines if l.startswith("luna_large_response=206:")]
    assert len(resumed) == 1 and int(resumed[0].split(":")[1]) == saved, (saved, resumed)
    click(("Cancel",), SYSTEM_INSTALL, timeout=15)
    expect(lambda: "Cancelado" in states(), "Android cancellation not persisted", timeout=22)
    assert package_path() is None
    select(home)
    click(("Install",), SYSTEM_INSTALL, timeout=65)
    expect(lambda: package_path() is not None, "Android did not install the verified fixture", timeout=55)
    expect(lambda: "Instalado" in states(), "Verified install not persisted", timeout=35)
    expect(lambda: "Instalación finalizada" in adb("shell", "dumpsys", "notification", "--noredact"),
           "No completion notification appeared", timeout=20)
    launch(home, restart=True)
    assert all(x in states() for x in ("Descarga rechazada", "Cancelado", "Instalado"))
    with tempfile.TemporaryDirectory(prefix="luna-large-installed-") as work:
        base = pathlib.Path(work) / "installed.apk"
        adb("pull", package_path(), str(base), timeout=80)
        with base.open("rb") as one, (root / "Luna.apk").open("rb") as two:
            assert hashlib.file_digest(one, "sha256").digest() == hashlib.file_digest(two, "sha256").digest()
        certs = subprocess.run((str(sdk / "apksigner"), "verify", "--print-certs",
                                "--min-sdk-version", "35", "--max-sdk-version", "35", str(base)),
                               check=True, capture_output=True, text=True, timeout=60).stdout
        pin = (root / "luna.sha").read_text().strip()
        assert re.findall(r"^Signer #[0-9]+ certificate SHA-256 digest: ([a-f0-9]{64})$", certs, re.M) == [pin]
    dump = adb("shell", "dumpsys", "package", CORE)
    assert re.search(r"\bversionCode=6\b", dump) and ("versionName=" + VERSION) in dump
    print("luna_android_large_path=PASS cut, exact 206, cancel, consent, notification, retained history, SHA-256 and disposable signer", flush=True)

if __name__ == "__main__":
    main(*(pathlib.Path(x) for x in sys.argv[1:]))
