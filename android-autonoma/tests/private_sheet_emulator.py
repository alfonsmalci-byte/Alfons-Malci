#!/usr/bin/env python3
"""Real Android 15 private sheet: use a throwaway emulator and no model."""
import re
import shlex
import subprocess
import time

from core_rehearsal import (
    APP, PRIVATE, adb, check_private_facts, installed_activity, offline, qa_root, read_history, restart,
)
from ui_rehearsal import click, label, need, snapshot, tap


def fact_bytes():
    return subprocess.run(("adb", "exec-out", "su", "0", "cat",
                           PRIVATE + "/no_backup/luna-confirmed-facts.v1"),
                          capture_output=True, timeout=15, check=True).stdout


def hide_keyboard():
    ime = adb("shell", "dumpsys", "input_method")
    if "mInputShown=true" in ime or "mIsInputViewShown=true" in ime:
        adb("shell", "input", "keyevent", "4")
        time.sleep(0.7)


def open_sheet():
    click(("Opciones",), {APP})
    click(("Datos privados confirmados",), {APP})
    click(("Consultar ficha privada",), {APP})
    need(("Ficha privada",), {APP})


def assert_exact_sheet(activity, expected_bytes, expected_history):
    restart(activity)
    open_sheet()
    editor = need(("Una etiqueta por línea, hasta seis",), {APP})
    tap(editor)
    adb("shell", "input text " + shlex.quote("CasoQA67"))
    adb("shell", "input", "keyevent", "66")
    adb("shell", "input text " + shlex.quote("DatoAusente91"))
    expected_input = "CasoQA67\nDatoAusente91"
    hide_keyboard()
    fields = [n for n in snapshot() if n.get("package") == APP and
              n.get("class") == "android.widget.EditText" and label(n) == expected_input]
    if len(fields) != 1:
        raise RuntimeError("Two distinct labels did not stay in one private editor")
    click(("Consultar ficha",), {APP})
    rendered = "CasoQA67\nDato confirmado: Correccion842\n\nDatoAusente91\nSin dato confirmado"
    need((rendered,), {APP})
    if fact_bytes() != expected_bytes or read_history() != expected_history:
        raise RuntimeError("The sheet wrote the private store or changed the chat history")
    click(("Cerrar",), {APP})
    # Reopen the sheet via the still-open private facts panel; no retained UI result.
    click(("Consultar ficha privada",), {APP})
    need(("Una etiqueta por línea, hasta seis",), {APP})
    need(("Solo muestra datos confirmados.",), {APP}, prefix=True)
    print("luna_private_sheet_native_reopen_corrected_and_absent_no_history_or_store_write=PASS", flush=True)


def main():
    if (adb("shell", "getprop", "ro.kernel.qemu").strip() != "1"
            or adb("shell", "getprop", "ro.build.version.sdk").strip() != "35"):
        raise RuntimeError("Only runs on the disposable Android 15 emulator")
    adb("shell", "cmd", "connectivity", "airplane-mode", "enable")
    adb("shell", "svc", "wifi", "disable")
    adb("shell", "svc", "data", "disable")
    for iface in re.findall(r"^\d+:\s+([^@:\s]+)(?:@[^:\s]+)?:", qa_root("ip -o link show"), re.M):
        if iface != "lo":
            if not re.fullmatch(r"[a-zA-Z0-9._-]+", iface):
                raise RuntimeError("Unexpected interface name in disposable emulator")
            qa_root("ip link set dev " + shlex.quote(iface) + " down")
    offline(settle_seconds=60)
    adb("shell", "input", "keyevent", "82")
    for scale in ("window_animation_scale", "transition_animation_scale", "animator_duration_scale"):
        adb("shell", "settings", "put", "global", scale, "0")
    activity = installed_activity()
    check_private_facts(activity)
    assert_exact_sheet(activity,fact_bytes(),read_history())
    offline()


if __name__ == "__main__":
    main()
