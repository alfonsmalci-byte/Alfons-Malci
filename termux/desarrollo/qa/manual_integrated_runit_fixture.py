"""QA integrated entry, exact .43->849, actual runit and watcher.
No network or physical phone; mains remain sleep fixtures. Original channel
revisar() tested while locked, and after abrupt installer death.
"""
from pathlib import Path
import hashlib,sys,os,json,shutil,subprocess,io,importlib,importlib.util
lab=Path(sys.argv[1]).resolve(strict=True)
sys.path.insert(0,str(lab))
from manual_integrated_qa import integrated,code_map,verify_seal,EXPECTED
from manual_lifecycle_qa import JOURNAL,ORIGINAL,WATCHER,MAINS
from manual_gate_qa import channel_lock
source=(lab/"manual_lifecycle_runit_fixture.py").read_text()
assert hashlib.sha256(source.encode()).hexdigest()=="2dde8c6efd2a78814943c928215dffc6b3fc11420bc928c83790c95317564d7e"
scope={"__name__":"integrated_fixture_defs","__file__":str(lab/"manual_lifecycle_runit_fixture.py")}
exec(compile(source[:source.index('run_case("manual-success",success)')],scope["__file__"],"exec"),scope)
old=scope["old"];new=scope["new"];package=scope["package"]
prepare=scope["prepare"];context=scope["context"];load_motor=scope["load_motor"]
Supervisor=scope["Supervisor"];data=scope["data"];code=scope["code"]
maps=json.loads((lab/"manual_849_code_maps.json").read_text())
assert maps=={"old":code_map(old),"new":code_map(new)}
class Resources:
    @staticmethod
    def memoria_kb():return {"MemAvailable":2*1024*1024}
    @staticmethod
    def mantenimiento_disponible():return True,"fixture"
def seed_seal(c):
    # The exact old fixture has no seal from physical .43. Construct
    # only a synthetic known-old seal for the tests; new seal is produced
    # by the real original motor, never fixture fabrication.
    base=c.root/".luna_last_good";base.mkdir(mode=0o700)
    for n in maps["old"]:shutil.copy2(c.root/n,base/n)
    (base/"manifest.json").write_text(json.dumps({"version":"8.0.43","files":maps["old"]}))
    assert verify_seal(c.root,maps["old"],"8.0.43")
def invoke(c,ask,**kwargs):
    screen=io.StringIO()
    result=integrated(c.root,c.home,load_motor(c.root),Resources,package,maps["old"],maps["new"],Supervisor(c),
                      ask=ask,screen=screen,**kwargs)
    return result,screen.getvalue()
def run(name,fn,**kwargs):
    c=prepare(name,**kwargs)
    try:
        with context(c):
            seed_seal(c);fn(c)
    finally:c.close()
def probe_channel(c):
    # Actual old canal.revisar must abort before callbacks as fd held
    # in DIFFERENT process. No real network/real Telegram.
    p=subprocess.run([sys.executable,"-I","-c","""
import sys
sys.path.insert(0,sys.argv[1])
from luna_canal_entrega import revisar
def fail(*a):raise AssertionError('callback called under lock')
print(revisar(sys.argv[1],leer=fail,instalar=fail,avisar=fail,recursos=fail))
""",str(c.root)],capture_output=True,text=True,timeout=10)
    assert p.returncode==0 and p.stdout.strip()=="ocupado",(p.returncode,p.stdout,p.stderr)
def success(c):
    provision=[]
    def ask(_):
        probe_channel(c);return "INSTALAR"
    def prepare_assets():provision.append(1);probe_channel(c)
    result,screen=invoke(c,ask,provision=prepare_assets)
    assert result=="installed",(result,screen)
    assert provision==[1] and "comprueba /version una sola vez" in screen
    code(c,"new");assert verify_seal(c.root,maps["new"],"8.0.44")
    assert all(not os.path.lexists(p/"down") for p in c.paths.values())
    print("INTEGRATED_REAL_CHANNEL_LOCK_AND_INSTALL_PASS",flush=True)
def cancel(c):
    def ask(_):
        probe_channel(c);return "NO"
    result,screen=invoke(c,ask,provision=lambda:(_ for _ in ()).throw(AssertionError("provision before confirmation")))
    assert result=="cancelled",(result,screen)
    assert "Cancelado" in screen and not c.calls
    code(c,"old");print("INTEGRATED_CANCEL_REAL_PREFLIGHT_PASS",flush=True)
def pause(c):
    (c.root/".luna_pausar_actualizaciones").touch()
    result,screen=invoke(c,lambda _:(_ for _ in ()).throw(AssertionError("prompted while paused")))
    assert result=="preflight_failed",(result,screen)
    assert (c.root/".luna_pausar_actualizaciones").is_file() and not c.calls
    code(c,"old");print("INTEGRATED_PAUSE_PRESERVED",flush=True)
def crash(c,stage):
    pid=os.fork()
    if pid==0:
        invoke(c,lambda _:"INSTALAR",checkpoint=lambda s:os._exit(79) if s==stage else None)
        os._exit(4)
    _,status=os.waitpid(pid,0)
    assert os.waitstatus_to_exitcode(status)==79,(stage,status)
    assert (c.root/JOURNAL).is_file() and (c.root/ORIGINAL).is_file()
def recover_direct(c):
    crash(c,"down:"+WATCHER)
    result,screen=invoke(c,lambda _:"RECUPERAR")
    assert result=="restored",(result,screen)
    code(c,"old");assert verify_seal(c.root,maps["old"],"8.0.43")
    assert all(not os.path.lexists(p/"down") for p in c.paths.values())
    print("INTEGRATED_RECOVER_ORIGINAL_JOURNAL_PASS",flush=True)
def recover_after_channel(c):
    crash(c,"ready:"+WATCHER)
    assert code_map(c.root)==maps["new"]
    # Reuse actual old channel with original motor functions except
    # absolute fixture service paths (no host runit services). Running
    # old recovery after process death is possible as OS releases flock.
    # It restores files and main services, but doesn't manage watcher.
    # Run in a separate process as in production.
    p=subprocess.run([sys.executable,"-I","-c","""
import sys,json,subprocess
from pathlib import Path
root=Path(sys.argv[1]);sys.path.insert(0,str(root))
import luna_canal_entrega as canal
import luna_actualizador_motor as motor
sv=sys.argv[2]; services=json.loads(sys.argv[3])
def service(op,n):
    return subprocess.run([sv,op,services[n]],capture_output=True,text=True,timeout=20)
motor.servicio=service
def no_install(*a):raise AssertionError("candidate publication not authorized")
def local_catalog(*a):return b'{"canal":"luna-termux-1","schema":1,"versiones":[]}'
result=canal.revisar(root,leer=local_catalog,instalar=no_install,avisar=lambda *_:True,recursos=lambda:(True,"fixture"))
print(result)
""",str(c.root),str(scope["scope"]["sv"]),json.dumps({n:str(p) for n,p in c.paths.items()})],
        capture_output=True,text=True,timeout=60)
    assert p.returncode==0 and p.stdout.strip()=="actual",(p.returncode,p.stdout,p.stderr)
    assert not (c.root/ORIGINAL).exists() and (c.root/JOURNAL).exists()
    assert code_map(c.root)==maps["old"]
    assert verify_seal(c.root,maps["old"],"8.0.43")
    # Manual journal still owns pauses. It must not be discarded simply
    # because the original channel already restored code.
    result,screen=invoke(c,lambda _:"RECUPERAR")
    assert result=="restored",(result,screen)
    code(c,"old")
    assert all(not os.path.lexists(p/"down") for p in c.paths.values())
    after=[x for x in c.records() if x["event"]=="start"]
    assert after[-1]["sha"]==scope["OLD"],after[-2:]
    print("INTEGRATED_RECOVER_AFTER_ORIGINAL_CHANNEL_RESTORE_PASS",flush=True)
run("integrated-success",success)
run("integrated-cancel",cancel)
run("integrated-pause",pause)
run("integrated-recover",recover_direct)
run("integrated-channel-recover",recover_after_channel)
print("INTEGRATED_5_CASES_REAL_RUNIT_NO_PHONE",flush=True)
