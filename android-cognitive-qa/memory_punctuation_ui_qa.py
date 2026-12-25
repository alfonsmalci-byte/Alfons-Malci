"""Exact local memory retrieval through stock UI in clean Android 15 emulator."""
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
    turn(activity,"Recuerda que mi color favorito es verde.","Anoté tu dato explícito:",("«verde»",))
    turn(activity,"Que sabes de mi color favorito","Tengo anotado:",("«verde»",))
    turn(activity,"Corrige mi color favorito: ahora es azul, ya no verde.","Anoté la corrección:",("«azul»",))
    turn(activity,"Que sabes de mi color favorito","Tengo anotado:",("«azul»",),forbidden=("«verde»",))
    turn(activity,"Cual es mi color favorito?","Tengo anotado:",("«azul»",),forbidden=("«verde»",))
    turn(activity,"Cual es mi nombre","Me dijiste que te llamas Irene.",("Yo soy Luna",))
    turn(activity,"Que sabes de mi ciudad favorita","No encontré un dato explícito",(),forbidden=("«azul»",))
    rows=read_history()
    assert len(rows)==8 and rows[1][2]=="Recuerda que mi color favorito es verde." and rows[3][2]=="Corrige mi color favorito: ahora es azul, ya no verde."
    require_no_model_copy();guest();offline()
    print("LUNA_MEMORY_8_ACTUAL_TURNS_REOPEN_NO_MODEL_PASS",flush=True)

if __name__=="__main__":main(pathlib.Path(sys.argv[1]).resolve(strict=True))
