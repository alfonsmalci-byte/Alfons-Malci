#!/usr/bin/env python3
"""Real Android 15 SAF rehearsal for LUNA Files. Only synthetic fixture data."""
import argparse
import base64
import hashlib
import pathlib
import re
import shlex
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "android-installer-qa"))
from ui_rehearsal import DOCS, adb, click, find, label, need, snapshot, tap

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


def physical_digest(path):
    if not path.startswith(PARENT + "/"):
        raise RuntimeError("Integrity check must stay inside our synthetic fixture tree")
    target = shlex.quote(path)
    response = adb("shell", f"if [ -f {target} ]; then sha256sum {target}; else echo __LUNA_QA_ABSENT__; fi").strip()
    if response == "__LUNA_QA_ABSENT__":
        return None
    match = re.fullmatch(r"([a-f0-9]{64})\s+.+", response)
    if not match:
        raise RuntimeError("Emulator did not report a real synthetic file digest")
    return match[1]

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


def launch(activity, *, restart=False):
    if restart:
        adb("shell", "am", "force-stop", APP)
    adb("shell", "am", "start", "-W", "-n", activity)


def app_activity():
    info = adb("shell", "cmd", "package", "resolve-activity", "--brief", "-a",
               "android.intent.action.MAIN", "-c", "android.intent.category.LAUNCHER",
               "-p", APP).strip().splitlines()[-1]
    if not info.startswith(APP + "/"):
        raise RuntimeError("LUNA Files is not a launchable installed app")
    return info


def app_find(labels, *, timeout=4, prefix=False):
    end = time.monotonic() + timeout
    expected_labels = tuple(x.casefold() for x in labels)
    while time.monotonic() < end:
        for node in snapshot():
            if node.get("package") != APP or node.get("enabled") == "false":
                continue
            value = label(node).strip().casefold()
            head = value.splitlines()[0] if value else ""
            if ((prefix and value.startswith(expected_labels)) or
                    (not prefix and (value in expected_labels or head in expected_labels))):
                return node
        time.sleep(0.25)
    return None


def own_text(*labels, timeout=15, prefix=False):
    result = app_find(labels, timeout=min(timeout, 4), prefix=prefix)
    if result is not None:
        return result
    for direction in ("down", "down", "up", "up", "up"):
        scroll_main_once(direction)
        result = app_find(labels, timeout=4, prefix=prefix)
        if result is not None:
            return result
    raise RuntimeError(f"Missing visible Files control {labels!r}; synthetic UI: {synthetic_trace()}")


def app_click(*labels, timeout=18):
    tap(own_text(*labels, timeout=timeout))

def not_visible(*labels, timeout=2):
    if find(labels, OWNED, timeout=timeout) is not None:
        raise RuntimeError("Unexpected visible item allegedly out of scope: " + repr(labels))


def scope_picker(destination=None):
    # The system remembers our previous destination. Move back just one known
    # synthetic level if a sibling destination is needed; do not assume a root drawer.
    if destination:
        active_child = next((name for name in ("one", "two", "copies")
                             if find(("Files in " + name,), DOCS, timeout=2) is not None), None)
        if active_child and active_child != destination:
            crumb = find(("Scope",), DOCS, timeout=4)
            if crumb is not None:
                tap(crumb)
            if find(("Files in Scope",), DOCS, timeout=4) is None:
                still_in_child = find(("Files in " + active_child,), DOCS, timeout=3)
                if still_in_child is not None:
                    adb("shell", "input", "keyevent", "4")
            need(("Files in Scope",), DOCS, timeout=12)
    inside = find(("Files in Scope",), DOCS, timeout=3)
    at_dest = destination and find(("Files in " + destination,), DOCS, timeout=3)
    if at_dest:
        pass
    elif inside is not None:
        if destination:
            click((destination,), DOCS)
    else:
        direct_dest = find((destination,), DOCS, timeout=3) if destination else None
        if direct_dest is not None:
            tap(direct_dest)
        else:
            folder = find(("LunaFilesQA",), DOCS, timeout=3)
            if folder is None:
                # The ACTION_OPEN_DOCUMENT_TREE selector often starts already on
                # internal storage (without a drawer icon); walk Documents directly.
                documents = find(("Documents",), DOCS, timeout=5)
                if documents is None:
                    click(("Show roots", "Open navigation drawer"), DOCS)
                    product = adb("shell", "getprop", "ro.product.model").strip()
                    root = find((product, "Internal storage", "This device"), DOCS, timeout=5)
                    if root is None:
                        adb("shell", "input", "keyevent", "4")
                        click(("More options",), DOCS)
                        click(("Show internal storage",), DOCS)
                        click(("Show roots", "Open navigation drawer"), DOCS)
                        root = need((product, "Internal storage", "This device"), DOCS)
                    tap(root)
                    documents = need(("Documents",), DOCS)
                tap(documents)
                folder = need(("LunaFilesQA",), DOCS)
            tap(folder)
            click(("Scope",), DOCS)
            if destination:
                click((destination,), DOCS)
    click(("Use this folder",), DOCS)
    approval = find(("Allow",), DOCS, timeout=8)
    if approval is not None:
        tap(approval)
    elif not destination:
        raise RuntimeError("Initial Android provider did not expose explicit tree-access Allow")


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


def scroll_main_once(direction="down"):
    sizes = re.findall(r"(\d+)x(\d+)", adb("shell", "wm", "size"))
    if not sizes:
        raise RuntimeError("Cannot determine disposable emulator display size")
    w, h = map(int, sizes[-1])
    y1, y2 = (76, 35) if direction == "down" else (35, 76)
    adb("shell", "input", "swipe", str(w//2), str(h*y1//100), str(w//2), str(h*y2//100), "400")


def visible_click(*labels):
    tap(own_text(*labels))


def assert_fixture_unchanged(*paths):
    for p in paths:
        if physical_digest(p) != expected(p):
            raise RuntimeError("Original synthetic file unexpectedly modified: " + p.rsplit("/", 1)[-1])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scope-only", action="store_true")
    parser.add_argument("--trash-only", action="store_true")
    parser.add_argument("--inspect-apk", type=pathlib.Path)
    parser.add_argument("--inspect-signer")
    args = parser.parse_args()
    if (adb("shell", "getprop", "ro.kernel.qemu").strip() != "1"
            or adb("shell", "getprop", "ro.build.version.sdk").strip() != "35"):
        raise RuntimeError("Only runs on the isolated Android 15 emulator")
    adb("shell", "input", "keyevent", "82")
    for scale in ("window_animation_scale", "transition_animation_scale", "animator_duration_scale"):
        adb("shell", "settings", "put", "global", scale, "0")
    folders_and_fixtures()
    if args.inspect_apk:
        if not re.fullmatch(r"[a-f0-9]{64}", args.inspect_signer or ""):
            raise RuntimeError("Need independently verified synthetic APK signer to run inspection")
        adb("push", str(args.inspect_apk), ROOT + "/one/QA-signed.apk")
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
    visible_click("Buscar")
    own_text("1 nombres encontrados", prefix=True)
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


def restore_named(name, destination):
    file = find((name,), OWNED, timeout=6)
    if file is None:
        scroll_main_once()
        file = own_text(name)
    def rect(n):
        return list(map(int, re.findall(r"\d+", n.get("bounds", ""))))
    name_rect = rect(file)
    for _ in range(2):
        buttons = [n for n in snapshot() if n.get("package")==APP and
                   label(n)=="Restaurar copia" and n.get("enabled")!="false"]
        positions = [(rect(n),n) for n in buttons if len(rect(n))==4]
        below = [(b[1], n) for b,n in positions if b[1] >= name_rect[1]]
        if below:
            tap(min(below, key=lambda a:a[0])[1])
            choose_dest(destination)
            return
        scroll_main_once()
        name_rect = rect(own_text(name))
    raise RuntimeError("No accessible restoration control for " + name)


def cases(activity, args):
    app_click("Elegir carpeta")
    scope_picker()
    own_text("Carpeta autorizada: Scope")
    not_visible("Outside", "private-qa-sentinel.txt")
    print("luna_files_real_saf_tree_explicit_scope=PASS", flush=True)
    if args.trash_only:
        trash_flow(activity)
        return

    open_file(activity, "payload.txt")
    visible_click("Copiar")
    choose_dest("copies")
    own_text("Copia verificada: payload.txt")
    wait_digest(ROOT + "/copies/payload.txt", expected(ROOT + "/one/payload.txt"))
    assert_fixture_unchanged(ROOT + "/one/payload.txt", OUTSIDE + "/private-qa-sentinel.txt")
    print("luna_files_copy_keeps_original_and_exact_bytes=PASS", flush=True)

    reset(activity)
    search_one_folder()
    reset(activity)
    app_click("one")
    visible_click("Imágenes")
    visible = find(("visual.png",), OWNED, timeout=6)
    if visible is None:
        scroll_main_once()
        own_text("visual.png")
    not_visible("payload.txt")
    print("luna_files_browse_search_filter_and_persist_saf_after_force_stop=PASS", flush=True)
    if args.scope_only:
        return

    reset(activity)
    visible_click("Buscar duplicados")
    own_text("2 grupos", prefix=True)
    own_text("alpha.txt ·", prefix=True)
    own_text("beta.txt ·", prefix=True)
    if find(("common.txt ·",), OWNED, prefix=True, timeout=3) is not None:
        raise RuntimeError("Equal names with different bytes were incorrectly labeled duplicates")
    assert_fixture_unchanged(ROOT + "/one/alpha.txt", ROOT + "/two/beta.txt",
                             ROOT + "/one/common.txt", ROOT + "/two/common.txt")
    print("luna_files_duplicate_group_matches_hash_not_filename_without_mutating_sources=PASS", flush=True)

    if args.inspect_apk:
        reset(activity)
        app_click("one")
        visible_click("QA-signed.apk")
        visible_click("Inspeccionar")
        name_node = find(("Paquete: org.luna.files",), OWNED, timeout=7)
        if name_node is None:
            scroll_main_once()
            own_text("Paquete: org.luna.files")
        try:
            by_contains(args.inspect_signer, timeout=5)
        except RuntimeError:
            scroll_main_once()
            by_contains(args.inspect_signer)
        print("luna_files_apk_inspection_matches_real_android_package_and_sdk_certificate=PASS", flush=True)

    open_file(activity, "common.txt")
    visible_click("Copiar")
    choose_dest("two")
    own_text("Ya existe un elemento con ese nombre. No se sobrescribió.")
    assert_fixture_unchanged(ROOT + "/one/common.txt", ROOT + "/two/common.txt")
    not_visible("Sobrescribir", "Reemplazar")
    print("luna_files_copy_collision_does_not_overwrite=PASS", flush=True)

    open_file(activity, "payload.txt")
    visible_click("Guardar copia")
    own_text("Copia interna comprobada.")
    assert_fixture_unchanged(ROOT + "/one/payload.txt")
    launch(activity, restart=True)
    visible_click("Papelera y copias")
    restore_named("payload.txt", "two")
    own_text("Copia restaurada y verificada: payload.txt")
    wait_digest(ROOT + "/two/payload.txt", expected(ROOT + "/one/payload.txt"))
    assert_fixture_unchanged(ROOT + "/one/payload.txt", OUTSIDE + "/private-qa-sentinel.txt")
    print("luna_files_backup_restores_identical_bytes_without_removing_original=PASS", flush=True)

    trash_flow(activity)


def trash_flow(activity):
    open_file(activity, "delete-probe.txt")
    visible_click("Enviar a papelera")
    own_text("¿Quitar original?")
    assert_fixture_unchanged(ROOT + "/one/delete-probe.txt")
    visible_click("Conservar original")
    own_text("Se conservó el original y la copia.")
    assert_fixture_unchanged(ROOT + "/one/delete-probe.txt")
    print("luna_files_trash_keeps_original_until_explicit_consent=PASS", flush=True)

    open_file(activity, "restore-probe.txt")
    visible_click("Enviar a papelera")
    own_text("¿Quitar original?")
    assert_fixture_unchanged(ROOT + "/one/restore-probe.txt")
    visible_click("Quitar original")
    own_text("Original retirado.", prefix=True)
    wait_digest(ROOT + "/one/restore-probe.txt", None)
    print("luna_files_trash_confirmed_original_absent_in_synthetic_scope=PASS", flush=True)
    launch(activity, restart=True)
    visible_click("Papelera y copias")
    restore_named("restore-probe.txt", "copies")
    own_text("Copia restaurada y verificada: restore-probe.txt")
    wait_digest(ROOT + "/copies/restore-probe.txt", expected(ROOT + "/one/restore-probe.txt"))
    assert_fixture_unchanged(OUTSIDE + "/private-qa-sentinel.txt", ROOT + "/one/delete-probe.txt")
    print("luna_files_verified_trash_restores_identical_bytes_after_restart=PASS", flush=True)

if __name__ == "__main__":
    main()
