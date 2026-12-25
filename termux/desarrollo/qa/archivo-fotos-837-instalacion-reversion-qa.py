"""Extend the existing exact-code/rollback fixture to a private photo archive.
Synthetic HOME only, service simulator, no physical Termux or actual user photo.
Run with two reconstructed directories: .43 exact and QA .44.
"""
import base64,difflib,hashlib,io,json,os,shutil,sqlite3,stat,subprocess,sys,tempfile
from pathlib import Path
from unittest.mock import patch
def norm(s):return s.rstrip("\n")+"\n"
def sha(s):return hashlib.sha256(norm(s).encode()).hexdigest()
def descriptors(old,new):
    d={}
    for p in sorted(new.glob("*.py")):
        x=old/p.name;b=norm(p.read_text())
        if x.exists():
            a=norm(x.read_text())
            if a==b:continue
            assert p.name not in {"luna_actualizador_motor.py","luna_canal_entrega.py"}
            left,right=a.splitlines(keepends=True),b.splitlines(keepends=True)
            edits=[(i,j,"".join(right[k:l])) for tag,i,j,k,l in difflib.SequenceMatcher(None,left,right,autojunk=False).get_opcodes() if tag!="equal"]
            d[p.name]={"base":sha(a),"final":sha(b),"ediciones":edits}
        else:d[p.name]={"base":None,"final":sha(b),"nuevo":b}
    assert set(d) and "sabiduria_luna.py" in d
    assert {p.name for p in old.glob("*.py")}<={p.name for p in new.glob("*.py")}
    return "BASES = "+repr({sha((old/"sabiduria_luna.py").read_text()):d})+"\n"
def snapshot(p):
    return {str(f.relative_to(p)):(f.stat().st_mode&0o777,f.stat().st_mtime_ns,f.read_bytes() if f.is_file() else None)
            for f in [p,*p.rglob("*")] if not f.is_symlink()}
def photo_bytes(color):
    from PIL import Image
    b=io.BytesIO();Image.new("RGB",(20,20),color).save(b,"PNG");return b.getvalue()
def child_entry(root,mode,home):
    script=r'''
import os,sys,hashlib
from pathlib import Path
from unittest.mock import Mock,patch
import telegram_luna as tl
from test_telegram_luna import _aplicacion_falsa
from memoria_avanzada_luna import FotosPrivadas
from sabiduria_luna import NUCLEO_VERSION
from luna_fotos_chat import ContextoFotos
from luna_objetos_local import Result
from PIL import Image
import io
root=Path.cwd()
archive=Path.home()/".luna_fotos_privadas"
def snapshot():
    return {p.name:(p.stat().st_mode&0o777,p.stat().st_mtime_ns,p.read_bytes()) for p in archive.iterdir() if p.is_file()}
before=snapshot()
motor=Mock(modo_motor="nube")
motor.responder.side_effect=AssertionError("unexpected remote model")
motor.responder_imagen.side_effect=AssertionError("unexpected external vision")
def make():
    a=_aplicacion_falsa(motor)
    a.telegram.descargar_archivo=Mock()
    b=io.BytesIO();Image.new("RGB",(20,20),(0,128,0)).save(b,"PNG")
    a.telegram.descargar_archivo.return_value=b.getvalue()
    return a
def msg(**kwargs):
    return {"chat":{"id":1,"type":"private"},"from":{"id":1},"message_id":101,**kwargs}
photo=msg(photo=[{"file_id":"QA_normal_photo","file_size":90,"width":20,"height":20}],caption="😉")
a=make()
with patch.object(tl,"detectar_instalado",return_value=Result("detected",("taza",))) as detector:
    a.manejar(photo);a.manejar(msg(text="Lo puedes ver la foto que te mandé"))
assert detector.call_count==2
assert snapshot()==before, "ordinary photo/followup changed private archive"
del a
b=make()
b.manejar(msg(text="Lo puedes ver la foto que te mandé"))
assert "No tengo acceso a una foto reciente" in b.telegram.enviados[-1][1]
b.telegram.descargar_archivo.assert_not_called()
assert snapshot()==before,"restart accessed stored photo"
b.manejar(msg(text="/mis_fotos"))
assert "guardadas: 1" in b.telegram.enviados[-1][1]
b.manejar(dict(photo,caption="/guardar_foto"))
assert "Foto guardada" in b.telegram.enviados[-1][1]
b.manejar(msg(text="/mis_fotos"))
assert "guardadas: 2" in b.telegram.enviados[-1][1]
after=snapshot()
assert all(after[n]==v for n,v in before.items() if n!=".guardar.lock"), "old archive files changed"
assert FotosPrivadas(archive).cantidad()==2
print("QA_PRIVATE_ARCHIVE_ENTRY_PRESERVED_NORMAL_AND_RESTART_EXPLICIT_SAVE_LIST")
'''
    if mode=="rollback":
        # Old .43 doesn't have the natural recent-photo seam. Only preserve
        # and verify its original explicit save/list behavior after rollback.
        script=r'''
from pathlib import Path
from unittest.mock import Mock
import telegram_luna as tl
from test_telegram_luna import _aplicacion_falsa
from memoria_avanzada_luna import FotosPrivadas
import io
from PIL import Image
archive=Path.home()/".luna_fotos_privadas"
old={p.name:(p.stat().st_mode&0o777,p.stat().st_mtime_ns,p.read_bytes()) for p in archive.iterdir() if p.is_file()}
a=_aplicacion_falsa(object());b=io.BytesIO();Image.new("RGB",(20,20),(0,128,0)).save(b,"PNG")
a.telegram.descargar_archivo=Mock(return_value=b.getvalue())
msg={"chat":{"id":1,"type":"private"},"from":{"id":1},"message_id":101}
a.manejar(dict(msg,text="/mis_fotos"));assert "guardadas: 1" in a.telegram.enviados[-1][1]
a.manejar(dict(msg,photo=[{"file_id":"QA_explicit","width":20,"height":20}],caption="/guardar_foto"))
assert "Foto guardada" in a.telegram.enviados[-1][1]
a.manejar(dict(msg,text="/mis_fotos"));assert "guardadas: 2" in a.telegram.enviados[-1][1]
for n,v in old.items():
    p=archive/n;assert (p.stat().st_mode&0o777,p.stat().st_mtime_ns,p.read_bytes())==v
assert FotosPrivadas(archive).cantidad()==2
print("QA_PRIVATE_ARCHIVE_ROLLBACK_EXPLICIT_SAVE_LIST")
'''
    env={"HOME":str(home),"TMPDIR":str(home),"PATH":os.environ["PATH"],"PYTHONDONTWRITEBYTECODE":"1"}
    if mode=="install":
        first,second=script.split("del a\n",1)
        # Second check uses a fresh Python process, so no RAM reference from
        # the first photo can survive. No user or real Telegram state loaded.
        prefix=first.split("a=make()",1)[0]
        subprocess.run([sys.executable,"-c",first+'\nprint("QA_PRIVATE_ARCHIVE_FIRST_PROCESS_NO_STORAGE")'],cwd=root,env=env,check=True,timeout=60)
        subprocess.run([sys.executable,"-c",prefix+second],cwd=root,env=env,check=True,timeout=60)
    else:
        subprocess.run([sys.executable,"-c",script],cwd=root,env=env,check=True,timeout=60)
def case(old,new,mode):
    with tempfile.TemporaryDirectory(prefix="luna-archive-gate-") as base:
        home=Path(base)/"home";home.mkdir(mode=0o700);root=home/"luna";shutil.copytree(old,root)
        os.environ["HOME"]=str(home);os.environ["TMPDIR"]=str(home)
        sys.path.insert(0,str(root))
        import luna_actualizador_motor as motor
        from automejora_luna import SistemaAutomejora
        from memoria_avanzada_luna import FotosPrivadas
        assert Path(motor.__file__).resolve().parent==root
        archive=home/".luna_fotos_privadas"
        assert FotosPrivadas(archive).guardar(photo_bytes((180,0,0)))
        # Opaque sidecar, not an index the current feature creates. Preserve
        # it as an unknown existing user file, without interpreting content.
        sidecar=archive/"index.json";sidecar.write_bytes(b'{"synthetic_opaque_index":true}\n');sidecar.chmod(0o600)
        before_archive=snapshot(archive)
        payload={".env":b"LUNA_QA_ONLY=synthetic\n","memoria_telegram.json":b'{"1":[]}',"memoria_telegram_offset.json":b"123\n","memoria_privada.json":b'{"qa":true}',"modelo-prueba.gguf":b"GGUFsynthetic"}
        for n,v in payload.items():(root/n).write_bytes(v);(root/n).chmod(0o600)
        db=root/"qa_memoria.sqlite"
        with sqlite3.connect(db) as con:
            con.execute("create table memoria (dato text)");con.execute("insert into memoria values ('synthetic')")
        payload[db.name]=db.read_bytes()
        assert SistemaAutomejora(root).sellar_version_buena()[0]
        before_code={p.name:(p.read_bytes(),p.stat().st_mode&0o777) for p in root.glob("*.py")}
        states={"luna-telegram":"run","luna-automejora":"run"}
        remaining=0 if mode=="install" else 1
        def sv(op,name):
            nonlocal remaining
            assert name in states and op in {"status","up","down"}
            if op=="up" and name=="luna-automejora" and remaining:
                remaining-=1
                return subprocess.CompletedProcess(["sv",op,name],1,"","fallo inducido")
            if op in {"up","down"}:states[name]="run" if op=="up" else "down"
            return subprocess.CompletedProcess(["sv",op,name],0,states[name]+": "+name+"\n","")
        real=motor.shutil.which
        package=descriptors(old,new)
        print("QA_ARCHIVE_DELTA_SHA",hashlib.sha256(package.encode()).hexdigest(),mode,flush=True)
        with patch.object(motor,"servicio",side_effect=sv),patch.object(motor.shutil,"which",side_effect=lambda n,*a,**k:"/qa/sv-simulado" if n=="sv" else real(n,*a,**k)):
            if mode=="install":
                motor.aplicar(root,package,"8.0.44")
                assert {p.name:sha(p.read_text()) for p in root.glob("*.py")}=={p.name:sha(p.read_text()) for p in new.glob("*.py")}
            else:
                try:motor.aplicar(root,package,"8.0.44")
                except RuntimeError as err:assert "No se pudo iniciar luna-automejora" in str(err),str(err)
                else:raise AssertionError("induced failure did not roll back")
                assert remaining==0
                assert {p.name:(p.read_bytes(),p.stat().st_mode&0o777) for p in root.glob("*.py")}==before_code
        assert snapshot(archive)==before_archive,"private archive content/metadata changed"
        for n,v in payload.items():assert (root/n).read_bytes()==v,n
        assert all(v=="run" for v in states.values())
        assert not (root/".luna_transaccion_actualizacion.json").exists()
        child_entry(root,mode,home)
        print("QA_PRIVATE_ARCHIVE_GATE_PASS",mode,flush=True)
if __name__=="__main__":
    old,new=map(lambda s:Path(s).resolve(),sys.argv[1:3])
    case(old,new,sys.argv[3])
