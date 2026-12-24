"""QA: real original motor preflight on exact .43 restored in synthetic HOME,
full verified 849 delta; explicitly cancel. No runit or production services
touched, no installation. Code-only cancellation test, not service proof."""
from pathlib import Path
import ast,hashlib,difflib,sys,os,shutil,tempfile,io,importlib.util,stat,json
from manual_installer_ui_qa import run,LOGDIR
from manual_gate_qa import channel_lock,gate_locked
from manual_lifecycle_qa import JOURNAL,ORIGINAL

base=Path(sys.argv[1]).resolve();old=base/"source43";new=base/"candidate"
def normal(s):return s.rstrip("\n")+"\n"
def h(s):return hashlib.sha256(normal(s).encode()).hexdigest()
def delta():
    changes={}
    for p in sorted(new.glob("*.py")):
        x=old/p.name;b=normal(p.read_text())
        if x.exists():
            a=normal(x.read_text())
            if a==b:continue
            assert p.name not in {"luna_actualizador_motor.py","luna_canal_entrega.py"}
            left,right=a.splitlines(keepends=True),b.splitlines(keepends=True)
            edits=[(i,j,"".join(right[k:l])) for tag,i,j,k,l in difflib.SequenceMatcher(None,left,right,autojunk=False).get_opcodes() if tag!="equal"]
            changes[p.name]={"base":h(a),"final":h(b),"ediciones":edits}
        else:changes[p.name]={"base":None,"final":h(b),"nuevo":b}
    return "BASES = "+repr({h((old/"sabiduria_luna.py").read_text()):changes})+"\n"
package=delta();expected="60dd9f34f0e99669ec5776c57526d5d51ab01358fa948362308b3b1f5f62b1b1"
assert hashlib.sha256(package.encode()).hexdigest()==expected
with tempfile.TemporaryDirectory(prefix="luna-real-preflight-qa-") as d:
    home=Path(d);root=home/"luna";root.mkdir(mode=0o700)
    for p in old.glob("*.py"):shutil.copy2(p,root/p.name)
    before={p.name:p.read_bytes() for p in root.glob("*.py")}
    (root/".env").write_bytes(b"synthetic config only");(root/"memoria_telegram.json").write_bytes(b'{"synthetic":true}')
    os.environ.update(HOME=str(home),TMPDIR=str(home))
    tempfile.tempdir=str(home)
    def load(name):
        spec=importlib.util.spec_from_file_location(name,root/(name+".py"))
        m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
    motor=load("luna_actualizador_motor");resources=load("luna_recursos")
    def inspect():
        if os.path.lexists(root/JOURNAL) or os.path.lexists(root/ORIGINAL):return "pending"
        return "old" if {p.name:p.read_bytes() for p in root.glob("*.py")}==before else "unknown"
    def preflight():
        gate_locked(root,package,expected,resources)
        motor.aplicar(root,package,"8.0.44",verificar=True)
        return inspect()=="old"
    def forbidden():raise AssertionError("installation callback must not execute")
    screen=io.StringIO()
    with channel_lock(root):
        result=run(home,inspect,preflight,forbidden,forbidden,ask=lambda _:"CANCELAR",screen=screen)
    assert result=="cancelled" and inspect()=="old"
    assert (root/".env").read_bytes()==b"synthetic config only"
    assert (root/"memoria_telegram.json").read_bytes()==b'{"synthetic":true}'
    log=list((home/LOGDIR).glob("comprobacion-*.log"))
    assert len(log)==1 and stat.S_IMODE(log[0].stat().st_mode)==0o600
    text=log[0].read_text()
    assert "849" in text and "SOLO VERIFICACIÓN" in text and "no existe" in text
    assert "no existe" not in screen.getvalue() and "Faltan:" not in screen.getvalue() and "/version" not in screen.getvalue()
    print(screen.getvalue(),end="")
    print("REAL_ORIGINAL_849_PREFLIGHT_LOG_PRIVATE_CANCELLED",flush=True)
