"""Full automatic audit case gate in a disposable verified tree."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def deny(event,args):
    if event.startswith(("socket.","subprocess.","os.system","os.exec","os.spawn","os.posix_spawn")):
        raise AssertionError("unexpected external action")

def main():
    assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
    root=Path(sys.argv[1]).resolve(strict=True)
    m=Path(sys.argv[2])
    assert sha(m)=="2a013ae0fc1a4b4d549d5f3c59935642dcdd38d69f93fc44c05f18c11cb92846"
    expected=json.loads(m.read_text())
    assert expected["luna_auditoria_capacidades.py"]=="bf9e98237b17d7485f1a4b9741d2ab7e2847fcd1150610396438613dd5e0a77e"
    expected["luna_auditoria_capacidades.py"]="53977f75dc84b670933bdc5450dd2aa2d5534a8ca03bfb9f20b1adbf80f8308b"
    def verify():
        fs=list(root.glob("*.py"))
        assert len(fs)==len(expected)==206 and all(p.is_file() and not p.is_symlink() for p in fs)
        assert {p.name:sha(p) for p in fs}==expected
    verify()
    sys.path.insert(0,str(root))
    sys.addaudithook(deny)
    import luna_auditoria_capacidades as a
    import telegram_luna as tl
    assert sha(Path(a.__file__))==expected["luna_auditoria_capacidades.py"]
    assert sha(Path(tl.__file__))==expected["telegram_luna.py"]
    cases=[x for x in a.CASOS if x[0]=="Fecha y hora local"]
    assert cases==[("Fecha y hora local","local",a.reloj_local)] and tuple(a.CASOS)==a._CASOS_ORIGINALES
    def run(want):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)
            assert a.ejecutar(p,casos=cases,notificar=False)=="terminada"
            report=json.loads((p/a.ARCHIVO).read_text())
            assert report["fuente"]=="control aislado"
            assert len(report["casos"])==1
            case=report["casos"][0]
            assert case["nombre"]=="Fecha y hora local" and case["estado"]==want,case
            assert case["alcance"]==a.ALCANCE_QA
            print("CLOCK_AUTOMATIC_AUDIT_RESULT",want,case["detalle"],flush=True)
    # Isolate RAM availability for the directed QA; product guard stays unchanged.
    with patch.object(a,"mantenimiento_disponible",return_value=(True,"QA")):
        run("ok")
        with patch.object(tl,"_reloj_local_responder",return_value="No sé la hora."):
            run("fallo")
        with patch.object(tl,"_reloj_local_intencion",return_value=None):
            run("fallo")
        run("ok")
    verify()
    print("CLOCK_AUTO_AUDIT_POSITIVE_TWO_REGRESSIONS_RECOVERY_MAP206_PASS",flush=True)

if __name__=="__main__":main()
