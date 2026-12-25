"""Actual model-free Android local notes and actor recall, isolated synthetic app."""
import pathlib,sys
from core_rehearsal import APP, adb, installed_activity, offline, read_history, restart, require_no_model_copy
from explicit_comparison_rehearsal import guest,turn
from ui_rehearsal import snapshot,label

def main(apk):
    guest();offline()
    if f"package:{APP}" in adb("shell","pm","list","packages",APP):raise AssertionError("fresh fixture required")
    adb("install",str(apk),timeout=180);activity=installed_activity();restart(activity)
    assert not read_history()
    turn(activity,"Anota que mi hermano cambio la rueda.","Anoté tu mensaje",("historial local",))
    turn(activity,"Quien cambio la rueda?","En un texto",("tu hermano","no una prueba"))
    turn(activity,"Anota que Yo cambio la rueda.","No anoté la acción",("relato directo",))
    turn(activity,"Quien cambio la rueda?","En un texto",("tu hermano",))
    turn(activity,"Anota que te envie la nota.","No anoté la acción",("relato directo",))
    turn(activity,"Segun lo que te dije, quien envio la nota?","No encontré",("no una prueba",))
    turn(activity,"Anota que mi madre pago la factura.","Anoté tu mensaje",("historial local",))
    turn(activity,"Quien pago la factura?","En un texto",("tu madre","no una prueba"))
    turn(activity,"calcula 6+7","= 13",())
    assert len(read_history())==9
    guest();offline();require_no_model_copy()
    print("LUNA_ACTOR_ACCENT_ACTUAL_UI_NOTE_PASS",flush=True)
if __name__=="__main__":
    try:main(pathlib.Path(sys.argv[1]).resolve(strict=True))
    except Exception:
        # Disposable synthetic app only: inspect actual foreground/draft and
        # errors; never repeat an ambiguous Send or simulate a saved row.
        try:
            print("ACTOR_UI_FAILURE_STATE",[(n.get("package"),label(n)) for n in snapshot() if label(n)][:24],flush=True)
            out=adb("shell","logcat","-d","-t","500",timeout=15)
            for line in out.splitlines():
                if any(x in line for x in ("AndroidRuntime","PatternSyntaxException","ExceptionInInitializerError","org.luna.autonoma","NoClassDefFoundError")):print(line[:500],flush=True)
        except Exception as diagnostic:print("ACTOR_UI_DIAGNOSTIC_LIMIT",type(diagnostic).__name__,flush=True)
        raise
