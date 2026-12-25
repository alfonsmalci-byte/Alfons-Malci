"""Actual signed-package Python/runit under a disposable Termux app UID.
Exact .43 source, synthetic Telegram HTTP transport and fixture data.
Only read-only entry gate, no native update or physical phone.
Real automejora process is held by a fixture flock; full daemon cycles
were already tested on host, not claimed here.
"""
import contextlib,fcntl,hashlib,json,os,shutil,signal,subprocess,sys,time,zipfile
from pathlib import Path
assert os.getuid()>=10000 and sys.flags.isolated
source=Path(sys.argv[1]).resolve(strict=True)
base=Path(sys.argv[2]).resolve(strict=True)
assert source==base/"native-entry" and base.name=="luna-qa"
bundle=source/"preflight.pyz"
assert bundle.is_file()
r=subprocess.run([sys.executable,"-I",str(bundle),"--verificar-paquete"],capture_output=True,text=True,timeout=15)
assert r.returncode==0 and r.stdout.strip()=="LUNA_QA_PAQUETE_INTEGRO_SIN_INSTALAR"
print("NATIVE_ENTRY_ZIPAPP_ISOLATED_IMPORT_PASS",flush=True)
r=subprocess.run([sys.executable,"-I",str(bundle),"--check"],capture_output=True,text=True,timeout=15)
assert r.returncode==1 and "No se instaló nada" in r.stdout
print("NATIVE_ENTRY_STAGED_PREFIX_NOT_PRODUCTION_PASS",flush=True)
sys.path.insert(0,str(bundle))
from manual_entry_preflight_qa import layout,adapter_for,preflight,inspect_locked,existing_lock,maps_from_bytes
from manual_gate_qa import LOCK
from manual_integrated_941_qa import code_map,verify_seal
from runit_identity_strict_qa import consumer_lock
with zipfile.ZipFile(bundle) as z:
    map_bytes=z.read("manual_1126_installed_maps.json")
    package=z.read("delta.literal").decode()
    boot=z.read("old_boot_qa.sh")
maps=maps_from_bytes(map_bytes)
home=base/"home";home.mkdir(mode=0o700)
prefix=base/"usr"
root=home/"luna";shutil.copytree(source/"exact43",root,ignore=shutil.ignore_patterns("__pycache__"))
assert code_map(root)==maps["old"]
seal=root/".luna_last_good";seal.mkdir(mode=0o700)
for n in maps["old"]:shutil.copy2(root/n,seal/n)
(seal/"manifest.json").write_text(json.dumps({"version":"8.0.43","files":maps["old"]}))
assert verify_seal(root,maps["old"],"8.0.43")
values={".env":"BRAVE_SEARCH_API_KEY=SYNTHETIC_BRAVE_QA\nTELEGRAM_TOKEN=123:SYNTHETIC_TELEGRAM_QA\nGROQ_API_KEY=SYNTHETIC_GROQ_QA\n", ".telegram_owner":"123\n","memoria_telegram.json":'{"123":[]}',"memoria.json":'{"synthetic":"history"}'}
for n,v in values.items():
    p=root/n;p.write_text(v);p.chmod(0o600)
(root/LOCK).touch(mode=0o600)
hook=base/"hook";hook.mkdir(mode=0o700)
(hook/"sitecustomize.py").write_text(r'''
import io,json,os,socket,sys,time,urllib.parse,urllib.request
from pathlib import Path
def deny(*a,**k):raise OSError("QA: no external network")
socket.socket.connect=socket.socket.connect_ex=socket.create_connection=socket.getaddrinfo=deny
class Reply(io.BytesIO):
    status=200
    def getcode(self):return self.status
def synthetic(req,*a,**k):
    u=urllib.parse.urlsplit(req.full_url)
    if u.hostname=="api.telegram.org":
        m=u.path.rsplit("/",1)[-1]
        if m=="getMe":return Reply(b'{"ok":true,"result":{"id":123,"is_bot":true,"username":"qa_bot"}}')
        if m=="getUpdates":
            time.sleep(.2)
            return Reply(b'{"ok":true,"result":[]}')
        if m=="getMyCommands":return Reply(b'{"ok":true,"result":[]}')
        if m in ("deleteWebhook","setMyCommands","sendChatAction","sendMessage"):return Reply(b'{"ok":true,"result":true}')
    if u.hostname=="api.search.brave.com" and u.path=="/res/v1/web/search":return Reply(b"{}")
    if u.hostname=="api.groq.com" and u.path=="/openai/v1/models":return Reply(b"{}")
    raise AssertionError("unexpected synthetic request")
class Opener:
    def open(self,req,*a,**k):return synthetic(req,*a,**k)
urllib.request.urlopen=synthetic
urllib.request.build_opener=lambda *a,**k:Opener()
''')
services=prefix/"var/service";services.mkdir(parents=True,mode=0o700,exist_ok=True)
os.environ["HOME"]=str(home);os.environ["PREFIX"]=str(prefix)
env=dict(os.environ,HOME=str(home),PREFIX=str(prefix),PYTHONPATH=str(hook),PYTHONDONTWRITEBYTECODE="1")
sup={}
def start(name, script, args):
    p=services/name;p.mkdir(mode=0o700)
    run=p/"run"
    run.write_text("#!"+str(prefix/"bin/sh")+'\ncd "$HOME/luna" || exit 1\nexec "$PREFIX/bin/python" -u "$HOME/luna/'+script+'"'+args+'\n')
    run.chmod(0o700)
    sup[name]=subprocess.Popen([str(prefix/"bin/runsv"),str(p)],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
def wait(fn,timeout=75):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        try:
            v=fn()
            if v:return v
        except (OSError,ValueError,RuntimeError,KeyError):pass
        time.sleep(.25)
    raise RuntimeError("native fixture not ready")
lock=(root/".luna_automejora.lock").open("a+");fcntl.flock(lock,fcntl.LOCK_EX)
try:
    start("luna-telegram","telegram_luna.py"," 2>&1")
    start("luna-automejora","automejora_luna.py"," --daemon --no-notify")
    start("luna-keys","gestor_keys_luna.py"," servicio")
    def ready():
        l=layout(home,prefix,executable=sys.executable)
        supv=adapter_for(l)
        states={n:supv.observe(n) for n in sup}
        return l if all(s["state"]=="running" and not s["marker"] for s in states.values()) and consumer_lock(root/".luna_telegram.lock",states["luna-telegram"]["pid"]) and l.state.is_file() else None
    l=wait(ready)
    before={n:(root/n).read_bytes() for n in values}
    assert preflight(l,package,map_bytes,boot)=="BASE_43_COMPROBADA"
    assert code_map(root)==maps["old"] and all((root/n).read_bytes()==v for n,v in before.items())
    print("NATIVE_ENTRY_EXACT43_REAL_RUNIT_GATE_PASS",flush=True)
    # Negative cases are only synthetic fixture files, restored locally.
    with existing_lock(root):
        try:preflight(l,package,map_bytes,boot)
        except BlockingIOError:pass
        else:raise AssertionError("busy lock accepted")
    p=root/"unexpected.py";p.write_text("raise AssertionError('not executed')")
    try:
        try:preflight(l,package,map_bytes,boot)
        except RuntimeError:pass
        else:raise AssertionError("unknown code accepted")
    finally:p.unlink()
    assert preflight(l,package,map_bytes,boot)=="BASE_43_COMPROBADA"
    assert all((root/n).read_bytes()==v for n,v in before.items())
    print("NATIVE_ENTRY_READONLY_REJECTION_AND_PRESERVATION_PASS",flush=True)
finally:
    for n,p in sup.items():
        subprocess.run([str(prefix/"bin/sv"),"exit",str(services/n)],capture_output=True,timeout=10)
        try:p.wait(timeout=10)
        except subprocess.TimeoutExpired:
            os.killpg(p.pid,signal.SIGTERM);p.wait(timeout=5)
    lock.close()
    assert all(p.poll() is not None for p in sup.values())
print("NATIVE_ENTRY_FIXTURE_CLOSED",flush=True)
