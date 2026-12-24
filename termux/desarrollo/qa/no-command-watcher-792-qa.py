"""QA only: reproduce stale watcher using exact .43 and .792 source copies.
Run in a DISPOSABLE Linux lab containing exact43/, exact792/ and 788.txt,
reconstructed and verified as in PR #1. Never run on the phone or publish
the generated package. Synthetic data, network-denied watcher, fixture
supervisor rather than Termux runit. Arguments: present, absent, failure.
"""
import os,sys,shutil,tempfile,subprocess,hashlib,json,selectors
from pathlib import Path
from unittest.mock import patch
ROOT=Path.cwd()
assert ROOT.name.startswith("luna-watcher-qa"), "Disposable lab directory required"
assert hashlib.sha256((ROOT/"exact43"/"luna_actualizador_motor.py").read_bytes()).hexdigest()=="2dca2696ba3b7abc3b6809c680befa12b8cf2cd718d073cf690e9f8f6e277c7e"
assert hashlib.sha256((ROOT/"exact43"/"luna_canal_entrega.py").read_bytes()).hexdigest()=="000730f9b7a8ffe000b5add5a1fe154e9fdd26aed523ee1cfa38161c7e4a2b31"
assert hashlib.sha256((ROOT/"788.txt").read_bytes()).hexdigest()=="5e9a695bd3f34e3aee5f9dc6bc14e696ccfbf3ac48b72dcaf075696d16718dec"
import ast, difflib,hashlib
from pathlib import Path
src=Path("exact43");new=Path("exact792")
base=hashlib.sha256((src/"sabiduria_luna.py").read_bytes()).hexdigest()
original=ast.literal_eval(ast.parse(Path("788.txt").read_text()).body[0].value)[base]
def desc(a,b):
    if a is None:
        return {"base":None,"final":hashlib.sha256(b.encode()).hexdigest(),"nuevo":b}
    old=a.splitlines(True); lines=b.splitlines(True)
    edits=[(i,j,"".join(lines[k:l])) for t,i,j,k,l in difflib.SequenceMatcher(None,old,lines,autojunk=False).get_opcodes() if t!="equal"]
    return {"base":hashlib.sha256(a.encode()).hexdigest(),"final":hashlib.sha256(b.encode()).hexdigest(),"ediciones":edits}
for n in ("telegram_luna.py","test_luna_coste_transporte_844_qa.py"):
    original[n]=desc((src/n).read_text() if (src/n).exists() else None,(new/n).read_text())
raw=("BASES = "+repr({base:original})+"\n").encode()
Path("package-792-local-only.txt").write_bytes(raw)
print(len(raw),hashlib.sha256(raw).hexdigest(),len(original))

assert hashlib.sha256((ROOT/"package-792-local-only.txt").read_bytes()).hexdigest()=="a1197e497cf6a9ab06370d476f667c831472340ceefacfbf428f079011438df8"

MODE=sys.argv[1] if len(sys.argv)>1 else 'present'
assert MODE in ('present','absent','failure')
fixture=Path(tempfile.mkdtemp(prefix="case-",dir=ROOT))
home=fixture/"home";home.mkdir();root=home/"luna";shutil.copytree(ROOT/"exact43",root)
os.environ.update(HOME=str(home),TMPDIR=str(fixture),PYTHONDONTWRITEBYTECODE="1")
sys.path.insert(0,str(root))
import luna_canal_entrega as channel,luna_actualizador_motor as motor
from automejora_luna import SistemaAutomejora
def sha(x):return hashlib.sha256(x.read_bytes()).hexdigest()
base=sha(root/"gestor_keys_luna.py")
synthetic={".env":b"BRAVE_SEARCH_API_KEY=SYNTHETIC_LUNA_QA_ONLY\n","memoria.json":b'{"synthetic":"history"}',"model.gguf":b"GGUF synthetic","estado.json":b'{"synthetic":1}'}
for n,b in synthetic.items(): (root/n).write_bytes(b)
assert SistemaAutomejora(root).sellar_version_buena()[0]
cmd=[sys.executable,"-u","-c",'# Only synthetic subprocess fixture. No HTTP, no real account.\nimport io,json,sys,socket\ndef denied(*a,**k): raise OSError("QA sockets denied")\nsocket.socket.connect=socket.socket.connect_ex=socket.create_connection=socket.getaddrinfo=denied\nimport gestor_keys_luna as g\ncalls=0\nclass Reply(io.BytesIO):\n    status=200\n    def getcode(self):return 200\ndef open_fixture(*a,**kw):\n    global calls\n    calls+=1\n    return Reply(b\'{}\')\nprint("READY",flush=True)\nfor command in sys.stdin:\n    if command.strip()=="check":\n        result=g.validar_clave(g.PROVEEDORES["brave"],"SYNTHETIC_LUNA_QA_ONLY",abridor=open_fixture)\n        print(json.dumps({"state":result.estado,"requests":calls}),flush=True)\n    else: break\n']
children={}
def start(name):
    if name in children and children[name].poll() is None: raise RuntimeError("duplicate "+name)
    if name=="luna-keys":
        p=subprocess.Popen(cmd,cwd=root,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,env={**os.environ,"HOME":str(home)})
        assert p.stdout.readline().strip()=="READY"
    else:
        p=subprocess.Popen([sys.executable,"-c","import time;time.sleep(120)"],cwd=root,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL)
    children[name]=p
def stop(name):
    p=children.get(name)
    if p and p.poll() is None:p.terminate();p.wait(timeout=5)
def check():
    p=children["luna-keys"];p.stdin.write("check\n");p.stdin.flush()
    sel=selectors.DefaultSelector();sel.register(p.stdout,selectors.EVENT_READ)
    assert sel.select(timeout=10),"watcher response timeout"
    sel.close();return json.loads(p.stdout.readline())
def service(action,name):
    trace.append((action,name))
    if action=="down":stop(name);return subprocess.CompletedProcess([],0,"","")
    if action=="up":
        if MODE=="failure" and name=="luna-telegram" and channel.version_local(root)=="8.0.44":
            return subprocess.CompletedProcess([],1,"","fixture startup failure")
        start(name);return subprocess.CompletedProcess([],0,"","")
    if action=="status":
        p=children.get(name);running=p is not None and p.poll() is None
        return subprocess.CompletedProcess([],0,("run: " if running else "down: ")+name,"")
    raise AssertionError((action,name))
for n in ["luna-telegram","luna-automejora"]+(["luna-keys"] if MODE!="absent" else []):start(n)
trace=[];notices=[];watcher_pid=children["luna-keys"].pid if MODE!="absent" else None
try:
    if MODE!="absent":
        before=check();assert before=={"state":"activa","requests":1},before
    raw=(ROOT/"package-792-local-only.txt").read_bytes()
    h=hashlib.sha256(raw).hexdigest()
    pin="a"*40
    catalog=json.dumps({"schema":1,"canal":"luna-termux-1","versiones":[{"desde":"8.0.43","version":"8.0.44","commit":pin,"sha256":h}]}).encode()
    calls=[]
    def read(url,limit):
        calls.append(url)
        if url==channel.CATALOGO:return catalog
        assert url==channel.ORIGEN+pin+"/termux/LUNA-Actualizacion-8.0.44.txt"
        assert len(raw)<=limit
        return raw
    original_which=shutil.which
    with patch.object(motor.shutil,"which",side_effect=lambda n,*a,**k: "/synthetic/sv" if n=="sv" else original_which(n,*a,**k)),patch.object(motor,"servicio",side_effect=service):
        result=channel.revisar(root,leer=read,avisar=lambda r,t:notices.append(t) or True,recursos=lambda:(True,"fixture"))
    assert all((root/n).read_bytes()==b for n,b in synthetic.items())
    assert len(notices)==1
    assert not (root/".luna_transaccion_actualizacion.json").exists()
    if MODE=="failure":
        assert result=="rechazada" and channel.version_local(root)=="8.0.43",channel.estado(root)
        assert sha(root/"gestor_keys_luna.py")==base
        assert channel.estado(root)["bloqueado"]==h
        for n in ("luna-telegram","luna-automejora","luna-keys"):assert children[n].poll() is None
        assert children["luna-keys"].pid==watcher_pid
        assert check()=={"state":"activa","requests":2}
        print("LUNA_QA_ORIGINAL_CHANNEL_ROLLBACK_OLD_WATCHER_UNCHANGED",flush=True)
        sys.exit(0)
    assert result=="instalada",channel.estado(root)
    assert sha(root/"gestor_keys_luna.py")==sha(ROOT/"exact792"/"gestor_keys_luna.py")!=base
    if MODE=="absent":
        assert "luna-keys" not in children
        assert not any(n=="luna-keys" for a,n in trace)
        print("LUNA_QA_ORIGINAL_CHANNEL_ABSENT_WATCHER_STAYS_ABSENT",flush=True)
        sys.exit(0)
    assert children["luna-keys"].pid==watcher_pid and children["luna-keys"].poll() is None
    assert not any(n=="luna-keys" for a,n in trace),trace
    after=check();assert after=={"state":"activa","requests":2},after
    print("LUNA_QA_ORIGINAL_CHANNEL_REPORTS_INSTALLED",result,"watcher_pid_unchanged=1","old_probe_after_file_update=1","synthetic_data_intact=1","single_telegram_fixture=1","notices=1",flush=True)
    print("LUNA_QA_GUARD_ABSENT_IN_RUNNING_OLD_WATCHER",after,flush=True)
    # Demonstrate what a guarded reload would achieve, but not a proof of
    # runit, physical restart or safe production authorization.
    stop("luna-keys");start("luna-keys");reloaded=check()
    assert reloaded=={"state":"coste_no_verificado","requests":0},reloaded
    print("LUNA_QA_EXPLICIT_FIXTURE_RELOAD_USES_NEW_GUARD",reloaded,flush=True)
finally:
    for n in list(children):stop(n)
