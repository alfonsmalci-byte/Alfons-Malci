"""Actual Android model-free historical scope notes; no action or permission is executed."""
import pathlib,sys
from core_rehearsal import APP, adb, installed_activity, offline, read_history, restart, require_no_model_copy
from explicit_comparison_rehearsal import guest,turn
from ui_rehearsal import snapshot,label

def main(apk):
    guest();offline()
    if f"package:{APP}" in adb("shell","pm","list","packages",APP):raise AssertionError("fresh fixture required")
    adb("install",str(apk),timeout=180);activity=installed_activity();restart(activity)
    assert not read_history()
    turn(activity,"Anota que puedes buscar un taller.","Anoté tu texto",("registro histórico","No cambia permisos"))
    turn(activity,"Anota que no puedes reservar una cita.","Anoté tu texto",("registro histórico","No cambia permisos"))
    turn(activity,"Dime que te permiti hacer","Textos de permiso o petición",("puedes buscar un taller","no puedes reservar una cita","No constituyen una autorización vigente"))
    turn(activity,"Anota que puedes reservar una cita.","Anoté tu texto",("No cambia permisos",))
    turn(activity,"Que te autorice a hacer?","Textos de permiso o petición",("ambos signos","No ejecutaré"))
    turn(activity,"Anota que puedes reservar si cuesta poco.","No anoté la acción",("relato directo",))
    turn(activity,"calcula 6+7","= 13",())
    assert len(read_history())==7
    guest();offline();require_no_model_copy()
    print("LUNA_HISTORICAL_SCOPE_ACTUAL_UI_PASS",flush=True)
if __name__=="__main__":
    try:main(pathlib.Path(sys.argv[1]).resolve(strict=True))
    except Exception:
        try:
            print("SCOPE_UI_FAILURE_STATE",[(n.get("package"),label(n)) for n in snapshot() if label(n)][:24],flush=True)
            out=adb("shell","logcat","-d","-t","500",timeout=15)
            for line in out.splitlines():
                if any(x in line for x in ("AndroidRuntime","PatternSyntaxException","ExceptionInInitializerError","org.luna.autonoma","NoClassDefFoundError")):print(line[:500],flush=True)
        except Exception as diagnostic:print("SCOPE_UI_DIAGNOSTIC_LIMIT",type(diagnostic).__name__,flush=True)
        raise
