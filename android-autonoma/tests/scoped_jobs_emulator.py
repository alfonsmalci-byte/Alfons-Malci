#!/usr/bin/env python3
"""Exercise the actual scoped job dialogs, in a disposable offline Android 15 emulator."""
import re
import shlex
import subprocess
import time

from core_rehearsal import APP, PRIVATE, adb, installed_activity, offline, qa_root, read_history, restart
from ui_rehearsal import click, label, need, snapshot, tap

TITLE = "Trabajo QA"
A = "Encargo 1 · " + TITLE
B = "Encargo 2 · " + TITLE


def edit_field(old, new):
    node = need((old,), {APP})
    if node.get("class") != "android.widget.EditText":
        raise RuntimeError("Not the expected private editor")
    tap(node)
    if old not in ("Nombre del encargo", "AAAA-MM-DD", "Importe y moneda, por ejemplo 80 EUR"):
        adb("shell", "input", "keyevent", "123")
        for _ in old:
            adb("shell", "input", "keyevent", "67")
    adb("shell", "input text " + shlex.quote(new.replace(" ", "%s")))
    need((new,), {APP})
    ime = adb("shell", "dumpsys", "input_method")
    if "mInputShown=true" in ime or "mIsInputViewShown=true" in ime:
        adb("shell", "input", "keyevent", "4")
        time.sleep(0.7)


def open_list():
    click(("Opciones",), {APP})
    click(("Encargos privados",), {APP})
    need(("Encargos privados",), {APP})


def create():
    click(("Nuevo encargo",), {APP})
    edit_field("Nombre del encargo", TITLE)
    click(("Crear encargo",), {APP})
    need(("Encargos privados",), {APP})


def edit(row, old, new, *, cancel=False):
    click((row,), {APP})
    edit_field(old, new)
    click(("Revisar cambio",), {APP})
    need(("Confirmar dato del encargo",), {APP})
    click(("Cancelar" if cancel else "Confirmar",), {APP})


def verify_summary(expected):
    limit = time.monotonic() + 24
    while time.monotonic() < limit:
        for node in snapshot():
            if node.get("package") == APP and label(node).split() == expected.split():
                return
        time.sleep(0.35)
    raise RuntimeError("Private summary did not match the confirmed fixture")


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
    restart(activity)
    history = read_history()
    open_list()
    create()
    create()
    need((A,), {APP})
    need((B,), {APP})
    click((A,), {APP})
    edit("Fecha: Sin confirmar", "AAAA-MM-DD", "2027-01-05")
    need(("Fecha: 2027-01-05",), {APP})
    edit("Precio: Sin confirmar", "Importe y moneda, por ejemplo 80 EUR", "80 EUR")
    need(("Precio: 80 EUR",), {APP})
    edit("Fecha: 2027-01-05", "2027-01-05", "2027-01-08")
    need(("Fecha: 2027-01-08",), {APP})
    click(("Volver",), {APP})
    click((B,), {APP})
    edit("Fecha: Sin confirmar", "AAAA-MM-DD", "2027-01-07")
    need(("Fecha: 2027-01-07",), {APP})
    edit("Precio: Sin confirmar", "Importe y moneda, por ejemplo 80 EUR", "50 USD", cancel=True)
    need(("Precio: Sin confirmar",), {APP})

    restart(activity)
    open_list()
    click((A,), {APP})
    need(("Fecha: 2027-01-08",), {APP})
    need(("Precio: 80 EUR",), {APP})
    click(("Ver resumen",), {APP})
    need(("Resumen del encargo 1",), {APP})
    verify_summary("Encargo: Trabajo QA\nFecha: 2027-01-08\nPrecio: 80 EUR\n\n"
          "Sin confirmar: Cantidad, Estado, Notas\n\nResumen privado. No se ha enviado.")
    # Select a confirmed note as a canary that must never appear in the export.
    click(("Cerrar resumen",), {APP})
    edit("Notas: Sin confirmar", "Notas", "QA-DO-NOT-EXPORT")
    need(("Notas: QA-DO-NOT-EXPORT",), {APP})
    click(("Ver resumen",), {APP})
    before=qa_root("if test -d /sdcard/Download/Luna; then ls -1 /sdcard/Download/Luna; fi")
    click(("Guardar ficha",), {APP})
    need(("Guardar ficha en Descargas",), {APP})
    click(("Cancelar",), {APP})
    need(("Resumen del encargo 1",), {APP})
    if qa_root("if test -d /sdcard/Download/Luna; then ls -1 /sdcard/Download/Luna; fi")!=before:
        raise RuntimeError("Cancel left a public work export")
    click(("Guardar ficha",), {APP})
    click(("Guardar en el móvil",), {APP})
    need(("Ficha guardada",), {APP})
    names=qa_root("ls -1 /sdcard/Download/Luna").splitlines()
    new=[name for name in names if name not in before.splitlines()]
    import re
    if len(new)!=1 or not re.fullmatch(r"Luna-Encargo-[0-9a-f-]{36}[.]txt",new[0]):
        raise RuntimeError("Expected one new non-personal filename")
    raw=subprocess.run(("adb","exec-out","su","0","cat","/sdcard/Download/Luna/"+new[0]),
                       capture_output=True,timeout=10,check=True).stdout
    if raw!="Ficha de encargo\nEncargo: Trabajo QA\nFecha: 2027-01-08\nPrecio: 80 EUR\n".encode("utf-8"):
        raise RuntimeError("Export includes stale, unconfirmed, or unselected fields")
    print("luna_private_job_native_artifact_confirm_cancel_exact=PASS",flush=True)
    click(("Volver al resumen",), {APP})
    click(("Cerrar resumen",), {APP})
    click(("Volver",), {APP})
    click((B,), {APP})
    need(("Fecha: 2027-01-07",), {APP})
    need(("Precio: Sin confirmar",), {APP})
    click(("Ver resumen",), {APP})
    need(("Resumen del encargo 2",), {APP})
    verify_summary("Encargo: Trabajo QA\nFecha: 2027-01-07\n\n"
          "Sin confirmar: Precio, Cantidad, Estado, Notas\n\nResumen privado. No se ha enviado.")
    if read_history()!=history:
        raise RuntimeError("Saving private job fields wrote to chat")
    persisted=subprocess.run(("adb","exec-out","su","0","cat",PRIVATE+"/no_backup/luna-private-jobs.v1"),
                              capture_output=True,timeout=15,check=True).stdout
    if len(persisted)<=46 or any(s in persisted for s in (TITLE.encode(), b"80 EUR", b"2027-01-08")):
        raise RuntimeError("App-native job book has no encrypted fixture")
    offline()
    print("luna_private_jobs_native_same_title_correction_cancelled_price_restart_private_file=PASS",flush=True)


if __name__=="__main__":
    main()
