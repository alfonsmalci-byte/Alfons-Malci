"""Stop actual offline llama.cpp generation through the Android UI, then retry."""
import time
from core_rehearsal import (APP, FIRST, MODEL, adb, click, edit, installed_activity, label,
                            need, offline, read_history, require_no_model_copy, restart, send)

STOP="Detener respuesta local"
CANCELLED="Respuesta local detenida. El borrador sigue aquí."

def main():
    assert adb("shell","getprop","ro.kernel.qemu").strip()=="1"
    assert adb("shell","getprop","ro.build.version.sdk").strip()=="35"
    offline(20)
    activity=installed_activity()
    restart(activity)
    need(("Hola. Soy Luna.",), {APP}, timeout=25, prefix=True)
    before=read_history()
    assert before==[]
    send(FIRST)
    need(("Generando con el modelo local",),{APP},timeout=120,prefix=True)
    start=time.monotonic()
    click((STOP,),{APP})
    need((CANCELLED,),{APP},timeout=45)
    elapsed=time.monotonic()-start
    assert label(edit()).strip()==FIRST, "Cancellation changed the draft"
    assert read_history()==before, "Cancellation created a conversation row"
    require_no_model_copy()
    print(f"LUNA_NATIVE_CANCEL_PRESERVED_DRAFT_AND_SQLITE_PASS elapsed_s={elapsed:.2f}",flush=True)
    click(("Enviar",),{APP})  # Resubmit exactly the same draft.
    need((MODEL,),{APP},timeout=220)
    observed=read_history()
    assert len(observed)==1 and observed[0][2]==FIRST
    reply=observed[0][3]
    assert reply.strip() and reply!=FIRST
    require_no_model_copy()
    restart(activity)
    need((reply,),{APP},timeout=35)
    assert read_history()==observed
    print("LUNA_NATIVE_CANCEL_RETRY_AND_RESTART_PASS",flush=True)

if __name__=="__main__":
    main()
