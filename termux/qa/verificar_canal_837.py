"""Prueba offline del motor de canal 8.0.37 sin iniciar Luna, red ni Telegram."""
import difflib, hashlib, json, shlex, shutil, subprocess
import sys, tempfile, time
from pathlib import Path
from unittest.mock import patch

PIN = "2dca2696ba3b7abc3b6809c680befa12b8cf2cd718d073cf690e9f8f6e277c7e"
NOMBRES = ("luna-automejora", "luna-telegram")
def huella(b): return hashlib.sha256(b).hexdigest()

def candidato(src):
    cambios = [
        ('''def activo(nombre):
    r=servicio("status",nombre)
    return r.returncode==0 and r.stdout.startswith("run:")
''','''def estado_servicio(nombre):
    r=servicio("status",nombre)
    return r.stdout.strip() if r.returncode==0 else ""

def activo(nombre):
    estado=estado_servicio(nombre)
    return estado.startswith("run:") and "want down" not in estado and "paused" not in estado
'''),
        ('''        estado=servicio("status",nombre)
        if not estado.stdout.startswith(("run:","down:")):
            raise RuntimeError(f"No encontré el servicio {nombre}. No se modificó nada.")
''','''        if not activo(nombre):
            raise RuntimeError(f"{nombre} no estaba activo al inicio. No se modificó el código.")
'''),
        ('''        if servicio("down",nombre).returncode: raise RuntimeError("No se pudo pausar "+nombre)
''','''        if servicio("-w","15","stop",nombre).returncode or not estado_servicio(nombre).startswith("down:"):
            raise RuntimeError("No se confirmó la detención de "+nombre)
'''),
        ('''        if servicio("up",nombre).returncode: raise RuntimeError("No se pudo iniciar "+nombre)
''','''        if servicio("-w","15","start",nombre).returncode or not activo(nombre):
            raise RuntimeError("No se confirmó el arranque de "+nombre)
''')
    ]
    for antes,despues in cambios:
        assert src.count(antes)==1
        src=src.replace(antes,despues,1)
    return src

def modulo(src):
    ns={"__name__":"motor_qa_837"}
    exec(compile(src,"motor_qa_837.py","exec"),ns)
    return ns

CHILD = '''
import pathlib,signal,sys,time
d=pathlib.Path(sys.argv[1])
def salir(*_):
    time.sleep(1.0)
    (d / "salida").touch()
    raise SystemExit(0)
signal.signal(signal.SIGTERM,salir)
(d / "listo").touch()
while True: time.sleep(0.1)
'''

def ensayo(fuente, src, sv, runsv, caso):
    with tempfile.TemporaryDirectory(prefix="luna-837-runit-") as t:
        home=Path(t)
        raiz=home/"luna"
        shutil.copytree(fuente,raiz,ignore=shutil.ignore_patterns("__pycache__"))
        (raiz/"luna_actualizador_motor.py").write_text(src)
        anterior=(raiz/"sabiduria_luna.py").read_text()
        nuevo=anterior.rstrip("\n")+"\n# Caso sintético de actualización; no es una entrega.\n"
        assert nuevo!=anterior and 'NUCLEO_VERSION = "8.0.37"' in nuevo
        ns=modulo(src)
        h=ns["huella"]
        paquete="BASES = "+repr({h(anterior):{"sabiduria_luna.py":{
            "base":h(anterior),"final":h(nuevo),"ediciones":[(0,len(anterior.splitlines()),nuevo)]
        }}})
        datos={"memoria.json":b'{"prueba":true}',".env":b"FIXTURE=true\n","modelo.gguf":b"fixture"}
        for n,b in datos.items(): (raiz/n).write_bytes(b)
        for n in (".luna_last_good",".luna_last_good.previous"):
            (raiz/n).mkdir()
            (raiz/n/"prueba.txt").write_text(n)
        d={n:home/n for n in NOMBRES}
        for v in d.values(): v.mkdir()
        supervisores=[]
        real_write=ns["escribir_atomico"]
        escrituras=[]
        def servicio(*args):
            name=args[-1]; flags=list(args[:-1])
            if caso=="reversion" and flags==["-w","15","start"] and name=="luna-automejora": flags[1]="2"
            return subprocess.run([sv,*flags,str(d[name])],check=False,capture_output=True,text=True,timeout=22)
        def escribir(f,b,modo):
            if f.name=="sabiduria_luna.py":
                estados=[servicio("status",n).stdout for n in NOMBRES]
                escrituras.append(estados)
                if caso=="original":
                    assert any(e.startswith("run:") for e in estados), estados
                    raise RuntimeError("Escritura habría empezado con proceso activo")
                assert all(e.startswith("down:") and (d[n]/"salida").is_file() for n,e in zip(NOMBRES,estados)),estados
            real_write(f,b,modo)
        try:
            for n,path in d.items():
                run=path/"run"
                run.write_text("#!/bin/sh\nexec "+shlex.join([sys.executable,"-c",CHILD,str(path)])+"\n")
                run.chmod(0o700)
                if caso=="reversion" and n=="luna-automejora":
                    check=path/"check"
                    sha=huella(anterior.encode())
                    codigo="import hashlib,pathlib; raise SystemExit(hashlib.sha256(pathlib.Path("+repr(str(raiz/"sabiduria_luna.py"))+").read_bytes()).hexdigest() != "+repr(sha)+")"
                    check.write_text("#!/bin/sh\nexec "+shlex.join([sys.executable,"-c",codigo])+"\n")
                    check.chmod(0o700)
                supervisores.append(subprocess.Popen([runsv,str(path)],stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,cwd=home))
            limite=time.monotonic()+8
            while not all((path/"listo").exists() for path in d.values()):
                assert time.monotonic()<limite
                time.sleep(.05)
            ns["servicio"]=servicio
            if caso=="original":
                ns["detener"]()
                escribir(raiz/"sabiduria_luna.py",nuevo.encode(),0o600)
            else:
                ns["escribir_atomico"]=escribir
                fallo=None
                real_which=shutil.which
                with patch.object(Path,"home",return_value=home), patch.object(shutil,"which",side_effect=lambda n,*a,**kw: sv if n=="sv" else real_which(n,*a,**kw)):
                    try: ns["aplicar"](raiz,paquete,"8.0.37")
                    except RuntimeError as err: fallo=str(err)
                assert not (raiz/".luna_transaccion_actualizacion.json").exists(), fallo
                if caso=="nuevo":
                    assert fallo is None and len(escrituras)==1
                    manifest=json.loads((raiz/".luna_last_good/manifest.json").read_text())
                    assert manifest["files"]["sabiduria_luna.py"]==huella(nuevo.encode())
                    assert (raiz/"sabiduria_luna.py").read_text()==nuevo
                else:
                    assert fallo and "arranque de luna-automejora" in fallo and len(escrituras)==2,fallo
                    assert (raiz/"sabiduria_luna.py").read_text()==anterior
                    for n in (".luna_last_good",".luna_last_good.previous"):
                        assert (raiz/n/"prueba.txt").read_text()==n
                assert all((raiz/n).read_bytes()==v for n,v in datos.items())
                assert all(servicio("-w","5","check",n).returncode==0 for n in NOMBRES)
                print("CANAL_837_"+caso.upper()+" PASS",flush=True)
        except RuntimeError as e:
            assert caso=="original" and "proceso activo" in str(e),str(e)
            assert (raiz/"sabiduria_luna.py").read_text()==anterior
            print("CANAL_837_ORIGINAL_CARRERA PASS",flush=True)
        finally:
            for n in NOMBRES:
                try: servicio("-w","5","shutdown",n)
                except subprocess.TimeoutExpired: pass
            for proc in supervisores:
                try: proc.wait(timeout=6)
                except subprocess.TimeoutExpired:
                    proc.terminate();proc.wait(timeout=5)

if __name__=="__main__":
    fuente,sv,runsv=map(lambda p:Path(p).resolve(strict=True),sys.argv[1:4])
    src=(fuente/"luna_actualizador_motor.py").read_text()
    assert huella(src.encode())==PIN
    nuevo=candidato(src)
    if len(sys.argv)>4 and sys.argv[4]=="--parche":
        sys.stdout.write("".join(difflib.unified_diff(src.splitlines(True),nuevo.splitlines(True),
          fromfile="a/luna_actualizador_motor.py",tofile="b/luna_actualizador_motor.py")))
    else:
        for modo in ("original","nuevo","reversion"):
            ensayo(fuente,src if modo=="original" else nuevo,str(sv),str(runsv),modo)
