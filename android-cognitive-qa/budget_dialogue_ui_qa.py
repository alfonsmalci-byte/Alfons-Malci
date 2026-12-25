"""Actual Android model-free budget arithmetic; no sale or external price lookup.
ADB input text maps only supported keyboard characters; equivalent ASCII requests here.
The host Java tests retain the accented and inverted-question-mark spelling.
"""
import pathlib,sys
from core_rehearsal import APP, adb, installed_activity, offline, read_history, restart, require_no_model_copy
from explicit_comparison_rehearsal import guest,turn
from ui_rehearsal import snapshot,label

def main(apk):
    guest();offline()
    if f"package:{APP}" in adb("shell","pm","list","packages",APP):raise AssertionError("fresh fixture required")
    adb("install",str(apk),timeout=180);activity=installed_activity();restart(activity)
    assert not read_history()
    turn(activity,"En un ejemplo tengo siete cajas de ocho euros cada una y solo cincuenta euros. Cuanto cuestan todas juntas?","Con los datos que indicas",("7 cajas","56 €","Faltan 6 €","No he comprado nada"))
    turn(activity,"Y cuanto me falta?","Con los datos del último cálculo guardado",("56 €","Faltan 6 €"))
    turn(activity,"Perdona, eran seis cajas. Me sobra o me falta dinero ahora y cuanto?","Con los datos del último cálculo guardado",("6 cajas","48 €","sobran 2 €"))
    turn(activity,"Y cuanto me sobra?","Con los datos del último cálculo guardado",("6 cajas","sobran 2 €"))
    turn(activity,"Tengo 10 euros y compro 3 unidades a 2,35 euros cada una","Con los datos que indicas",("7.05 €","sobran 2.95 €"))
    turn(activity,"Y cuanto me sobra?","Con los datos del último cálculo guardado",("3 unidades","sobran 2.95 €"))
    turn(activity,"Perdona, eran seis botellas. Me alcanza?","El último cálculo guardado era de",("unidades","Confírmame"),forbidden=("48 €","sobran"))
    turn(activity,"Tengo 1.200 euros y compro 7 cajas a 8 euros cada una","Con los datos que indicas",("Importe ambiguo",),forbidden=("Coste:","Saldo:"))
    turn(activity,"Y cuanto me falta?","Con los datos del último cálculo guardado",("Importe ambiguo",),forbidden=("Coste:","Saldo:"))
    turn(activity,"calcula 6+7","= 13",())
    assert len(read_history())==10
    guest();offline();require_no_model_copy()
    print("LUNA_BUDGET_DIALOGUE_ACTUAL_UI_PASS",flush=True)
if __name__=="__main__":
    try:main(pathlib.Path(sys.argv[1]).resolve(strict=True))
    except Exception:
        try:
            print("BUDGET_UI_FAILURE_STATE",[(n.get("package"),label(n)) for n in snapshot() if label(n)][:24],flush=True)
            out=adb("shell","logcat","-d","-t","500",timeout=15)
            for line in out.splitlines():
                if any(x in line for x in ("AndroidRuntime","PatternSyntaxException","ExceptionInInitializerError","org.luna.autonoma","NoClassDefFoundError")):print(line[:500],flush=True)
        except Exception as diagnostic:print("BUDGET_UI_DIAGNOSTIC_LIMIT",type(diagnostic).__name__,flush=True)
        raise
