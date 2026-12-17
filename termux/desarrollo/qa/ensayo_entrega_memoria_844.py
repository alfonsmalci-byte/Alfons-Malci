"""Control integrado de entrega en copia: no publica ni instala en Termux.
Requiere el candidato compuesto por las QA previas, y red externa aislada.
"""
import ast
import base64
import difflib
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tarfile
import tempfile
from unittest.mock import patch

def sha(raw):return hashlib.sha256(raw).hexdigest()
def norm(s):return s.rstrip("\n")+"\n"

def replace_once(s,a,b):
    if s.count(a)!=1:raise ValueError("ancla no única")
    return s.replace(a,b,1)

def prepare(lab):
    root=lab/"candidate"
    p=root/"automejora_luna.py"; a=p.read_text(encoding="utf-8")
    a=replace_once(a,'            if nombre == "memoria_telegram_offset.json":\n',
'''            if nombre == "memoria_telegram.json":
                from luna_recuperacion_datos import _limitado
                from luna_reparacion_segura import validar_memoria_chat
                try:
                    validar_memoria_chat(_limitado(ruta,1_000_000))
                except FileNotFoundError:
                    if next(self.backups.glob("memoria-*/"+nombre),None) is not None:
                        hallazgos.append(Hallazgo("json_corrupto","alto",nombre+": ausente con respaldo previo","restaurar_memoria"))
                except (OSError,UnicodeError,ValueError):
                    hallazgos.append(Hallazgo("json_corrupto","alto",nombre+": historial ilegible o inválido","restaurar_memoria"))
                continue
            if nombre == "memoria_telegram_offset.json":
''')
    ast.parse(a);p.write_text(a,encoding="utf-8")
    q=(lab/"qa"/"test_memoria_exclusion_843.py").read_text(encoding="utf-8")
    nodes=[n for n in ast.parse(q).body if isinstance(n,ast.ClassDef) and n.name=="QA"]
    assert len(nodes)==1
    n=nodes[0]; klass="".join(q.splitlines(keepends=True)[n.lineno-1:n.end_lineno])
    tests="import json, os, pathlib, subprocess, sys, tempfile, threading, unittest\n"+klass+'''
    def test_interprocess_lock(self):
        from luna_reparacion_segura import bloqueo_memoria_chat
        programa=(
            "import sys; from pathlib import Path; "
            "from luna_reparacion_segura import bloqueo_memoria_chat\\n"
            "try:\\n"
            " with bloqueo_memoria_chat(Path(sys.argv[1]),espera=0.1): pass\\n"
            "except TimeoutError: print('OCUPADO'); sys.exit(0)\\n"
            "sys.exit(1)\\n"
        )
        with bloqueo_memoria_chat(self.p):
            r=subprocess.run([sys.executable,"-c",programa,str(self.p)],cwd=str(pathlib.Path(__file__).parent),capture_output=True,text=True,timeout=5)
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual(r.stdout.strip(),"OCUPADO")

    def test_inspection_recovers_missing_or_wrong_schema(self):
        import test_automejora_luna as testmod
        testmod._crear_raiz(self.root)
        cls=next(c for c in vars(testmod).values() if isinstance(c,type) and hasattr(c,"test_memoria_corrupta_vuelve_a_copia_valida"))
        obj=cls("test_memoria_corrupta_vuelve_a_copia_valida")._sistema(self.root)
        self.p.write_bytes(b'{"1":[]}')
        obj.snapshot_memoria()
        for raw in (None,b'{"1":42}',b'[]'):
            with self.subTest(raw=raw):
                if raw is None:self.p.unlink()
                else:self.p.write_bytes(raw)
                h=[h for h in obj.inspeccionar() if h.detalle.startswith(self.p.name+":")]
                self.assertEqual(len(h),1)
                self.assertEqual(h[0].reparacion,"restaurar_memoria")
                self.assertTrue(obj._restaurar_memoria(self.p.name)[0])
                self.assertEqual(self.p.read_bytes(),b'{"1":[]}')

if __name__=="__main__":unittest.main()
'''
    ast.parse(tests);(root/"test_memoria_exclusion_luna.py").write_text(tests,encoding="utf-8")
    p=root/"sabiduria_luna.py";s=p.read_text(encoding="utf-8")
    p.write_text(replace_once(s,'NUCLEO_VERSION = "8.0.43"','NUCLEO_VERSION = "8.0.44"'),encoding="utf-8")

def delta(lab):
    source=lab/"source";candidate=lab/"candidate"
    allowed={"automejora_luna.py","telegram_luna.py","luna_recuperacion_datos.py","luna_reparacion_segura.py","sabiduria_luna.py","test_memoria_exclusion_luna.py"}
    old={p.name:norm(p.read_text(encoding="utf-8")) for p in source.glob("*.py")}
    new={p.name:norm(p.read_text(encoding="utf-8")) for p in candidate.glob("*.py")}
    assert not old.keys()-new.keys()
    changes={}
    for k in sorted(new):
        if k not in old:changes[k]={"base":None,"final":sha(new[k].encode()),"nuevo":new[k]}
        elif old[k]!=new[k]:
            before=old[k].splitlines(keepends=True);after=new[k].splitlines(keepends=True)
            edits=[(i,j,"".join(after[x:y])) for op,i,j,x,y in difflib.SequenceMatcher(None,before,after,autojunk=False).get_opcodes() if op!="equal"]
            changes[k]={"base":sha(old[k].encode()),"final":sha(new[k].encode()),"ediciones":edits}
    assert set(changes)==allowed
    package="BASES = "+repr({sha(old["sabiduria_luna.py"].encode()):changes})+"\n"
    nodes=ast.parse(package).body
    assert len(nodes)==1 and isinstance(nodes[0],ast.Assign)
    (lab/"candidato-8.0.44.txt").write_text(package,encoding="utf-8")
    out=io.BytesIO()
    with gzip.GzipFile(fileobj=out,mode="wb",mtime=0,filename="") as gz:
        with tarfile.open(fileobj=gz,mode="w|",format=tarfile.USTAR_FORMAT) as tar:
            for k,v in sorted(new.items()):
                raw=v.encode();info=tarfile.TarInfo(k);info.size=len(raw);info.mode=0o600;info.mtime=0
                tar.addfile(info,io.BytesIO(raw))
    raw=out.getvalue();(lab/"fuente-candidata-8.0.44.tar.gz.b64").write_bytes(base64.b64encode(raw)+b"\n")
    print("QA_DELTA_CANDIDATE_SHA256",sha(package.encode()),"bytes",len(package.encode()))
    print("QA_SOURCE_CANDIDATE_SHA256",sha(raw),"files",len(new))
    for k,v in changes.items():print("QA_FILE_FINAL",k,v["final"])
    return package,new,old

def install(lab):
    package,new,old=delta(lab)
    root=lab/"installation-copy";shutil.copytree(lab/"source",root)
    sys.path.insert(0,str(root))
    import luna_actualizador_motor as motor
    from automejora_luna import SistemaAutomejora
    assert Path(motor.__file__).resolve().parent==root
    # Todos los archivos de usuario son sintéticos y privados del runner.
    payloads={".env":b"LUNA_QA_ONLY=synthetic\n","memoria_telegram.json":b'{"1":[]}',"memoria_telegram_offset.json":b"123\n","memoria_privada.json":b'{"qa":true}',"modelo-prueba.gguf":b"GGUFsynthetic"}
    for k,v in payloads.items():
        p=root/k;p.write_bytes(v);p.chmod(0o600)
    db=root/"qa_memoria.sqlite"
    with sqlite3.connect(db) as con:
        con.execute("create table memoria (dato text)");con.execute("insert into memoria values ('sintetico')")
    payloads[db.name]=db.read_bytes()
    ok,detalle=SistemaAutomejora(root).sellar_version_buena()
    print("QA_BASE_SEAL",ok,detalle);assert ok
    before={n:(root/n).read_bytes() for n in old}
    for k,v in payloads.items():assert (root/k).read_bytes()==v
    states={"luna-telegram":"run","luna-automejora":"run"};calls=[]
    def sv(op,name):
        assert name in states and op in {"status","up","down"}
        calls.append((op,name))
        if op in {"up","down"}:states[name]="run" if op=="up" else "down"
        return subprocess.CompletedProcess(["sv",op,name],0,states[name]+": "+name+"\n","")
    # El motor original se ejecuta completo; únicamente el supervisor runit
    # se sustituye, no el verificador, la escritura o los respaldos.
    with patch.object(motor,"servicio",side_effect=sv):
        # El motor exige que exista un ejecutable sv; interceptar sólo ese check.
        real=motor.shutil.which
        with patch.object(motor.shutil,"which",side_effect=lambda n,*a,**k:"/qa/sv-simulado" if n=="sv" else real(n,*a,**k)):
            motor.aplicar(root,package,"8.0.44")
    assert all(v=="run" for v in states.values())
    assert ("down","luna-telegram") in calls and ("up","luna-telegram") in calls
    assert not (root/".luna_transaccion_actualizacion.json").exists()
    for k,v in new.items():assert norm((root/k).read_text(encoding="utf-8"))==v,k
    for k,v in payloads.items():assert (root/k).read_bytes()==v,k
    for k in ("luna_actualizador_motor.py","luna_canal_entrega.py"):
        assert (root/k).read_bytes()==before[k]
    print("QA_INSTALL_COPY_PASS datos sinteticos intactos; runit simulado; version .44 NO instalada en telefono")

if __name__=="__main__":
    lab=Path(sys.argv[2]).resolve()
    {"prepare":prepare,"install":install}[sys.argv[1]](lab)
