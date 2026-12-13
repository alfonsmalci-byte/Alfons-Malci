#!/usr/bin/env python3
"""Real Android 15 SAF rehearsal for LUNA Files. Only synthetic fixture data."""
import argparse
import base64
import hashlib
import pathlib
import re
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "android-installer-qa"))
from ui_rehearsal import DOCS, adb, click, find, label, launch, need, snapshot, tap

APP = "org.luna.files"
PARENT = "/sdcard/Documents/LunaFilesQA"
ROOT = PARENT + "/Scope"
OUTSIDE = PARENT + "/Outside"
OWNED = {APP}
DATA = {
    ROOT + "/one/alpha.txt": b"identical duplicate bytes\n",
    ROOT + "/two/beta.txt": b"identical duplicate bytes\n",
    ROOT + "/one/common.txt": b"here but not there\n",
    ROOT + "/two/common.txt": b"there but not here\n",
    ROOT + "/one/payload.txt": b"copy/backup reversible fixture\n",
    ROOT + "/one/delete-probe.txt": b"cancel verifies original remains\n",
    ROOT + "/one/restore-probe.txt": b"confirmed trash and safe restoration fixture\n",
    ROOT + "/one/visual.png": base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+a0wAAAABJRU5ErkJggg=="),
    ROOT + "/stable.txt": b"scope root is not the whole volume\n",
    OUTSIDE + "/private-qa-sentinel.txt": b"out-of-scope marker stays unchanged\n",
}


def adb_bytes(*args):
    out = subprocess.run(("adb", *args), capture_output=True, timeout=30)
    return out.stdout if out.returncode == 0 else None


def physical_digest(path):
    body = adb_bytes("exec-out", "cat", path)
    return None if body is None else hashlib.sha256(body).hexdigest()


def expected(path):
    return hashlib.sha256(DATA[path]).hexdigest()


def folders_and_fixtures():
    adb("shell", "mkdir", "-p", ROOT + "/one", ROOT + "/two", ROOT + "/copies", OUTSIDE)
    with tempfile.TemporaryDirectory(prefix="luna-files-fixtures-") as directory:
        for i, (path, body) in enumerate(DATA.items()):
            file = pathlib.Path(directory) / str(i)
            file.write_bytes(body)
            adb("push", str(file), path)
            if physical_digest(path) != expected(path):
                raise RuntimeError("Synthetic fixture bytes changed during staging")


def app_activity():
    info = adb("shell", "cmd", "package", "resolve-activity", "--brief", "-a",
               "android.intent.action.MAIN", "-c", "android.intent.category.LAUNCHER",
               "-p", APP).strip().splitlines()[-1]
    if not info.startswith(APP + "/"):
        raise RuntimeError("LUNA Files is not a launchable installed app")
    return info


def own_text(*labels, timeout=15, prefix=False):
    return need(labels, OWNED, timeout=timeout, prefix=prefix)


def app_click(*labels, timeout=18):
    click(labels, OWNED, timeout=timeout)


def not_visible(*labels, timeout=2):
    if find(labels, OWNED, timeout=timeout) is not None:
        raise RuntimeError("Unexpected visible item allegedly out of scope: " + repr(labels))


def scope_picker(destination=None):
    inside = find(("Files in Scope",), DOCS, timeout=3)
    if inside is None and destination and find((destination,), DOCS, timeout=3) is not None:
        click((destination,), DOCS)
        click(("Use this folder",), DOCS)
        click(("Allow",), DOCS)
        return
    if inside is not None:
        if destination:
            click((destination,), DOCS)
        click(("Use this folder",), DOCS)
        click(("Allow",), DOCS)
        return
    if not find(("LunaFilesQA",), DOCS, timeout=3):
        click(("Show roots", "Open navigation drawer"), DOCS)
        product = adb("shell", "getprop", "ro.product.model").strip()
        root = find((product, "Internal storage", "This device"), DOCS, timeout=6)
        if root is None:
            adb("shell", "input", "keyevent", "4")
            click(("More options",), DOCS)
            click(("Show internal storage",), DOCS)
            click(("Show roots", "Open navigation drawer"), DOCS)
            root = need((product, "Internal storage", "This device"), DOCS)
        tap(root)
        click(("Documents",), DOCS)
    click(("LunaFilesQA",), DOCS)
    click(("Scope",), DOCS)
    if destination:
        click((destination,), DOCS)
    click(("Use this folder",), DOCS)
    click(("Allow",), DOCS)


def by_contains(fragment, *, timeout=10):
    until = time.monotonic() + timeout
    while time.monotonic() < until:
        for n in snapshot():
            if n.get("package") == APP and fragment.casefold() in label(n).casefold():
                return n
        time.sleep(0.35)
    raise RuntimeError(f"Synthetic UI did not expose {fragment!r}")


def synthetic_trace():
    return sorted({label(n)[:160] for n in snapshot() if n.get("package") in OWNED and label(n)})[:45]


def input_ascii(value):
    if not re.fullmatch(r"[a-zA-Z0-9._-]+", value):
        raise RuntimeError("Unsafe synthetic input")
    adb("shell", "input", "text", value)


def scroll_main_once():
    sizes = re.findall(r"(\d+)x(\d+)", adb("shell", "wm", "size"))
    if not sizes:
        raise RuntimeError("Cannot determine disposable emulator display size")
    w, h = map(int, sizes[-1])
    adb("shell", "input", "swipe", str(w//2), str(h*75//100), str(w//2), str(h*47//100), "350")


def visible_click(*labels):
    n = find(labels, OWNED, timeout=4)
    if n is None:
        scroll_main_once()
        n = own_text(*labels)
    tap(n)


def assert_fixture_unchanged(*paths):
    for p in paths:
        if physical_digest(p) != expected(p):
            raise RuntimeError("Original synthetic file unexpectedly modified: " + p.rsplit("/", 1)[-1])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scope-only", action="store_true")
    args = parser.parse_args()
    if (adb("shell", "getprop", "ro.kernel.qemu").strip() != "1"
            or adb("shell", "getprop", "ro.build.version.sdk").strip() != "35"):
        raise RuntimeError("Only runs on the isolated Android 15 emulator")
    adb("shell", "input", "keyevent", "82")
    for scale in ("window_animation_scale", "transition_animation_scale", "animator_duration_scale"):
        adb("shell", "settings", "put", "global", scale, "0")
    folders_and_fixtures()
    activity = app_activity()
    launch(activity)
    try:
        cases(activity, args)
    except Exception:
        print("luna_files_bounded_synthetic_ui=" + repr(synthetic_trace()), flush=True)
        raise


def reset(activity):
    launch(activity, restart=True)
    visible_click("Explorar")
    own_text("one")
    own_text("two")
    not_visible("Outside", "private-qa-sentinel.txt")


def open_file(activity, filename):
    reset(activity)
    visible_click("one")
    visible_click(filename)


def search_one_folder():
    app_click("one")
    n = find(("Buscar nombres",), OWNED, timeout=5)
    if n is not None:
        tap(n)
    until = time.monotonic() + 10
    edit = None
    while time.monotonic() < until:
        edit = next((node for node in snapshot() if node.get("package") == APP and
                     (node.get("class") == "android.widget.EditText" or
                      "buscar nombres" in label(node).casefold())), None)
        if edit is not None:
            break
        time.sleep(0.3)
    if edit is None:
        raise RuntimeError("No accessible file-name search field")
    tap(edit)
    input_ascii("payload")
    adb("shell", "input", "keyevent", "4")
    own_text("payload.txt")
    not_visible("common.txt", "private-qa-sentinel.txt")


def choose_dest(name):
    n = find(("Elegir destino",), OWNED, timeout=4)
    if n is not None:
        tap(n)
    scope_picker(name)


def wait_digest(path, desired, timeout=15):
    until = time.monotonic() + timeout
    while time.monotonic() < until:
        if physical_digest(path) == desired:
            return
        time.sleep(0.35)
    raise RuntimeError("Expected file bytes were not observed: " + path.rsplit("/", 1)[-1])


def cases(activity, args):
    app_click("Elegir carpeta")
    scope_picker()
    own_text("one")
    own_text("two")
    not_visible("Outside", "private-qa-sentinel.txt")
    print("luna_files_real_saf_tree_explicit_scope=PASS", flush=True)

    search_one_folder()
    reset(activity)
    app_click("one")
    visible_click("Imágenes")
    own_text("visual.png")
    not_visible("payload.txt")
    print("luna_files_browse_search_filter_and_persist_saf_after_force_stop=PASS", flush=True)
    if args.scope_only:
        return

    open_file(activity, "payload.txt")
    visible_click("Copiar")
    choose_dest("copies")
    confirm = find(("Copiar aquí",), OWNED, timeout=3)
    if confirm is not None:
        tap(confirm)
    wait_digest(ROOT + "/copies/payload.txt", expected(ROOT + "/one/payload.txt"))
    assert_fixture_unchanged(ROOT + "/one/payload.txt", OUTSIDE + "/private-qa-sentinel.txt")
    print("luna_files_copy_keeps_original_and_exact_bytes=PASS", flush=True)

    open_file(activity, "common.txt")
    visible_click("Copiar")
    choose_dest("two")
    confirm = find(("Copiar aquí",), OWNED, timeout=3)
    if confirm is not None:
        tap(confirm)
    time.sleep(2)
    assert_fixture_unchanged(ROOT + "/one/common.txt", ROOT + "/two/common.txt")
    not_visible("Sobrescribir", "Reemplazar")
    print("luna_files_copy_collision_does_not_overwrite=PASS", flush=True)

    reset(activity)
    visible_click("Buscar duplicados")
    own_text("alpha.txt")
    own_text("beta.txt")
    not_visible("common.txt")
    print("luna_files_duplicate_group_matches_hash_not_filename=PASS", flush=True)

    open_file(activity, "delete-probe.txt")
    visible_click("Enviar a papelera")
    own_text("Quitar original")
    assert_fixture_unchanged(ROOT + "/one/delete-probe.txt")
    visible_click("Cancelar")
    assert_fixture_unchanged(ROOT + "/one/delete-probe.txt")
    print("luna_files_trash_keeps_original_until_explicit_consent=PASS", flush=True)

    open_file(activity, "restore-probe.txt")
    visible_click("Enviar a papelera")
    own_text("Quitar original")
    assert_fixture_unchanged(ROOT + "/one/restore-probe.txt")
    visible_click("Quitar original")
    wait_digest(ROOT + "/one/restore-probe.txt", None)
    launch(activity, restart=True)
    visible_click("Papelera y copias")
    visible_click("restore-probe.txt")
    visible_click("Restaurar copia")
    choose_dest("copies")
    confirm = find(("Restaurar aquí",), OWNED, timeout=3)
    if confirm is not None:
        tap(confirm)
    wait_digest(ROOT + "/copies/restore-probe.txt", expected(ROOT + "/one/restore-probe.txt"))
    assert_fixture_unchanged(OUTSIDE + "/private-qa-sentinel.txt", ROOT + "/one/delete-probe.txt")
    print("luna_files_verified_trash_restores_identical_bytes_after_restart=PASS", flush=True)


if __name__ == "__main__":
    main()
