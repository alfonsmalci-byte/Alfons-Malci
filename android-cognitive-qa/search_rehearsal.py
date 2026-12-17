"""Exact route check against the actual signed-release native UI, offline."""
import re
import time

from core_rehearsal import (
    adb, infer, installed_activity, offline, read_history, require_no_model_copy, restart, send,
)
from ui_rehearsal import need

APP = "org.luna.autonoma"
TOOL = "Herramienta local · guardado en este móvil"
NO_LINK = re.compile(r"https?://|www\.|youtu\.be/|youtube\.com/", re.IGNORECASE)


def verify_tool(prompt, expected, before):
    send(prompt)
    end = time.monotonic() + 30
    while time.monotonic() < end:
        saved = read_history()
        if len(saved) > len(before):
            break
        time.sleep(0.35)
    else:
        raise RuntimeError("Lookup request did not write the local capability response")
    need((TOOL,), {APP})
    if len(saved)!=len(before)+1 or saved[:-1]!=before or saved[-1][2]!=prompt:
        raise RuntimeError("Lookup fixture replaced or appended to the wrong turn")
    reply = saved[-1][3]
    if not reply.startswith(expected) or NO_LINK.search(reply):
        raise RuntimeError("Lookup fixture did not acknowledge the missing verified result")
    return saved


def main():
    if adb("shell","getprop","ro.kernel.qemu").strip()!="1" or adb("shell","getprop","ro.build.version.sdk").strip()!="35":
        raise RuntimeError("Synthetic route check requires Android 15 emulated")
    offline()
    activity=installed_activity()
    restart(activity)
    rows=read_history()
    if not rows:
        raise RuntimeError("Expected persisted synthetic chat history")
    for prompt in (
        "Pasame un video de YouTube sobre cambiar una rueda",
        "Hay algun video en YouTube sobre cambiar una rueda?",
        "Enviame el enlace en YouTube",
    ):
        rows=verify_tool(prompt,"No he hecho esa búsqueda.",rows)
    restart(activity)
    if read_history()!=rows:
        raise RuntimeError("Missing web route result after restart")
    rows=verify_tool("Y el enlace?","No tengo un enlace verificado",rows)
    control=infer("Explica que es YouTube en una frase",135,diagnose=True)
    if len(control)!=len(rows)+1 or control[:-1]!=rows or control[-1][3].startswith("No he hecho esa búsqueda"):
        raise RuntimeError("Explanation was wrongly treated as a lookup")
    restart(activity)
    if read_history()!=control:
        raise RuntimeError("Result changed after reopening")
    require_no_model_copy()
    offline()
    print("luna_signed_release_web_intents_no_fabricated_link=PASS",flush=True)


if __name__=="__main__":
    main()
