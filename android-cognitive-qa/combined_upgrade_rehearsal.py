"""After an Android update in place, protect old user rows during stop and retry."""
import json
from pathlib import Path
import sys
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
    expected=[tuple(row) for row in json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))]
    assert len(expected)==2 and [row[2] for row in expected]==["/fecha","/calcular 3+7"]
    before=read_history()
    assert before==expected, "Update changed one or more old chat rows"
    need((before[-1][3],), {APP}, timeout=35)
    print("LUNA_COMBINED_UPGRADE_EXACT_LEGACY_ROWS_PASS",flush=True)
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
    assert observed[:-1]==before and len(observed)==3 and observed[-1][2]==FIRST
    reply=observed[-1][3]
    assert reply.strip() and reply!=FIRST
    require_no_model_copy()
    restart(activity)
    need((reply,),{APP},timeout=35)
    assert read_history()==observed
    print("LUNA_NATIVE_CANCEL_RETRY_AND_RESTART_PASS",flush=True)

if __name__=="__main__":
    main()
