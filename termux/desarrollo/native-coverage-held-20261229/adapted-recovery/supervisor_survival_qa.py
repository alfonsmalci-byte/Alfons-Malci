"""Disposable native runsv custody and recovery fixture, no real service."""
import os,stat,subprocess,time,select,hashlib
from pathlib import Path
import fixture_helpers as q
import crash_transition_admission_qa as ta
def inode(p):
    st=p.lstat()
    if stat.S_ISLNK(st.st_mode):raise ta.Held("supervisor path symlink")
    return [st.st_dev,st.st_ino]
def read_bounded(p,limit=16384):
    with p.open('rb') as f:raw=f.read(limit+1)
    if len(raw)>limit:raise ta.Held("supervisor receipt bounds")
    return raw
def process(pid,base,env):
    pre=Path(env["PREFIX"]);exe=pre/"bin/runsv";sv=pre/"bin/sv"
    assert base.name.startswith("luna-admission-qa.") and base.resolve()==base
    proc=Path("/proc")/str(pid);service=base/"prefix/var/service/luna-actualizaciones"
    cmd=read_bounded(proc/"cmdline");st=read_bounded(proc/"stat")
    # comm can contain spaces or parentheses; fields after the final ')' begin at state (field 3).
    fields=st.rsplit(b")",1)[1].split()
    if fields[0] in (b"Z",b"X") or cmd!=os.fsencode(exe)+b"\0"+os.fsencode(service)+b"\0":
        raise ta.Held("supervisor command identity")
    pub=exe.stat();actual=(proc/"exe").stat()
    if (pub.st_dev,pub.st_ino)!=(actual.st_dev,actual.st_ino):raise ta.Held("supervisor executable identity")
    if os.stat(service).st_ino!=(proc/"cwd").stat().st_ino or os.stat(service).st_dev!=(proc/"cwd").stat().st_dev:raise ta.Held("supervisor cwd identity")
    return {"pid":pid,"start":int(fields[19]),"exe":[pub.st_dev,pub.st_ino],"exe_sha":ta.digest(read_bounded(exe,2**20)),
        "sv_sha":ta.digest(read_bounded(sv,2**20)),"service":str(service),"service_inode":inode(service),
        "supervise_inode":inode(service/"supervise"),"down_inode":inode(service/"down"),"run_sha":ta.entry(service/"run")}
def control(base,env,cmd):
    service=base/"prefix/var/service/luna-actualizaciones";sv=Path(env["PREFIX"])/"bin/sv"
    z=subprocess.run([str(sv),"-w","5",cmd,str(service)],env=env,capture_output=True,text=True,timeout=10)
    if z.returncode!=0:raise ta.Held("supervisor "+cmd+" failed")
    return z.stdout
def ready(fd,ms=0):
    poll=select.poll();poll.register(fd,select.POLLIN)
    result=poll.poll(ms)
    return bool(result and result[0][1]&select.POLLIN and not result[0][1]&(select.POLLERR|select.POLLNVAL))
def down(base,env):
    service=base/"prefix/var/service/luna-actualizaciones";p=service/"down"
    if p.is_symlink() or p.read_bytes()!=b"" or stat.S_IMODE(p.stat().st_mode)!=0o600 or "down:" not in control(base,env,"status"):
        raise ta.Held("supervisor down not verified")
def start(base,env,label):
    service=base/"prefix/var/service/luna-actualizaciones";log=base/(label+".log");exe=Path(env["PREFIX"])/"bin/runsv"
    with log.open("xb") as out:
        p=subprocess.Popen([str(exe),str(service)],env=env,cwd=base,stdout=out,stderr=subprocess.STDOUT)
    try:
        until=time.monotonic()+15
        status=service/"supervise/status"
        while not status.is_file() or status.stat().st_size!=20:
            if p.poll() is not None or time.monotonic()>=until:raise ta.Held("supervisor did not become ready")
            time.sleep(.04)
        while True:
            try:
                receipt=process(p.pid,base,env);down(base,env);break
            except (OSError,ta.Held):
                if p.poll() is not None or time.monotonic()>=until:raise
                time.sleep(.04)
        return p,log,receipt
    except BaseException:
        if p.poll() is None:p.terminate();p.wait(timeout=10)
        raise
def once(base,env,log,receipt,fd,marker):
    if ready(fd) or process(receipt["pid"],base,env)!=receipt:raise ta.Held("supervisor changed before once")
    down(base,env);before=read_bounded(log,65536);control(base,env,"once")
    until=time.monotonic()+40
    while True:
        raw=read_bounded(log,65536)
        if not raw.startswith(before):raise ta.Held("supervisor log changed")
        delta=raw[len(before):].decode()
        if marker in delta and "down:" in control(base,env,"status"):break
        if ready(fd) or time.monotonic()>=until:raise ta.Held("supervisor once not confirmed")
        time.sleep(.04)
    if delta.count(marker)!=1 or process(receipt["pid"],base,env)!=receipt:raise ta.Held("supervisor once identity mismatch")
    down(base,env)
    return delta
def reclaim(base,env,receipt):
    pid=receipt["pid"]
    fd=q.verified_pidfd(pid)
    try:
        if ready(fd) or process(pid,base,env)!=receipt:raise ta.Held("supervisor receipt mismatch")
        down(base,env)
        control(base,env,"exit")
        if not ready(fd,15000):raise ta.Held("exact supervisor exit not observed")
    finally:os.close(fd)
    print("RECOVERY_EXACT_RUNSV_PIDFD_EXIT_OBSERVED",flush=True)
def new_once(base,env):
    p,log,receipt=start(base,env,"recovered-runsv")
    fd=q.verified_pidfd(p.pid)
    try:
        delta=once(base,env,log,receipt,fd,"ADMISSION_OBSERVER_RETURNED_UNDER_SHARED_LEASE")
        assert "ACTUAL_CHANNEL_AVAILABLE_NO_PAYLOAD_OR_INSTALL resume 8.0.44 PASS" in delta and delta.count("ADMISSION_SHARED_LEASE_ACQUIRED")==1
        control(base,env,"exit");assert ready(fd,15000)
        p.wait(timeout=15);assert p.returncode==0
        print("RECOVERY_NEW_RUNSV_EXPLICIT_ONCE_AND_REAP_PASS",flush=True)
    finally:
        os.close(fd)
        if p.poll() is None:p.terminate();p.wait(timeout=10)
