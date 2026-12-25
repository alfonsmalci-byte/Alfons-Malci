"""Actual model-free Android capability conversation, no actual image or tool."""
import pathlib,sys
from core_rehearsal import APP, adb, installed_activity, offline, read_history, restart, require_no_model_copy
from explicit_comparison_rehearsal import guest,turn
from ui_rehearsal import snapshot,label

FIRST="Explica en dos frases la diferencia entre leer texto de una foto y reconocer que objeto sale."
LAST="y si no esta disponible, que me dirias"

def main(apk):
    guest();offline()
    if f"package:{APP}" in adb("shell","pm","list","packages",APP):raise AssertionError("fresh fixture required")
    adb("install",str(apk),timeout=180);activity=installed_activity();restart(activity)
    assert not read_history()
    turn(activity,FIRST,"OCR extrae",("esta app no tiene comprobada",))
    turn(activity,"y si la foto tiene un reloj sin numeros cual usarias","Para identificar un reloj",("detección de objetos","No he analizado una foto"))
    turn(activity,LAST,"Si te refieres a detectar objetos",("describirme sus rasgos","sin afirmar que lo vi"))
    turn(activity,FIRST,"OCR extrae",("esta app no tiene comprobada",))
    turn(activity,"y para leer la hora impresa en numeros","Usaría OCR",("No he analizado una foto",),forbidden=("OCR o",))
    turn(activity,LAST,"Si te refieres al OCR",("Puedes escribirlos",))
    turn(activity,FIRST,"OCR extrae",("esta app no tiene comprobada",))
    turn(activity,"y si quiero leer la hora de las agujas del reloj cual usarias","Esta app no tiene",("Puedes decirme",))
    turn(activity,LAST,"Si no puedes indicar",("no podré comprobar",))
    turn(activity,"calcula 6+7","= 13",())
    assert len(read_history())==10
    guest();offline();require_no_model_copy()
    print("LUNA_CAPABILITY_DIALOGUE_ACTUAL_UI_PASS",flush=True)
if __name__=="__main__":
    try:main(pathlib.Path(sys.argv[1]).resolve(strict=True))
    except Exception:
        try:
            print("CAPABILITY_UI_FAILURE_STATE",[(n.get("package"),label(n)) for n in snapshot() if label(n)][:24],flush=True)
            out=adb("shell","logcat","-d","-t","500",timeout=15)
            for line in out.splitlines():
                if any(x in line for x in ("AndroidRuntime","PatternSyntaxException","ExceptionInInitializerError","org.luna.autonoma","NoClassDefFoundError")):print(line[:500],flush=True)
        except Exception as diagnostic:print("CAPABILITY_UI_DIAGNOSTIC_LIMIT",type(diagnostic).__name__,flush=True)
        raise
