#!/usr/bin/env python3
"""Verify the exact 7→8 package through the bridge UI on a disposable emulator."""
import hashlib
import pathlib
import re
import sqlite3
import subprocess
import tempfile

import core_rehearsal as core
from catalogue_rehearsal import fresh_catalog, one_swipe
from installer_upgrade import activity, expect
from ui_rehearsal import APP, SYSTEM_INSTALL, adb, find, label, launch, need, snapshot, tap

CORE = "org.luna.autonoma"
TITLE = "Luna Autónoma QA"


def identity():
    packages = adb("shell", "cmd", "package", "list", "packages", "-U", CORE)
    uid, = re.findall(r"^package:org[.]luna[.]autonoma uid:(\d+)$", packages, re.M)
    data = adb("shell", "dumpsys", "package", CORE)
    code = int(re.search(r"\bversionCode=(\d+)\b", data)[1])
    return code, uid


def installed_path():
    path, = adb("shell", "pm", "path", CORE).splitlines()
    if not re.fullmatch(r"package:/data/app/[A-Za-z0-9._~/=-]+/base[.]apk", path):
        raise RuntimeError("Expected one installed base APK")
    return path.removeprefix("package:")


def exact_installed(reference, sdk, pin):
    path = installed_path()
    with reference.open("rb") as f:
        wanted = hashlib.file_digest(f, "sha256").hexdigest()
    got = adb("shell", "sha256sum", path, timeout=60).split()[0]
    assert got == wanted, "Installed APK is not the reviewed lab fixture"
    with tempfile.TemporaryDirectory(prefix="luna-bridge-cert-") as directory:
        local = pathlib.Path(directory) / "base.apk"
        adb("pull", path, str(local), timeout=80)
        cert = subprocess.run([str(sdk / "apksigner"), "verify", "--min-sdk-version", "35",
                               "--max-sdk-version", "35", "--print-certs", str(local)],
                              check=True, capture_output=True, text=True, timeout=45).stdout
        assert re.findall(r"^Signer #[0-9]+ certificate SHA-256 digest: ([a-f0-9]{64})$", cert, re.M) == [pin]


def states():
    with tempfile.TemporaryDirectory(prefix="luna-bridge-history-") as directory:
        db = pathlib.Path(directory) / "installer_history.sqlite"
        for suffix in ("", "-wal"):
            guest = f"/data/user/0/{APP}/databases/{db.name}{suffix}"
            p = subprocess.run(["adb", "exec-out", "su", "0", "cat", guest],
                               capture_output=True, timeout=15)
            if p.returncode == 0 and p.stdout and (suffix or p.stdout.startswith(b"SQLite format 3\0")):
                pathlib.Path(str(db) + suffix).write_bytes(p.stdout)
        if not db.exists():
            return []
        try:
            with sqlite3.connect(db.as_uri() + "?mode=ro") as connection:
                return [row[0] for row in connection.execute(
                    "SELECT state FROM events WHERE pkg=? AND code=8 ORDER BY _id", (CORE,))]
        except sqlite3.Error:
            return []


def partial_bytes():
    listing = core.qa_root(f"ls -1 /data/user/0/{APP}/cache")
    name, = re.findall(r"^luna-[a-f0-9]{64}[.]part$", listing, re.M)
    return int(core.qa_root(f"stat -c '%s' /data/user/0/{APP}/cache/{name}").strip())


def verify_actual_core(fixture, sdk):
    if (adb("shell", "getprop", "ro.kernel.qemu").strip() != "1" or
            adb("shell", "getprop", "ro.build.version.sdk").strip() != "35"):
        raise RuntimeError("Not the disposable Android 15 emulator")
    pin = (fixture / "luna.sha").read_text().strip()
    code, uid = identity()
    assert code == 7
    exact_installed(fixture / "Previous-QA.apk", sdk, pin)
    core.restart(core.installed_activity())
    assert core.read_history() == []
    prompt = "/calcular (53+12)*3/4"
    core.send(prompt)
    expect(lambda: len(core.read_history()) == 1, "Local baseline turn is not persisted", timeout=35)
    previous = core.read_history()
    assert previous[0][2:] == (prompt, "= 48,75")
    adb("shell", "am", "force-stop", CORE)

    log = fixture / "server.log"
    marker = "luna_bridge_bytes="
    def requests():
        return [s[len(marker):] for s in log.read_text().splitlines() if s.startswith(marker)]
    def select():
        fresh_catalog(activity())
        observed = []
        for attempt in range(6):
            nodes = [n for n in snapshot() if n.get("package") == APP and label(n)]
            observed.append([(label(n).strip(), n.get("enabled"), n.get("bounds")) for n in nodes
                             if label(n).strip() == TITLE or
                             re.search(r"QA instalar|certificado instalado|posterior|1[.]3[.]2|Descargar e instalar",
                                       label(n), re.I)])
            choices = [n for n in nodes if n.get("enabled") != "false"
                       and label(n).strip() == "QA instalar Luna Autónoma"]
            if len(choices) > 1:
                raise RuntimeError("Ambiguous QA Luna install action")
            if choices:
                tap(choices[0])
                return
            if attempt < 5:
                one_swipe()
        raise RuntimeError("The exact Luna action is not visible; synthetic card observations: " + repr(observed))

    def assets():
        return [s.rsplit(":", 1)[-1] for s in log.read_text().splitlines()
                if s.startswith("luna_bridge_request=") and s.endswith(".apk")]

    def expect_luna_request(before):
        expect(lambda: len(assets()) > before, "No asset requested after tapping Luna", timeout=30)
        assert assets()[before:] == ["Luna.apk"], f"Wrong asset selected: {assets()[before:]!r}"


    assert requests() == []
    before = len(assets())
    select()
    expect_luna_request(before)
    try:
        expect(lambda: states().count("Descarga rechazada") == 1,
               "Interruption not in the exact Luna history", timeout=45)
    except RuntimeError as err:
        try:
            partial = partial_bytes()
        except (RuntimeError, ValueError):
            partial = None
        raise RuntimeError(f"Luna interruption not observed: states={states()!r} partial_bytes={partial!r}") from err
    saved = partial_bytes()
    print(f"luna_bridge_interruption_recorded=PASS partial_bytes={saved}", flush=True)

    # The LazyColumn status is at the head; do not restart and erase it.
    sizes = re.findall(r"(\d+)x(\d+)", adb("shell", "wm", "size"))
    w, h = map(int, sizes[-1])
    for step in range(7):
        if find(("Descarga rechazada:",), {APP}, prefix=True, timeout=2) is not None:
            break
        if step < 6:
            adb("shell", "input", "swipe", str(w//2), str(h*27//100), str(w//2), str(h*79//100), "450")
    else:
        raise RuntimeError(f"Luna interruption saved but header not visible; partial_bytes={saved} states={states()!r}")
    print("luna_bridge_interruption_visible=PASS", flush=True)
    size = (fixture / "Luna.apk").stat().st_size
    cut = 20 * 1024**2
    assert 0 < saved <= cut and requests() == [f"200:0:{cut}:{size}"]
    assert identity() == (7, uid) and core.read_history() == previous

    before = len(assets())
    select()
    expect_luna_request(before)
    need(("Update",), SYSTEM_INSTALL, timeout=130)
    assert requests() == [f"200:0:{cut}:{size}", f"206:{saved}:{size}:{size}"]
    assert identity() == (7, uid), "App was replaced before native consent"
    enabled = [n for n in snapshot() if n.get("package") in SYSTEM_INSTALL
               and n.get("enabled") == "true" and n.get("clickable") == "true"
               and label(n).strip().casefold() == "update"]
    assert len(enabled) == 1, "Expected one actionable Android Update button"
    tap(enabled[0])
    expect(lambda: identity() == (8, uid), "Version 8 did not update in place", timeout=65)
    done = find(("Done",), SYSTEM_INSTALL, timeout=5)
    if done is not None:
        tap(done)
    expect(lambda: states().count("Actualizado") == 1, "Verified update was not recorded", timeout=35)
    expect(lambda: "Instalación finalizada" in adb("shell", "dumpsys", "notification", "--noredact"),
           "No installation notification appeared", timeout=25)
    launch(activity(), restart=True)
    assert states().count("Descarga rechazada") == states().count("Actualizado") == 1
    exact_installed(fixture / "Luna.apk", sdk, pin)
    adb("reverse", "--remove", "tcp:8443")
    core.offline(settle_seconds=45)
    core.restart(core.installed_activity())
    assert core.read_history() == previous
    core.require_no_model_copy()
    print("luna_bridge_exact_core_native_update=PASS 7->8 bytes, consent, notification, UID and chat retained", flush=True)
