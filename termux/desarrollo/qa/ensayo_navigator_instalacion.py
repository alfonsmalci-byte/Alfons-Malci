"""Ensayo del motor original, nunca del teléfono. Fuente exacta .43 a candidato .44 de laboratorio."""
import ast
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile
from unittest.mock import patch

base, candidate = [Path(p).resolve() for p in sys.argv[1:]]
sys.path.insert(0,str(base))
import luna_actualizador_motor as motor

def copias(root):
    return {p.name:p.read_bytes() for p in root.glob("*.py") if p.is_file()}

def datos(root):
    return {str(p.relative_to(root)):p.read_bytes() for p in
            (root/".env",root/"memoria_telegram.json",root/"memoria_prueba.sqlite3",root/"modelo_prueba.gguf")}

def preparar(root):
    for name,b in copias(base).items():
        (root/name).write_bytes(b)
    (root/".env").write_text("LUNA_DATO_QA=sin_secreto\n")
    (root/"memoria_telegram.json").write_text('{"prueba":"preservar"}')
    with sqlite3.connect(root/"memoria_prueba.sqlite3") as db:
        db.execute("create table historial(texto)")
        db.execute("insert into historial values ('sintetico')")
    (root/"modelo_prueba.gguf").write_bytes(b"GGUF-SINTETICO-no-es-un-modelo")
    return datos(root)

before=copias(base)
after=copias(candidate)
assert before.keys() <= after.keys(), "No se admiten borrados de código"
after["sabiduria_luna.py"]=after["sabiduria_luna.py"].replace(b'NUCLEO_VERSION = "8.0.43"',b'NUCLEO_VERSION = "8.0.44"',1)
assert b'NUCLEO_VERSION = "8.0.44"' in after["sabiduria_luna.py"]
descs={}
for name,raw in after.items():
    if before.get(name)==raw:continue
    new=motor.normalizar(raw.decode())
    if name not in before:descs[name]={"base":None,"nuevo":new,"final":motor.huella(new)}
    else:
        old=motor.normalizar(before[name].decode())
        descs[name]={"base":motor.huella(old),"final":motor.huella(new),"ediciones":[(0,len(old.splitlines(keepends=True)),new)]}
assert set(descs)=={"luna_web_real.py","telegram_luna.py","test_luna_navigator_qa.py","luna_navigator_js.py","test_luna_navigator_js.py","sabiduria_luna.py"},set(descs)
packet="BASES = "+repr({motor.huella(before["sabiduria_luna.py"].decode()):descs})+"\n"
assert ast.literal_eval(ast.parse(packet).body[0].value)
print("QA_DELTA_SHA256",hashlib.sha256(packet.encode()).hexdigest(),flush=True)

with tempfile.TemporaryDirectory(prefix="luna-navigator-update-") as t:
    temp=Path(t);home=temp/"home";home.mkdir()
    bindir=temp/"bin";bindir.mkdir()
    # Runit es el único componente simulado; no se usa el supervisor real.
    sv=bindir/"sv"
    sv.write_text("#!/bin/sh\ncase \"$1\" in\nstatus) echo \"run: $2: (pid 111) 100s\";;\nup|down) exit 0;;\n*) exit 1;;\nesac\n")
    sv.chmod(0o700)
    env={"HOME":str(home),"TMPDIR":str(temp),"PATH":str(bindir)+":"+os.environ["PATH"],"PYTHONDONTWRITEBYTECODE":"1"}
    with patch.dict(os.environ,env,clear=False), patch.object(motor.time,"sleep",return_value=None):
        root=temp/"install";root.mkdir();old_data=preparar(root)
        motor.aplicar(root,packet,"8.0.44")
        new_code=copias(root)
        assert all(motor.normalizar(new_code[n].decode())==motor.normalizar(b.decode()) for n,b in after.items())
        assert datos(root)==old_data
        manifest=json.loads((root/".luna_last_good"/"manifest.json").read_text())
        assert manifest["version"]=="8.0.44"
        assert not (root/".luna_transaccion_actualizacion.json").exists()
        print("NAV_INSTALL_COPY_OK",len(manifest["files"]),"archivos sellados; datos intactos",flush=True)
        rollback=temp/"rollback";rollback.mkdir();prior=preparar(rollback)
        inicio=motor.iniciar
        llamadas=[]
        def falla_una_vez():
            llamadas.append(1)
            if len(llamadas)==1:raise RuntimeError("QA: fallo de arranque inducido")
            return inicio()
        try:
            with patch.object(motor,"iniciar",side_effect=falla_una_vez):
                motor.aplicar(rollback,packet,"8.0.44")
        except RuntimeError as e:
            assert "QA: fallo de arranque inducido" in str(e)
        else:
            raise AssertionError("El fallo inducido no se propagó")
        assert len(llamadas)==2 and copias(rollback)==before
        assert datos(rollback)==prior and not (rollback/".luna_transaccion_actualizacion.json").exists()
        print("NAV_ROLLBACK_COPY_OK: código original y datos preservados",flush=True)
