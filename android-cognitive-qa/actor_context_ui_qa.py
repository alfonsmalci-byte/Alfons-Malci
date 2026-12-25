"""Actual Android model-free named actor and own-action recall.
Unicode input is an isolated fixed test fixture; actual Send is clicked via UI.
"""
import base64,pathlib,sys,time,unicodedata
from core_rehearsal import APP, adb, installed_activity, offline, read_history, restart, require_no_model_copy, edit
from explicit_comparison_rehearsal import guest,turn
import explicit_comparison_rehearsal as driver
from ui_rehearsal import snapshot,label,click

HELPER="org.luna.qa.unicode/.UnicodeInput"
ORIGINAL_SEND=driver.send
ALLOWED={"Anota que mi vecina Inés encargó un cable.","¿Quién encargó el cable?","¿Y qué encargué yo?","Anota que yo encargué una caja."}

def send(request):
    if request.isascii():return ORIGINAL_SEND(request)
    if request not in ALLOWED:raise AssertionError("Unexpected Unicode fixture")
    guest()
    if label(edit()).strip() not in ("","Escribe a Luna"):raise AssertionError("Draft not empty")
    encoded=base64.b64encode(request.encode("utf-8")).decode("ascii")
    out=adb("shell","am","instrument","-w","-e","text_b64",encoded,HELPER,timeout=30)
    if "LUNA_QA_UNICODE_FIELD_SET" not in out or "INSTRUMENTATION_CODE: -1" not in out:
        raise AssertionError("Fixed Unicode input failed before send: "+out[-500:])
    if unicodedata.normalize("NFC",label(edit()).strip())!=request:
        raise AssertionError("Native field did not contain exact Unicode fixture")
    started=time.monotonic()
    click(("Enviar",),{APP})
    return started

def main(apk,helper):
    guest();offline()
    for package in (APP,"org.luna.qa.unicode"):
        if f"package:{package}" in adb("shell","pm","list","packages",package):raise AssertionError("fresh fixture required")
    adb("install",str(apk),timeout=180);adb("install","-t",str(helper),timeout=180)
    activity=installed_activity();restart(activity);assert not read_history()
    driver.send=send
    turn(activity,"Anota que mi vecina Inés encargó un cable.","Anoté tu mensaje",("historial local",))
    turn(activity,"¿Quién encargó el cable?","En un texto enviado",("tu vecina Inés","un cable"),forbidden=("para su vecina",))
    turn(activity,"¿Y qué encargué yo?","No encontré",("no significa",),forbidden=("un cable",))
    turn(activity,"Anota que yo encargué una caja.","Anoté tu mensaje",("historial local",))
    turn(activity,"¿Y qué encargué yo?","En tus textos directos",("una caja",),forbidden=("un cable",))
    turn(activity,"Que encargue yo?","¿Te refieres",("pasado","ahora","No asumiré"),forbidden=("una caja",))
    turn(activity,"Anota que mi primo Luis encargo el cable.","Anoté tu mensaje",("historial local",))
    turn(activity,"Quien encargo el cable?","Encontré textos ambiguos",("No puedo atribuirla",),forbidden=("atribuiste esa acción a",))
    turn(activity,"Anota que mi amigo Luis pidio una botella.","Anoté tu mensaje",("historial local",))
    turn(activity,"Quien pidio la botella?","En un texto enviado",("tu amigo Luis","una botella"))
    turn(activity,"calcula 6+7","= 13",())
    assert len(read_history())==11
    guest();offline();require_no_model_copy()
    print("LUNA_ACTOR_CONTEXT_ACTUAL_UI_PASS",flush=True)
if __name__=="__main__":
    try:main(pathlib.Path(sys.argv[1]).resolve(strict=True),pathlib.Path(sys.argv[2]).resolve(strict=True))
    except Exception:
        try:
            print("ACTOR_CONTEXT_UI_FAILURE_STATE",[(n.get("package"),label(n)) for n in snapshot() if label(n)][:24],flush=True)
            out=adb("shell","logcat","-d","-t","500",timeout=15)
            for line in out.splitlines():
                if any(x in line for x in ("AndroidRuntime","PatternSyntaxException","ExceptionInInitializerError","org.luna.autonoma","NoClassDefFoundError","org.luna.qa.unicode")):print(line[:500],flush=True)
        except Exception as diagnostic:print("ACTOR_CONTEXT_UI_DIAGNOSTIC_LIMIT",type(diagnostic).__name__,flush=True)
        raise
