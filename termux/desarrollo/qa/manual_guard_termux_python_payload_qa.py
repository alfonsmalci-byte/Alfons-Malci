"""Disposable official Termux app / verified staged Python package payload only. No account,
real Luna services, phone, root execution or external network."""
import os,sys,stat,time,fcntl,subprocess,re,signal,json,tempfile,errno
from pathlib import Path
from provision_parent_guard_qa import bind_parent,publish_no_replace,sync_dir
from runit_identity_strict_qa import RunitAdapter,consumer_lock,process_identity,Transient
from run_script_env_gate_qa import validate_dir,verify_runsv_environment
from luna_entrega_telegram import RegistroEntrega,CicloSondeo,identidad,reloj_presente
SRC=Path(__file__).resolve().parent
PREFIX=Path(os.environ["PREFIX"]).resolve()
HOME=Path.home().resolve()
assert Path(os.environ["LUNA_QA_APP_PREFIX"]).resolve()==Path("/data/data/com.termux/files/usr").resolve()
assert PREFIX==(HOME/"luna-qa/runtime").resolve()
assert sys.version_info[:3]==(3,14,11) and os.uname().machine=="x86_64"
assert os.getuid()>=10000
domain=Path("/proc/self/attr/current").read_text().strip().split(":")[2]
assert domain.startswith("untrusted_app"),"expected actual Termux terminal app domain"
assert Path(sys.executable).resolve().is_relative_to(PREFIX/"bin")
assert reloj_presente() is not None
print("TERMUX_PYTHON_ACTUAL_APP_UID_CLOCK_PASS",flush=True)
base=Path(tempfile.mkdtemp(prefix="qa-guard-",dir=HOME))
base.chmod(0o700)
a=base/"source";b=base/"destination";a.mkdir();b.mkdir()
try:publish_no_replace(a,b)
except OSError as e:assert e.errno==errno.EEXIST
else:raise AssertionError("existing directory replaced")
assert a.is_dir() and b.is_dir()
c=base/"published";publish_no_replace(a,c);sync_dir(base);assert c.is_dir() and not a.exists()
print("TERMUX_PYTHON_RENAME_FSYNC_PASS",flush=True)
r=RegistroEntrega(base,bot_id=123)
item={"update_id":500,"message":{"message_id":500,"date":1790000000,"chat":{"id":42}}}
f,d=identidad(item);r.reservar(500,42,f,d);r.finalizar(True)
r.confirmar_sondeo(501,[])
r=RegistroEntrega(base,bot_id=123)
new={"update_id":5,"message":{"message_id":5,"date":1790000000+8*86400,"chat":{"id":42}}}
assert r.planificar([new])==[new]
f,d=identidad(new);r.reservar(5,42,f,d);r.finalizar(True)
assert RegistroEntrega(base,bot_id=123).offset==6
print("TERMUX_PYTHON_RECEIPT_EPOCH_PASS",flush=True)
try:bind_parent(1)
except RuntimeError:pass
else:raise AssertionError("invalid parent accepted")
ready=base/"pdeath-ready"
parent_code="""import os,subprocess,sys,time
subprocess.Popen([sys.executable,'-I','-c',sys.argv[1],sys.argv[2],sys.argv[3],str(os.getpid())])
deadline=time.monotonic()+10
while not os.path.exists(sys.argv[3]) and time.monotonic()<deadline: time.sleep(.05)
os._exit(79 if os.path.exists(sys.argv[3]) else 78)
"""
child_code="""import os,sys,time
sys.path.insert(0,sys.argv[1])
from provision_parent_guard_qa import bind_parent
bind_parent(int(sys.argv[3]))
with open(sys.argv[2],'x') as f:f.write(str(os.getpid()))
time.sleep(30)
"""
p=subprocess.run([sys.executable,"-I","-c",parent_code,child_code,str(SRC),str(ready)],timeout=15)
assert p.returncode==79
pid=int(ready.read_text())
deadline=time.monotonic()+5
while time.monotonic()<deadline:
    try:s=(Path("/proc")/str(pid)/"stat").read_text().rsplit(")",1)[1].split()
    except FileNotFoundError:break
    if s[0]=="Z":break
    time.sleep(.05)
else:raise AssertionError("parent death did not stop exact fixture")
print("TERMUX_PYTHON_PDEATHSIG_PASS",flush=True)
# Signed Termux runit payload, only our synthetic app-UID child.
home=base/"home";root=home/"luna";root.mkdir(parents=True,mode=0o700)
services=base/"services";service=services/"luna-telegram";service.mkdir(parents=True,mode=0o700)
script=root/"telegram_luna.py"
script.write_text("""import fcntl,os,time
from pathlib import Path
p=Path(__file__).resolve().parent/'.luna_telegram.lock'
with p.open('w') as f:
 os.fchmod(f.fileno(),0o600);fcntl.flock(f.fileno(),fcntl.LOCK_EX);f.write(str(os.getpid()));f.flush();time.sleep(90)
""")
run=service/"run"
run.write_text('#!'+str(PREFIX/'bin/sh')+'\ncd "$HOME/luna" || exit 1\nexec "$PREFIX/bin/python" -u "$HOME/luna/telegram_luna.py" 2>&1\n')
run.chmod(0o700)
runsv=PREFIX/"bin/runsv";sv=PREFIX/"bin/sv";py=PREFIX/"bin/python"
env=dict(os.environ,HOME=str(home),PREFIX=str(PREFIX))
with (base/"runsv.log").open("wb") as out:
    supervisor=subprocess.Popen([str(runsv),str(service)],env=env,stdout=out,stderr=out,start_new_session=True)
try:
    deadline=time.monotonic()+15
    while time.monotonic()<deadline:
        if supervisor.poll() is not None:raise AssertionError("runsv stopped")
        try:
            if verify_runsv_environment(service,runsv,home,PREFIX):break
        except (RuntimeError,FileNotFoundError):pass
        time.sleep(.1)
    else:raise AssertionError("Termux runsv environment not verified")
    print("TERMUX_PYTHON_RUNSV_ENV_PASS",flush=True)
    adapter=RunitAdapter(root,services,base,sv,runsv,py,base/"state",
        run_validator=lambda p,n:validate_dir(p,n,root,PREFIX,py,runsv=runsv))
    while time.monotonic()<deadline:
        try:
            state=adapter.observe("luna-telegram")
            if state["state"]=="running" and consumer_lock(root/".luna_telegram.lock",state["pid"]):break
        except Transient:pass
        time.sleep(.1)
    else:raise AssertionError("strict actual Termux runsv identity/lock not verified")
    assert adapter.ready("luna-telegram",None,"new")
    print("TERMUX_PYTHON_RUNSV_IDENTITY_FLOCK_PASS",flush=True)
finally:
    # Only the private fixture service, no host/phone supervisor.
    subprocess.run([str(sv),"exit",str(service)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=10)
    supervisor.wait(timeout=10)
print("TERMUX_PYTHON_GUARD_QA_PASS",flush=True)
