"""Private QA: real shell exec of the new guarded entry; no service activation."""
import os,sys,fcntl,tempfile,stat,time,subprocess,shlex,hashlib
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def prove(root,pin,private,env):
    import luna_canal_entrega as legacy
    assert sha(Path(legacy.__file__))=="000730f9b7a8ffe000b5add5a1fe154e9fdd26aed523ee1cfa38161c7e4a2b31"
    # Exact legacy generator, intercepted service controls; no actual sv.
    base=Path(tempfile.mkdtemp(prefix="luna-admission-qa."))
    prefix=base/"prefix";(prefix/"var/service").mkdir(parents=True)
    with patch.dict(os.environ,{"PREFIX":str(prefix)}),patch("shutil.which",return_value="/synthetic/sv"),patch("subprocess.run",return_value=SimpleNamespace(returncode=0,stdout=b"run: fixture")),patch("time.sleep"):
        legacy.instalar_servicio(root)
    legacy_run=prefix/"var/service/luna-actualizaciones/run"
    old=legacy_run.read_bytes()
    assert old==("#!"+str(prefix/"bin/sh")+"\nexec "+shlex.quote(sys.executable)+" "+shlex.quote(str(root/"luna_canal_entrega.py"))+" --daemon >/dev/null 2>&1\n").encode()
    assert b"-I -S -B" not in old and b"luna_canal_observador" not in old
    print("LEGACY_SERVICE_GENERATOR_EXACT_DIRECT_AUTO_CHANNEL_NO_ADMISSION",flush=True)
    lock=base/"admission";lock.write_bytes(b"OPEN\n");lock.chmod(0o600);st=lock.stat()
    fd=os.open(lock,os.O_RDWR|os.O_NOFOLLOW|os.O_CLOEXEC)
    assert os.get_inheritable(fd) is False
    assert env["LUNA_QA_APP_PREFIX"]=="/data/data/com.termux/files/usr"
    native_prefix=Path(env["PREFIX"]); shell=native_prefix/"bin/sh"
    assert shell.resolve()==(Path(env["LUNA_QA_APP_PREFIX"])/"bin/sh").resolve() and shell.is_file()
    wrapper=base/"run.new"
    cmd=[sys.executable,"-I","-S","-B",str(private/"channel_admission_qa.py"),str(lock),str(st.st_dev),str(st.st_ino),str(root),pin]
    body=("#!"+str(shell)+"\nexec "+shlex.join(cmd)+' "$1"\n').encode()
    wrapper.write_bytes(body);wrapper.chmod(0o700)
    assert legacy_run.read_bytes()==old and wrapper.read_bytes()!=old
    # Trust must be supplied by an outside receipt, never self-asserted live run.
    expected=hashlib.sha256(body).hexdigest()
    def launch(mode):
        assert not wrapper.is_symlink() and sha(wrapper)==expected and stat.S_IMODE(wrapper.stat().st_mode)==0o700
        return subprocess.Popen([str(wrapper),mode],env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    def finish(p,rc,marker):
        out,err=p.communicate(timeout=40)
        assert p.returncode==rc and marker in out,(p.returncode,out,err)
        return out
    state=root/"estado_actualizaciones.json";initial=state.read_bytes()
    # While an exclusive transaction fence is held, no product import/callback.
    fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
    out=finish(launch("resume"),2,"ADMISSION_HELD")
    assert "ADMISSION_SHARED_LEASE_ACQUIRED" not in out and state.read_bytes()==initial
    # A separate controller actually dies after the CLOSED write+fsync.
    fcntl.flock(fd,fcntl.LOCK_UN)
    controller_code='import os,sys,fcntl,time; f=os.open(sys.argv[1],os.O_RDWR|os.O_NOFOLLOW); fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB); os.pwrite(f,b"CLOSED\\n",0); os.ftruncate(f,7); os.fsync(f); print("DURABLE_CLOSED",flush=True); time.sleep(60)'
    ctl=subprocess.Popen([sys.executable,"-I","-S","-B","-c",controller_code,str(lock)],env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    try:
        assert ctl.stdout.readline().strip()=="DURABLE_CLOSED"
        ctl.kill();ctl.communicate(timeout=10);assert ctl.returncode==-9
    finally:
        if ctl.poll() is None:ctl.kill();ctl.communicate(timeout=10)
    out=finish(launch("resume"),2,"ADMISSION_HELD")
    assert "ADMISSION_SHARED_LEASE_ACQUIRED" not in out and state.read_bytes()==initial
    print("ACTUAL_SHELL_ENTRY_EXCLUSIVE_AND_DURABLE_CLOSURE_AFTER_SIGKILL_HOLD",flush=True)
    fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);os.pwrite(fd,b"OPEN\n",0);os.ftruncate(fd,5);os.fsync(fd);fcntl.flock(fd,fcntl.LOCK_UN)
    # Even an externally accepted wrapper with a wrong policy pin cannot
    # reach the managed observer; pending transaction is an independent gate.
    wrong=base/"run.wrong-policy"
    wrong.write_bytes(body.replace(pin.encode(),b"0"*64));wrong.chmod(0o700)
    assert wrong.read_bytes()!=body
    pbad=subprocess.Popen([str(wrong),"resume"],env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    out,err=pbad.communicate(timeout=40)
    assert pbad.returncode!=0 and "ADMISSION_SHARED_LEASE_ACQUIRED" in out and "AUTHENTICATED_CHANNEL_OBSERVER_MANAGED_IMPORT_PASS" not in out and "policy bytes or mode" in err,(out,err)
    assert state.read_bytes()==initial
    journal=root/".luna_transaccion_actualizacion.json"
    assert not os.path.lexists(journal);journal.symlink_to(root/"synthetic-missing-journal")
    pbad=launch("resume");out,err=pbad.communicate(timeout=40)
    assert pbad.returncode!=0 and "ADMISSION_SHARED_LEASE_ACQUIRED" in out and "pending transition" in err and "AUTHENTICATED_CHANNEL_OBSERVER_MANAGED_IMPORT_PASS" not in out,(out,err)
    assert journal.is_symlink() and state.read_bytes()==initial
    # Remove our synthetic test link only, not a real journal.
    journal.unlink()
    print("WRONG_POLICY_AND_UNRESOLVED_JOURNAL_PREVENT_OBSERVER_CALLBACK",flush=True)
    # A real admitted observer process keeps the shared lease while its
    # synthetic catalog callback is paused, not just while importing.
    for flag in ("channel-entered","channel-continue"):
        q=root/flag
        if q.exists():q.unlink() # only synthetic fixture flags
    p=launch("active")
    try:
        until=time.monotonic()+15
        while not (root/"channel-entered").is_file():
            assert p.poll() is None and time.monotonic()<until
            time.sleep(.02)
        try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:pass
        else:raise AssertionError("admitted writer not fenced")
        assert state.read_bytes()==initial
        (root/"channel-continue").touch()
        out=finish(p,0,"ADMISSION_OBSERVER_RETURNED_UNDER_SHARED_LEASE")
        assert "AUTHENTICATED_CHANNEL_OBSERVER_MANAGED_IMPORT_PASS" in out and "ACTUAL_CHANNEL_AVAILABLE_NO_PAYLOAD_OR_INSTALL active 8.0.44 PASS" in out
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        print("ACTUAL_ADMITTED_OBSERVER_BLOCKS_EXCLUSIVE_UNTIL_EXIT",flush=True)
    finally:
        if p.poll() is None:
            (root/"channel-continue").touch();p.communicate(timeout=40)
    # Real runsv, in an isolated directory; no existing user service touched.
    runit_prove(base,root,wrapper,expected,fd,env,shell)
    # Keep gate closed; stale/wrong lock and modified/symlink wrapper refuse.
    os.pwrite(fd,b"CLOSED\n",0);os.ftruncate(fd,7);os.fsync(fd);fcntl.flock(fd,fcntl.LOCK_UN)
    new_state=state.read_bytes()
    lock.rename(base/"retained-original-lock")
    lock.write_bytes(b"OPEN\n");lock.chmod(0o600)
    out=finish(launch("resume"),2,"ADMISSION_HELD")
    assert "ADMISSION_SHARED_LEASE_ACQUIRED" not in out and state.read_bytes()==new_state
    wrapper.rename(base/"retained-original-wrapper");wrapper.write_bytes(body+b"# changed\n");wrapper.chmod(0o700)
    try:launch("resume")
    except AssertionError:pass
    else:raise AssertionError("unverified wrapper admitted")
    assert legacy_run.read_bytes()==old
    os.close(fd)
    print("REPLACED_GATE_AND_WRAPPER_REFUSED_ORIGINAL_LEGACY_PRESERVED",flush=True)

def runit_prove(base,root,wrapper,expected,fd,env,shell):
    prefix=Path(env["PREFIX"])
    runsv=prefix/"bin/runsv";sv=prefix/"bin/sv"
    assert all(p.is_file() and os.access(p,os.X_OK) for p in (runsv,sv))
    service=base/"managed-channel-service";service.mkdir(mode=0o700)
    (service/"down").touch()
    log=service/"observer.log"
    # Exact shell route to independently verified QA launcher. Use explicit
    # runsv once; no daemon or auto-start; down sentinel stays in place.
    run=service/"run"
    raw=("#!"+str(shell)+"\nexec "+shlex.join([str(wrapper),"active"])+" >"+shlex.quote(str(log))+" 2>&1\n").encode()
    run.write_bytes(raw);run.chmod(0o700);assert run.read_bytes()==raw and sha(wrapper)==expected
    srv=subprocess.Popen([str(runsv),str(service)],cwd=base,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    def ctl(cmd):
        z=subprocess.run([str(sv),"-w","5",cmd,str(service)],env=env,capture_output=True,text=True,timeout=10)
        assert z.returncode==0,(cmd,z.stdout,z.stderr)
        return z.stdout
    def wait(cond):
        until=time.monotonic()+45
        while not cond():
            assert srv.poll() is None and time.monotonic()<until
            time.sleep(.05)
    def text():
        return log.read_text() if log.exists() else ""
    state=root/"estado_actualizaciones.json";before=state.read_bytes()
    try:
        wait(lambda:(service/"supervise/status").is_file() and (service/"supervise/status").stat().st_size==20)
        assert "down:" in ctl("status") and not log.exists()
        # The parent still holds the exclusive lease, but use the persistent
        # marker to demonstrate a restarted runsv child remains held.
        os.pwrite(fd,b"CLOSED\n",0);os.ftruncate(fd,7);os.fsync(fd);fcntl.flock(fd,fcntl.LOCK_UN)
        ctl("once");wait(lambda:"ADMISSION_HELD" in text() and "down:" in ctl("status"))
        assert text().count("ADMISSION_HELD")==1 and "ADMISSION_SHARED_LEASE_ACQUIRED" not in text() and state.read_bytes()==before
        time.sleep(1.1);assert text().count("ADMISSION_HELD")==1 and "down:" in ctl("status")
        print("NATIVE_RUNSV_ONCE_DURABLE_CLOSED_REFUSES_NO_STATE_WRITE",flush=True)
        for flag in ("channel-entered","channel-continue"):
            q=root/flag
            if q.exists():q.unlink()
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);os.pwrite(fd,b"OPEN\n",0);os.ftruncate(fd,5);os.fsync(fd);fcntl.flock(fd,fcntl.LOCK_UN)
        ctl("once");wait(lambda:(root/"channel-entered").is_file())
        assert "run:" in ctl("status") and "ADMISSION_SHARED_LEASE_ACQUIRED" in text()
        try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:pass
        else:raise AssertionError("runsv child not fenced")
        (root/"channel-continue").touch()
        wait(lambda:"ADMISSION_OBSERVER_RETURNED_UNDER_SHARED_LEASE" in text() and "down:" in ctl("status"))
        assert text().count("ADMISSION_OBSERVER_RETURNED_UNDER_SHARED_LEASE")==1 and "ACTUAL_CHANNEL_AVAILABLE_NO_PAYLOAD_OR_INSTALL active 8.0.44 PASS" in text()
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        time.sleep(1.1);assert "down:" in ctl("status") and text().count("ADMISSION_SHARED_LEASE_ACQUIRED")==1
        print("NATIVE_RUNSV_AUTHENTICATED_OBSERVER_FENCED_UNTIL_EXIT_NO_RESTART",flush=True)
        ctl("exit");out,err=srv.communicate(timeout=15);assert srv.returncode==0,(out,err)
        assert (service/"down").exists() and run.read_bytes()==raw and sha(wrapper)==expected
        print("NATIVE_RUNSV_ISOLATED_EXIT_AND_WRAPPER_PINS_PASS",flush=True)
    finally:
        if srv.poll() is None:
            (root/"channel-continue").touch(exist_ok=True)
            try:ctl("exit");srv.communicate(timeout=15)
            except BaseException:srv.terminate();srv.communicate(timeout=10)
