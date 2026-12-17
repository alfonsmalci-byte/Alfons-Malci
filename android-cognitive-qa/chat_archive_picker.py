"""Exercise Android's file picker with a synthetic historical chat archive."""
from core_rehearsal import APP, adb, installed_activity, offline, read_history, restart
from ui_rehearsal import DOCS, click, find, need, snapshot, tap

NAME = "Luna-chat-v1.luna"
FOLDER = "LunaRestoreQA"
RECOVERED = [
    (f"70000000-0000-4000-8000-00000000000{i}",
     f"Pregunta histórica QA {i}", f"Respuesta histórica QA {i}")
    for i in (1, 2)
]


def restore(password, status):
    click(("Opciones",), {APP})
    click(("Restaurar copia de chats",), {APP})
    need(("Restaurar copia de chats",), {APP})
    fields = [n for n in snapshot() if n.get("package")==APP and n.get("class")=="android.widget.EditText"
              and n.get("password")=="true"]
    if len(fields)!=1:
        raise RuntimeError("Expected one password dialog input")
    tap(fields[0])
    adb("shell", "input", "text", password)
    click(("Continuar",), {APP})
    target = find((NAME,), DOCS, timeout=5)
    if target is None:
        if not find((FOLDER,), DOCS, timeout=4):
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
            click(("Download", "Downloads"), DOCS)
        click((FOLDER,), DOCS)
        target = need((NAME,), DOCS)
    tap(target)
    need((status,), {APP}, timeout=45, prefix=True)
    need(("Opciones",), {APP}, timeout=10)


def main():
    if adb("shell","getprop","ro.kernel.qemu").strip()!="1" or adb("shell","getprop","ro.build.version.sdk").strip()!="35":
        raise RuntimeError("Synthetic archive check requires an Android 15 emulator")
    offline()
    activity = installed_activity()
    restart(activity)
    original = read_history()
    if not original or any(row[1] in {item[0] for item in RECOVERED} for row in original):
        raise RuntimeError("Expected existing synthetic release chat, not a restored preset")
    restore("wrongQAv1archive2026", "Contraseña incorrecta o copia de chats dañada")
    if read_history()!=original:
        raise RuntimeError("Wrong password changed history")
    print("luna_chat_v1_picker_wrong_password_no_write=PASS", flush=True)
    restore("lunaQAarchive2026", "Copia autenticada y combinada con el historial local")
    merged = read_history()
    if [tuple(row[1:]) for row in merged[:2]]!=RECOVERED or merged[2:]!=original:
        raise RuntimeError("Historical archive did not merge before existing chat in chronological order")
    restart(activity)
    if read_history()!=merged:
        raise RuntimeError("History changed after reopening")
    restore("lunaQAarchive2026", "Copia autenticada y combinada con el historial local")
    restart(activity)
    if read_history()!=merged:
        raise RuntimeError("Importing the same archive changed history")
    offline()
    print("luna_chat_v1_native_picker_merge_restart_idempotent=PASS", flush=True)


if __name__=="__main__":
    main()
