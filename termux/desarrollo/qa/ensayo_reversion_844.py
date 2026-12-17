"""QA de reversión del delta .44 exacto. Sólo copias sintéticas, runit simulado."""
import hashlib
import json
import os
from pathlib import Path
import runpy
import shutil
import sqlite3
import subprocess
import sys
from unittest.mock import patch

def snapshot(p):
    if not p.exists():
        return None
    return {str(f.relative_to(p)): f.read_bytes() for f in p.rglob("*") if f.is_file()}

def case(lab, package, old, fallos):
    root=lab/("rollback-"+str(fallos))
    shutil.copytree(lab/"source",root)
    sys.path.insert(0,str(root))
    try:
        # Cada caso importa su propia copia, no el módulo del candidato.
        for n in ("luna_actualizador_motor","automejora_luna"):
            sys.modules.pop(n,None)
        import luna_actualizador_motor as motor
        from automejora_luna import SistemaAutomejora
        assert Path(motor.__file__).resolve().parent==root
        assert Path(sys.modules["automejora_luna"].__file__).resolve().parent==root
        payload={".env":b"LUNA_QA_ONLY=synthetic\n","memoria_telegram.json":b'{"1":[]}',"memoria_telegram_offset.json":b"123\n","memoria_privada.json":b'{"qa":true}',"modelo-prueba.gguf":b"GGUFsynthetic"}
        for n,v in payload.items():
            (root/n).write_bytes(v)
            (root/n).chmod(0o600)
        db=root/"qa_memoria.sqlite"
        with sqlite3.connect(db) as con:
            con.execute("create table memoria (dato text)")
            con.execute("insert into memoria values ('sintetico')")
        payload[db.name]=db.read_bytes()
        assert SistemaAutomejora(root).sellar_version_buena()[0]
        before={p.name:(p.read_bytes(),p.stat().st_mode&0o777) for p in root.glob("*.py")}
        seals={n:snapshot(root/n) for n in (".luna_last_good",".luna_last_good.previous")}
        states={"luna-telegram":"run","luna-automejora":"run"}
        calls=[]
        remaining=fallos
        diary=root/".luna_transaccion_actualizacion.json"
        def sv(op,name):
            nonlocal remaining
            assert name in states and op in {"status","up","down"}
            calls.append((op,name))
            if op=="up" and name=="luna-automejora" and remaining:
                remaining-=1
                return subprocess.CompletedProcess(["sv",op,name],1,"","fallo inducido")
            if op in {"up","down"}:
                states[name]="run" if op=="up" else "down"
            return subprocess.CompletedProcess(["sv",op,name],0,states[name]+": "+name+"\n","")
        def preserved():
            assert {p.name:(p.read_bytes(),p.stat().st_mode&0o777) for p in root.glob("*.py")}==before
            for n,v in seals.items():
                assert snapshot(root/n)==v,n
            for n,v in payload.items():
                assert (root/n).read_bytes()==v,n
        real=motor.shutil.which
        with patch.object(motor,"servicio",side_effect=sv), patch.object(motor.shutil,"which",side_effect=lambda n,*a,**k:"/qa/sv-simulado" if n=="sv" else real(n,*a,**k)):
            try:
                motor.aplicar(root,package,"8.0.44")
            except RuntimeError as err:
                assert "No se pudo iniciar luna-automejora" in str(err),str(err)
            else:
                raise AssertionError("El fallo simulado no bloqueó la actualización")
            assert remaining==0
            preserved()
            assert diary.exists()==(fallos==2)
            if fallos==2:
                reg=json.loads(diary.read_text())
                backup=Path(reg["backup"])
                assert backup.parent.resolve()==Path.home().resolve()
                assert backup.is_dir()
                assert motor.recuperar_pendiente(root)
                assert not motor.recuperar_pendiente(root)
                preserved()
            assert not diary.exists()
            assert all(v=="run" for v in states.values())
        assert len(calls)<70
        assert any(p.is_dir() for p in Path.home().glob("luna-respaldo-auto-*"))
        print("QA_ROLLBACK_CASE_PASS",fallos,"fallos de arranque inducidos; código, sellos y datos sintéticos intactos",flush=True)
    finally:
        sys.path.remove(str(root))

if __name__=="__main__":
    lab=Path(sys.argv[1]).resolve()
    delta=runpy.run_path(str(lab/"qa"/"ensayo_entrega_memoria_844.py"))["delta"]
    package,new,old=delta(lab)
    assert hashlib.sha256(package.encode()).hexdigest()=="72114a4d866c6c8f9c1e0506cf4090b0eba697da7f5b5cf03e2e677d6a1b8594"
    import base64
    raw=base64.b64decode((lab/"fuente-candidata-8.0.44.tar.gz.b64").read_bytes().strip(),validate=True)
    assert hashlib.sha256(raw).hexdigest()=="b5fc1741716c07ee392584ab80ae781c63e7f6683fd7741d90a2f0efbef71bb8"
    case(lab,package,old,1)
    case(lab,package,old,2)
