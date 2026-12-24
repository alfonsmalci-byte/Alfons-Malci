"""One real submitted chat turn per action, isolated model-free Android 15 QA."""
import pathlib,sys
from core_rehearsal import APP, adb, installed_activity, offline, read_history, restart, require_no_model_copy
from explicit_comparison_rehearsal import guest,turn

def main(apk):
    guest();offline()
    if f"package:{APP}" in adb("shell","pm","list","packages",APP):
        raise AssertionError("Refusing to overwrite an installed package")
    adb("install",str(apk),timeout=180)
    activity=installed_activity();restart(activity)
    assert not read_history()
    turn(activity,"Me llamo Irene","Entendido, Irene.",("Tú eres Irene",))
    turn(activity,"calcula 6+7","= 13",())
    turn(activity,"Que te dije sobre Irene?","Encontré estos textos guardados",("«Me llamo Irene»","no verificación"),forbidden=("calcula 6+7",))
    turn(activity,"Que te dije sobre Irene?","Encontré estos textos guardados",("«Me llamo Irene»",),forbidden=("«Que te dije sobre Irene? »","«Que te dije sobre Irene?»"))
    turn(activity,"Que te dije sobre montana?","No encontré coincidencias",("otros mensajes",))
    rows=read_history()
    assert len(rows)==5 and rows[0][2]=="Me llamo Irene"
    require_no_model_copy();guest();offline()
    print("LUNA_ACTUAL_UI_LITERAL_RECALL_WITHOUT_MODEL_AND_REOPEN_PASS",flush=True)

if __name__=="__main__":main(pathlib.Path(sys.argv[1]).resolve(strict=True))
