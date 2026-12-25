"""Read-only capability test for Termux native runit/identity gate.
Synthetic service only, never on a user handset. No provider, real data,
boot service or external network. Does not start any Luna production service.
"""
from pathlib import Path
import os,sys,stat,subprocess,tempfile,time,signal
def check(label,fn):
    try:
        v=fn();print(label,"PASS" if v else "FAIL",flush=True);return bool(v)
    except (OSError,ValueError,RuntimeError) as e:
        print(label,"UNAVAILABLE",type(e).__name__,getattr(e,"errno",None),flush=True);return False

def main():
    prefix=Path(os.environ["PREFIX"]).resolve(strict=True)
    python=(prefix/"bin/python").resolve(strict=True)
    assert os.getuid()>=10000
    for cmd in ("runsv","sv","python","sh"):
        assert (prefix/"bin"/cmd).is_file()
    import runit_identity_strict_qa as identity
    from run_script_env_gate_qa import validate_dir
    boot=check("TERMUX_NATIVE_BOOT_ID",lambda:len(Path("/proc/sys/kernel/random/boot_id").read_text().strip())==36)
    check("TERMUX_NATIVE_PROC_SELF_PID_STAT",lambda:Path(f"/proc/{os.getpid()}/stat").is_file() and bool(Path(f"/proc/{os.getpid()}/stat").read_bytes()))
    with tempfile.TemporaryDirectory(prefix="native-runit-",dir=Path.home()) as d:
        base=Path(d);home=base/"home";root=home/"luna";root.mkdir(parents=True,mode=0o700)
        services=base/"services";service=services/"luna-telegram";service.mkdir(parents=True,mode=0o700)
        # A local fixture acquires the same lock grammar as Telegram. No bot,
        # token, request, real state or fake production proof.
        script=root/"telegram_luna.py"
        script.write_text("import fcntl,os,time\nfrom pathlib import Path\np=Path(__file__).parent/'.luna_telegram.lock'\nwith p.open('w') as f:\n os.chmod(p,0o600);fcntl.flock(f,fcntl.LOCK_EX);f.write(str(os.getpid()));f.flush();time.sleep(60)\n")
        script.chmod(0o600)
        run=service/"run"
        run.write_text("#!"+str(prefix/"bin/sh")+'\ncd "$HOME/luna" || exit 1\nexec "$PREFIX/bin/python" -u "$HOME/luna/telegram_luna.py" 2>&1\n');run.chmod(0o700)
        env=dict(os.environ,HOME=str(home),PREFIX=str(prefix))
        sup=subprocess.Popen([str(prefix/"bin/runsv"),str(service)],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
        try:
            end=time.monotonic()+15
            while time.monotonic()<end:
                if (root/".luna_telegram.lock").is_file() and (root/".luna_telegram.lock").stat().st_size>0:break
                if sup.poll() is not None:raise RuntimeError("runsv stopped")
                time.sleep(.1)
            else:raise RuntimeError("no synthetic service")
            pid=int((root/".luna_telegram.lock").read_text())
            check("TERMUX_NATIVE_RUNIT_STATUS",lambda:subprocess.run([str(prefix/"bin/sv"),"status",str(service)],capture_output=True,timeout=5).stdout.startswith(b"run: "))
            check("TERMUX_NATIVE_PID_LOCK",lambda:identity.consumer_lock(root/".luna_telegram.lock",pid))
            check("TERMUX_NATIVE_EXE_CWD_STAT",lambda:(Path("/proc")/str(pid)/"exe").resolve(strict=True)==python and (Path("/proc")/str(pid)/"cwd").resolve(strict=True)==root and bool((Path("/proc")/str(pid)/"stat").read_bytes()))
            if boot:
                ok=check("TERMUX_NATIVE_SERVICE_ENV_VALIDATION",lambda:bool(validate_dir(service,"luna-telegram",root,prefix,python,runsv=prefix/"bin/runsv")))
                def observe():
                    adapter=identity.RunitAdapter(root,services,base,prefix/"bin/sv",prefix/"bin/runsv",python,root/"unused",run_validator=lambda path,n:validate_dir(path,n,root,prefix,python,runsv=prefix/"bin/runsv"))
                    got=adapter.observe("luna-telegram")
                    return got["state"]=="running" and got["pid"]==pid
                check("TERMUX_NATIVE_STRICT_IDENTITY",observe)
            else:
                print("TERMUX_NATIVE_STRICT_IDENTITY_BLOCKED_BOOT_ID",flush=True)
        finally:
            # Only the disposable lab children are stopped.
            subprocess.run([str(prefix/"bin/sv"),"exit",str(service)],capture_output=True,timeout=10)
            try:sup.wait(timeout=10)
            except subprocess.TimeoutExpired:
                os.killpg(sup.pid,signal.SIGTERM);sup.wait(timeout=5)
        assert not Path("/proc",str(pid)).exists(),"fixture child survived"
        print("TERMUX_NATIVE_RUNIT_FIXTURE_CLOSED",flush=True)
if __name__=="__main__":main()
