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

def version_code():
    dump = adb("shell", "dumpsys", "package", CORE)
    m = re.search(r"\bversionCode=(\d+)\b", dump)
    return int(m[1]) if m else None

def marker():
    return adb("shell", "run-as", CORE, "cat", "files/qa-preserve.txt").strip()

def retained_payloads():
    out = adb("shell", "run-as", APP, "ls", "-1", "cache/luna-large-retry", check=False)
    return [n for n in out.splitlines() if re.fullmatch(r"luna-6-[0-9a-f]{64}\.apk", n)]

def payload_requests(log):
    return [l for l in log.read_text().splitlines() if l.startswith("luna_large_response=")]

def offline_guest(core):
    # The radio toggles leave emulator pseudo-interfaces up. Keep only guest
    # loopback for TLS through adb reverse; the host namespace has no egress.
    core.qa_root('set -e; for net in /sys/class/net/*; do iface=${net##*/}; '
                 '[ "$iface" = lo ] || ip link set dev "$iface" down; done')
    core.offline(settle_seconds=45)

def main(root, log, sdk):
    assert adb("shell", "getprop", "ro.kernel.qemu").strip() == "1"
    assert adb("shell", "getprop", "ro.build.version.sdk").strip() == "35"
    real = (root / "core-real.pin").is_file()
    old_code = 4 if real else 5
    assert version_code() == old_code
    if real:
        import core_rehearsal as core
        offline_guest(core)
        seed = pathlib.Path(core.__file__).with_name("legacy_chat_seed.py")
        prior = root / "legacy-history.json"
        subprocess.run((sys.executable, str(seed), str(prior)), check=True, timeout=180)
        previous = core.read_history()
        assert len(previous) == 2, "Expected exactly two seeded historical rows"
        adb("shell", "am", "force-stop", CORE)

        def data_preserved():
            return core.read_history() == previous
    else:
        adb("shell", "run-as " + CORE + " sh -c 'mkdir -p files && printf PRIVATE-QA-2468 > files/qa-preserve.txt'")

        def data_preserved():
            return marker() == "PRIVATE-QA-2468"

    assert data_preserved()
    print("luna_large_storage_before " + adb("shell", "df", "-k", "/data").splitlines()[-1], flush=True)
    adb("shell", "appops", "set", APP, "REQUEST_INSTALL_PACKAGES", "allow")
    assert source_allowed()
    adb("shell", "pm", "grant", APP, "android.permission.POST_NOTIFICATIONS")
    home = activity()
    select(home)
    need(("Descarga rechazada:",), {APP}, prefix=True, timeout=55)
    saved = partial_size()
    assert 0 < saved <= 20 * 1024**2
    expect(lambda: "Descarga rechazada" in states(), "No interruption in history", timeout=15)
    assert len(payload_requests(log)) == 1
    adb("shell", "run-as", APP, "touch", "cache/qa-metered")
    select(home)
    need(("Descarga pausada.",), {APP}, prefix=True, timeout=35)
    expect(lambda: "Descarga pausada" in states(), "Paused status not saved", timeout=15)
    assert states().count("Descarga rechazada") == 1
    assert len(payload_requests(log)) == 1, "Pause must not make a new payload request"
    assert partial_size() == saved and data_preserved()
    adb("shell", "run-as", APP, "rm", "cache/qa-metered")
    select(home)
    need(("Update",), SYSTEM_INSTALL, timeout=130)
    assert version_code() == old_code and data_preserved()
    resumed = [l for l in payload_requests(log) if l.startswith("luna_large_response=206:")]
    expected_resume = f"luna_large_response=206:{saved}:{(root / 'Luna.apk').stat().st_size}"
    assert resumed == [expected_resume], (expected_resume, resumed)
    click(("Cancel",), SYSTEM_INSTALL, timeout=15)
    expect(lambda: "Cancelado" in states(), "Android cancellation not persisted", timeout=22)
    assert version_code() == old_code and data_preserved()
    print("luna_large_storage_cancelled " + adb("shell", "df", "-k", "/data").splitlines()[-1], flush=True)
    retained = retained_payloads()
    assert len(retained) == 1
    retained_size = int(adb("shell", "run-as", APP, "stat", "-c", "%s",
                            "cache/luna-large-retry/" + retained[0]).strip())
    assert retained_size == (root / "Luna.apk").stat().st_size
    assert len(payload_requests(log)) == 2, "Cancel must not restart this transfer"
    assert find(("Update",), SYSTEM_INSTALL, timeout=4) is None, "Cancel must not restart Android consent"
    select(home)
    click(("Update",), SYSTEM_INSTALL, timeout=130)
    expect(lambda: version_code() == 6, "Android did not update the verified fixture", timeout=55)
    expect(lambda: states().count("Actualizado") == 1, "One verified update must persist", timeout=35)
    expect(lambda: not retained_payloads(), "Completed update should release the temporary APK", timeout=15)
    assert len(payload_requests(log)) == 2, "Explicit retry should reuse the reverified local APK"
    print("luna_large_cached_retry=PASS no new payload request after cancel; cache cleared after success", flush=True)
    expect(lambda: "Instalación finalizada" in adb("shell", "dumpsys", "notification", "--noredact"),
           "No completion notification appeared", timeout=20)
    launch(home, restart=True)
    assert all(states().count(x) == 1 for x in ("Descarga rechazada", "Descarga pausada", "Cancelado", "Actualizado"))
    assert data_preserved()
    print("luna_large_storage_after " + adb("shell", "df", "-k", "/data").splitlines()[-1], flush=True)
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
    version = "1.3.0-cognitive-test" if real else VERSION
    assert re.search(r"\bversionCode=6\b", dump) and ("versionName=" + version) in dump
    if real:
        _, _, model_hash, model_size = (root / "core-real.pin").read_text().split()
        # Disable the loopback route too before executing the actual model.
        adb("reverse", "--remove", "tcp:8443")
        offline_guest(core)
        assert data_preserved()
        subprocess.run((sys.executable, core.__file__, "--direct-asset",
                        "--model-sha", model_hash, "--model-size", model_size,
                        "--expected-prior-history", str(prior)), check=True, timeout=780)
        core.require_no_model_copy()
        print("luna_reviewed_neural_apk_via_installer=PASS real v4 synthetic rows, exact v6 APK, offline follow-up after restart and no second model copy", flush=True)
    print("luna_android_large_update=PASS cut, metered-policy pause, exact 206, cancel, consent, retained data and history, notification, SHA-256 and disposable signer", flush=True)

if __name__ == "__main__":
    main(*(pathlib.Path(x) for x in sys.argv[1:]))
