"""Actual model-free Android local notes and actor recall, isolated synthetic app."""
import pathlib,sys
from core_rehearsal import APP, adb, installed_activity, offline, read_history, restart, require_no_model_copy
from explicit_comparison_rehearsal import guest,turn

def main(apk):
    guest();offline()
    if f"package:{APP}" in adb("shell","pm","list","packages",APP):raise AssertionError("fresh fixture required")
    adb("install",str(apk),timeout=180);activity=installed_activity();restart(activity)
    assert not read_history()
    turn(activity,"Anota que mi hermano hizo el dibujo.","Anoté tu mensaje",("historial local","no una comprobación"))
    turn(activity,"Quien hizo el dibujo?","En un texto",("tu hermano","no una prueba"),forbidden=("mi hermano",))
    turn(activity,"Anota que yo hice la lista.","Anoté tu mensaje",("historial local",))
    turn(activity,"Quien hizo la lista?","En un texto",("tú realizaste","no una prueba"))
    turn(activity,"Anota que tu hiciste el informe.","Anoté tu mensaje",("historial local",))
    turn(activity,"Quien hizo el informe?","En un texto",("Luna","no acredita"))
    turn(activity,"Anota que mi prima hizo el dibujo.","Anoté tu mensaje",("historial local",))
    turn(activity,"Quien hizo el dibujo?","Encontré textos ambiguos",("no una prueba",),forbidden=("atribuiste esa acción a",))
    turn(activity,"Anota que no hice la lista.","No anoté la acción",("relato directo",))
    turn(activity,"Quien hizo la lista?","En un texto",("tú realizaste",))
    turn(activity,"Segun lo que te dije, quien hizo la mesa?","No encontré",("no una prueba",))
    turn(activity,"calcula 6+7","= 13",())
    assert len(read_history())==12
    guest();offline();require_no_model_copy()
    print("LUNA_ACTOR_ACTUAL_UI_NOTE_REOPEN_CONFLICT_PASS",flush=True)
if __name__=="__main__":main(pathlib.Path(sys.argv[1]).resolve(strict=True))
