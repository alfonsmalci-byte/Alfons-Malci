"""Prueba aislada del actualizador 8.0.34 exacto; sin red ni servicios reales."""
import ast
import difflib
import io
import json
import hashlib
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch


def substitute(src, old, new):
    assert src.count(old) == 1, old[:100]
    return src.replace(old, new, 1)

def candidate(src):
    src = substitute(src, '''def activo(nombre):
    r=servicio("status",nombre)
    return r.returncode==0 and r.stdout.startswith("run:")
''', '''SERVICIOS = ("luna-automejora", "luna-telegram")

def estado_servicio(nombre):
    r=servicio("status",nombre)
    return r.stdout.strip() if r.returncode==0 else ""

def activo(nombre):
    estado=estado_servicio(nombre)
    return estado.startswith("run:") and "want down" not in estado and "paused" not in estado

def detener(nombre):
    if servicio("-w","15","stop",nombre).returncode or not estado_servicio(nombre).startswith("down:"):
        raise RuntimeError(f"No se confirmó la detención de {nombre}")

def iniciar(nombre):
    if servicio("-w","15","start",nombre).returncode or not activo(nombre):
        raise RuntimeError(f"No se confirmó el arranque de {nombre}")

def verificar_activos(nombres):
    for _ in range(3):
        time.sleep(2)
        for nombre in nombres:
            if not activo(nombre):
                raise RuntimeError(f"{nombre} no permaneció activo")
''')
    src = substitute(src, '    probar(raiz,nuevos)\n','''    print("PRUEBAS AISLADAS (los casos de fallo aquí no describen tu instalación).",flush=True)
    probar(raiz,nuevos)
    print("PRUEBAS AISLADAS SUPERADAS.",flush=True)
''')
    src = substitute(src, '''    for nombre in ("luna-telegram","luna-automejora"):
        estado=servicio("status",nombre)
        if not estado.stdout.startswith(("run:","down:")):
            raise RuntimeError(f"No encontré el servicio {nombre}. No se modificó nada.")
''', '''    for nombre in SERVICIOS:
        if not activo(nombre):
            raise RuntimeError(f"{nombre} no estaba activo al inicio. No se modificó el código.")
''')
    src = substitute(src, '''        intento_sellado=False
        try:
            if servicio("down","luna-automejora").returncode:
                raise RuntimeError("No se pudo pausar el mantenimiento.")
            if servicio("down","luna-telegram").returncode:
                raise RuntimeError("No se pudo pausar Telegram.")
''', '''        intento_sellado=False
        tocados=[]
        try:
            for nombre in SERVICIOS:
                tocados.append(nombre)
                detener(nombre)
''')
    src = substitute(src, '''            if servicio("up","luna-telegram").returncode:
                raise RuntimeError("No se pudo iniciar Telegram.")
            for _ in range(3):
                time.sleep(2)
                if not activo("luna-telegram"):
                    raise RuntimeError("Telegram no permaneció activo.")
        except Exception:
            servicio("down","luna-telegram")
''', '''            for nombre in reversed(SERVICIOS):
                iniciar(nombre)
            verificar_activos(SERVICIOS)
        except Exception as error:
            if escritos or bases_movidas or intento_sellado:
                try:
                    for nombre in SERVICIOS:
                        detener(nombre)
                except (RuntimeError, subprocess.TimeoutExpired) as parada:
                    raise RuntimeError(f"{error}. No se revirtió: {parada}. Respaldo: {backup}") from error
''')
    src = substitute(src, '''            servicio("up","luna-telegram")
            raise
        finally:
            fcntl.flock(lock,fcntl.LOCK_UN)
            r=servicio("up","luna-automejora")
            if r.returncode:
                print("ATENCIÓN: no se pudo iniciar luna-automejora; ejecuta sv up luna-automejora")
    print("LUNA 8.0.34 INSTALADA Y SELLADA; datos, GGUF y .env intactos.")
''', '''            problemas=[]
            for nombre in reversed(tocados):
                try:
                    iniciar(nombre)
                except (RuntimeError, subprocess.TimeoutExpired):
                    problemas.append(nombre)
            if problemas:
                raise RuntimeError(f"{error}. Código anterior intacto o restaurado; sin arranque comprobado: {', '.join(problemas)}") from error
            raise
        finally:
            fcntl.flock(lock,fcntl.LOCK_UN)
    print("LUNA 8.0.34 INSTALADA Y SELLADA; ambos servicios observados activos.")
''')
    return src

def load_main(src, manifest):
    tree=ast.parse(src)
    assignment=next(n for n in tree.body if isinstance(n,ast.Assign)
                    and isinstance(n.targets[0],ast.Name) and n.targets[0].id=="BASES")
    assignment.value=ast.parse(repr(manifest),mode="eval").body
    ns={"__name__":"qa"}
    exec(compile(ast.fix_missing_locations(tree),"qa-updater","exec"),ns)
    return ns

def one(src, patched, case, original, changed, manifest):
    with tempfile.TemporaryDirectory() as td:
        home=Path(td)
        root=home/"luna"
        root.mkdir()
        for name,value in original.items():
            (root/name).write_text(value,encoding="utf-8")
        protected={"memoria.json":b'{"synthetic":true}',".env":b"SYNTHETIC=true\n","modelo.gguf":b"fixture"}
        for n,b in protected.items():
            (root/n).write_bytes(b)
        for n in (".luna_last_good",".luna_last_good.previous"):
            (root/n).mkdir()
            (root/n/"original.txt").write_text(n,encoding="utf-8")
        out=[]
        ns=load_main(src,manifest)
        ns["print"]=lambda *a,**kw: out.append(" ".join(map(str,a)))
        ns["probar"]=lambda directory,new: None
        running=dict.fromkeys(("luna-telegram","luna-automejora"),True)
        busy=set()
        writes=[]
        attempts={}
        sealed=0
        def service(*args):
            name=args[-1]
            cmd=args[-2]
            if cmd=="status":
                return subprocess.CompletedProcess(args,0,stdout="run: sample" if running[name] else "down: sample")
            if cmd=="down":
                busy.add(name)  # Only accepted; process is still alive.
            elif cmd=="stop":
                if case=="timeout" and not writes and name=="luna-telegram":
                    return subprocess.CompletedProcess(args,1)
                running[name]=False
                busy.discard(name)
            elif cmd in ("up","start"):
                tries=attempts[name]=attempts.get(name,0)+1
                busy.discard(name)
                running[name]=not (name=="luna-automejora" and case in ("accepted_down","rollback_unavailable")
                                   and (tries==1 or case=="rollback_unavailable"))
            else:
                raise AssertionError(args)
            return subprocess.CompletedProcess(args,0,stdout="")
        def seal(*a,**kw):
            nonlocal sealed
            sealed+=1
            d=root/".luna_last_good"
            d.mkdir()
            files={}
            for n in changed:
                data=(root/n).read_bytes()
                (d/n).write_bytes(data)
                files[n]=hashlib.sha256(data).hexdigest()
            (d/"manifest.json").write_text(json.dumps({"files":files}),encoding="utf-8")
        real_write=ns["escribir_atomico"]
        def write(p,b,mode):
            writes.append((p.name,tuple(sorted(busy))))
            if patched:
                assert not any(running.values())
            real_write(p,b,mode)
        ns.update(escribir_atomico=write,servicio=service)
        caught=None
        with patch.object(Path,"home",lambda:home), patch.object(sys,"argv",["qa"]), \
                patch("shutil.which",return_value="/no-real-runit/sv"), patch("subprocess.run",side_effect=seal), \
                patch("time.sleep",return_value=None):
            try:
                ns["main"]()
            except RuntimeError as err:
                caught=str(err)
        assert all((root/n).read_bytes()==b for n,b in protected.items())
        success=any("INSTALADA Y SELLADA" in s for s in out)
        if not patched:
            assert case=="accepted_down" and writes and writes[0][1] and caught is None, (caught, writes, out)
            assert success and not running["luna-automejora"]
            print("baseline_writes_while_stopping_and_reports_success_with_repair_down PASS")
        elif case=="delayed":
            assert writes and sealed==1 and success and caught is None and all(running.values())
            assert out.index("PRUEBAS AISLADAS SUPERADAS.")<next(i for i,s in enumerate(out) if s.startswith("Respaldo"))
        else:
            assert caught and not success
            for n,s in original.items():
                assert (root/n).read_text(encoding="utf-8")==s
            for n in (".luna_last_good",".luna_last_good.previous"):
                assert (root/n/"original.txt").read_text(encoding="utf-8")==n
            if case=="timeout":
                assert not writes and sealed==0 and "detención de luna-telegram" in caught and all(running.values())
            else:
                assert writes and sealed==1 and "arranque de luna-automejora" in caught
                assert (all(running.values()) if case=="accepted_down" else "sin arranque comprobado" in caught)
        if patched:
            print(case,"PASS")

if __name__=="__main__":
    base=Path(sys.argv[1])
    source=base.read_text(encoding="utf-8")
    assert hashlib.sha256(source.encode()).hexdigest()=="98ed81dfd1fe5c9909207b7a0c3b2adca2d697d636f6197a8c2949f490ada143"
    original={"sabiduria_luna.py":"VERSION = 33\n","telegram_luna.py":"SALDO = 1\n"}
    changed={"sabiduria_luna.py":"VERSION = 34\n","telegram_luna.py":"SALDO = 2\n"}
    h=lambda s:hashlib.sha256(s.encode()).hexdigest()
    manifest={h(original["sabiduria_luna.py"]):{
        n:{"base":h(v),"final":h(changed[n]),"ediciones":[(0,1,changed[n])]}
        for n,v in original.items()}}
    safe=candidate(source)
    one(source,False,"accepted_down",original,changed,manifest)
    for case in ("delayed","timeout","accepted_down","rollback_unavailable"):
        one(safe,True,case,original,changed,manifest)
    ns=load_main(safe,manifest)
    for estado, esperado in (("run: fixture; want down", False), ("run: fixture, paused", False),
                             ("run: fixture; normally down", True), ("down: fixture", False)):
        ns["servicio"]=lambda *args: subprocess.CompletedProcess(args,0,stdout=estado)
        assert ns["activo"]("luna-telegram") is esperado, estado
    print("runit_status_suffixes PASS")
    diff="".join(difflib.unified_diff(source.splitlines(True),safe.splitlines(True),
        fromfile="a/termux/"+base.name,tofile="b/termux/"+base.name))
    if len(sys.argv)>2:
        assert Path(sys.argv[2]).read_text(encoding="utf-8") == diff
    else:
        sys.stdout.write(diff)
