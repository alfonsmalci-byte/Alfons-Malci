"""Actual Android SAF export/restore of synthetic v1/v2 history, emulator only.
No private data, no model, no network, no physical device. No screenshots
or archive bytes leave the disposable QA environment.
"""
import pathlib,sys,subprocess,time,re,shlex
from core_rehearsal import APP, adb, installed_activity, offline, read_history, restart, require_no_model_copy
from explicit_comparison_rehearsal import guest,turn
from ui_rehearsal import DOCS,click,find,need,tap,snapshot,label,visible_file

DIR="/sdcard/Download/LunaArchiveQA"
V1="LunaArchiveQA-v1.luna"
V2="LunaArchiveQA-v2.luna"
PASSWORD="SyntheticArchiveOnly2026"

def password_box(title, value):
    need((title,),{APP})
    # Password dialog and compose editor may both appear in snapshots.
    # Only the actual password input (Android password attribute).
    deadline=time.monotonic()+15
    while time.monotonic()<deadline:
        boxes=[n for n in snapshot() if n.get("package")==APP and n.get("class")=="android.widget.EditText" and n.get("password")=="true"]
        if len(boxes)==1:break
        time.sleep(.4)
    else:raise AssertionError("Password field not identified")
    tap(boxes[0])
    adb("shell","input","text",value)
    # The restore explanation is taller than the export dialog. The IME
    # can cover the bottom action even though accessibility marks it
    # visible. Hide the verified IME before tapping the actual dialog.
    ime=adb("shell","dumpsys","input_method")
    shown=bool(re.search(r"\b(?:mInputShown|mIsInputViewShown|mShowRequested)=true\b",ime))
    if not shown:
        shown=any("inputmethod" in (n.get("package") or "") for n in snapshot())
    if shown:
        adb("shell","input","keyevent","KEYCODE_BACK")
        need((title,),{APP},timeout=15)
        print("SAF_PASSWORD_IME_HIDDEN",flush=True)
    button=need(("Continuar",),{APP})
    assert button.get("class")=="android.widget.Button","password dialog action not a button"
    print("SAF_PASSWORD_ACTION",title,button.get("bounds"),flush=True)
    tap(button)
    # The handler synchronously clears and closes this dialog before
    # any backup/restore task. Never repeat an ambiguous accepted action.
    end=time.monotonic()+15
    while time.monotonic()<end:
        current=snapshot()
        if not any(n.get("package")==APP and label(n)==title for n in current):return
        time.sleep(.4)
    raise AssertionError("Password dialog did not dismiss after verified tap")

def select_dir():
    # Use the actual Android document provider, never a fabricated URI.
    if find(("Files in LunaArchiveQA",),DOCS,timeout=3):return
    folder=find(("LunaArchiveQA",),DOCS,timeout=3)
    if folder is not None:
        tap(folder);return
    click(("Show roots","Open navigation drawer"),DOCS)
    downloads=find(("Downloads","Download"),DOCS,timeout=5)
    if downloads is not None:tap(downloads)
    else:
        product=adb("shell","getprop","ro.product.model").strip()
        root=find((product,"Internal storage","This device"),DOCS,timeout=5)
        if root is None:
            adb("shell","input","keyevent","4")
            click(("More options",),DOCS)
            click(("Show internal storage",),DOCS)
            click(("Show roots","Open navigation drawer"),DOCS)
            root=need((product,"Internal storage","This device"),DOCS)
        tap(root);click(("Download","Downloads"),DOCS)
    click(("LunaArchiveQA",),DOCS)

def archive_bytes(name):
    p=subprocess.run(("adb","exec-out","cat",DIR+"/"+name),capture_output=True,timeout=15,check=True)
    b=p.stdout
    assert len(b)>60 and b[:7]==b"LUNAAUT",("archive header",len(b))
    return b

def export(version, name=None):
    before=read_history()
    click(("Opciones",),{APP})
    click(("Exportar copia de chats",),{APP})
    click(("Chats y enseñanzas aceptadas (v2)" if version==2 else "Solo chats (compatible con versiones anteriores, v1)",),{APP})
    password_box("Cifrar copia de chats",PASSWORD)
    need(("Save","Guardar"),DOCS,timeout=70)
    if name is None:
        adb("shell","input","keyevent","4")
        # A visible IME may consume the first Back. Only repeat if the
        # actual document picker still owns the foreground.
        time.sleep(.5)
        if any(n.get("package") in DOCS for n in snapshot()):
            adb("shell","input","keyevent","4")
        need(("Copia cancelada.",),{APP},timeout=30)
        assert before==read_history()
        return
    select_dir()
    # Required exact filename in the actual native CREATE_DOCUMENT editor.
    fields=[n for n in snapshot() if n.get("package") in DOCS and n.get("class")=="android.widget.EditText" and "display_name" in n.get("resource-id","")]
    if len(fields)!=1:
        fields=[n for n in snapshot() if n.get("package") in DOCS and n.get("class")=="android.widget.EditText"]
    assert len(fields)==1,"document filename editor not verified"
    tap(fields[0]);adb("shell","input","keycombination","KEYCODE_CTRL_LEFT","KEYCODE_A")
    adb("shell","input","text",name)
    need((name,),DOCS,timeout=10)
    click(("Save","Guardar"),DOCS)
    need(("Copia cifrada guardada.",),{APP},timeout=75)
    data=archive_bytes(name)
    assert data[7]==version and before==read_history()
    # Obvious synthetic plaintext should not appear in encrypted export.
    assert b"Recuerda que mi color favorito" not in data and PASSWORD.encode() not in data
    print("LUNA_ACTUAL_SAF_EXPORT_V"+str(version)+"_PASS",flush=True)
    return data

def pick_restore(name):
    click(("Opciones",),{APP})
    click(("Restaurar copia de chats",),{APP})
    candidate=find((name,),DOCS,timeout=4)
    if candidate is None:
        select_dir();candidate=visible_file(name)
    tap(candidate)
    need(("Contraseña de la copia",),{APP},timeout=24)

def restore(name,pwd,*,expected=None):
    prior=read_history()
    pick_restore(name)
    password_box("Contraseña de la copia",pwd)
    if expected is None:
        need(("Contraseña incorrecta o copia de chats dañada.",),{APP},timeout=75,prefix=True)
        assert read_history()==prior
    else:
        msg=label(need(("Copia autenticada y combinada con el historial local",),{APP},timeout=75,prefix=True))
        assert all(t in msg for t in expected),msg

def main(apk):
    guest();offline()
    if f"package:{APP}" in adb("shell","pm","list","packages",APP):
        raise AssertionError("Refusing to overwrite an installed package")
    adb("install",str(apk),timeout=180)
    activity=installed_activity();restart(activity)
    assert not read_history()
    adb("shell","mkdir","-p",DIR)
    turn(activity,"Recuerda que mi color favorito es verde","Anoté tu dato explícito",("«verde»",))
    turn(activity,"Corrige mi color favorito: ahora es azul, ya no verde.","Anoté la corrección",("«azul»",))
    turn(activity,"calcula 6+7","= 13",())
    original=read_history()
    export(2)
    assert not adb("shell","ls","-A",DIR).strip()
    print("LUNA_ACTUAL_SAF_EXPORT_CANCEL_PRESERVED_PASS",flush=True)
    v2=export(2,V2);v1=export(1,V1)
    assert archive_bytes(V2)==v2 and archive_bytes(V1)==v1
    # Fresh app data only in the explicitly disposable Android 15 emulator.
    # Both external synthetic archives have already been checked.
    guest()
    assert "Success" in adb("shell","pm","clear",APP)
    restart(activity);assert not read_history()
    assert archive_bytes(V2)==v2 and archive_bytes(V1)==v1
    restore(V2,"WrongSyntheticPassword")
    assert not read_history()
    print("LUNA_ACTUAL_SAF_WRONG_PASSWORD_NO_CHANGE_PASS",flush=True)
    restore(V1,PASSWORD,expected=("Añadidos: 3","Enseñanzas recuperadas: 0"))
    assert [r[1:] for r in read_history()]==[r[1:] for r in original]
    restart(activity)
    turn(activity,"Que sabes de mi color favorito?","No encontré",())
    before=read_history()
    restore(V2,PASSWORD,expected=("Añadidos: 0","Enseñanzas recuperadas: 2"))
    assert read_history()==before
    restart(activity)
    turn(activity,"Que sabes de mi color favorito?","Tengo anotado",("«azul»",),forbidden=("«verde»",))
    restore(V2,PASSWORD,expected=("Añadidos: 0","Enseñanzas recuperadas: 0"))
    restart(activity)
    turn(activity,"Corrige mi color favorito: ahora es rojo, ya no azul.","Anoté la corrección",("«rojo»",))
    turn(activity,"Que sabes de mi color favorito?","Tengo anotado",("«rojo»",),forbidden=("«azul»",))
    assert archive_bytes(V2)==v2 and archive_bytes(V1)==v1
    require_no_model_copy();guest();offline()
    print("LUNA_ACTUAL_SAF_V1_V2_RECOVERY_CORRECTION_PASS",flush=True)

if __name__=="__main__":main(pathlib.Path(sys.argv[1]).resolve(strict=True))
