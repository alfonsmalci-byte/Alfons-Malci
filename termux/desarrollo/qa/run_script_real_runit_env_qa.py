"""Actual runit + published-style environment run script on Linux, only
synthetic Python service. No Luna installation, Telegram, or credentials.
"""
from pathlib import Path
import tempfile,sys,os,subprocess,time
from run_script_env_gate_qa import validate_dir,verify_runsv_environment
from runit_identity_strict_qa import RunitAdapter,Transient
runsv=Path(sys.argv[1]).resolve(strict=True);sv=Path(sys.argv[2]).resolve(strict=True)
with tempfile.TemporaryDirectory() as t:
    base=Path(t);home=base/"home";root=home/"luna";root.mkdir(parents=True)
    prefix=base/"prefix";(prefix/"bin").mkdir(parents=True)
    python=Path(sys.executable).resolve()
    for name in ("python","python3"):(prefix/"bin"/name).symlink_to(python)
    (prefix/"bin/sh").symlink_to("/bin/sh")
    services=prefix/"var/service";path=services/"luna-telegram";path.mkdir(parents=True)
    script=root/"telegram_luna.py"
    script.write_text("""import fcntl,os,time
from pathlib import Path
with (Path(__file__).parent/'.luna_telegram.lock').open('w+') as f:
    fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB);f.write(str(os.getpid()));f.flush();time.sleep(60)
""")
    run=path/"run"
    run.write_text(f'#!{prefix}/bin/sh\ncd "$HOME/luna" || exit 1\nexec "$PREFIX/bin/python" "$HOME/luna/telegram_luna.py" 2>&1\n')
    run.chmod(0o700)
    env={"HOME":str(home),"PREFIX":str(prefix),"PATH":"/usr/bin:/bin","LANG":"C.UTF-8"}
    p=subprocess.Popen([str(runsv),str(path)],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    def cmd(op):
        return subprocess.run([str(sv),op,str(path)],capture_output=True,timeout=10)
    try:
        until=time.monotonic()+10
        while time.monotonic()<until:
            if cmd("status").stdout.startswith(b"run:") and (root/".luna_telegram.lock").exists():break
            time.sleep(.1)
        else:raise RuntimeError("fixture not running")
        assert verify_runsv_environment(path,runsv,home,prefix)
        validate=lambda d,n:validate_dir(d,n,root,prefix,python,runsv=runsv)
        a=RunitAdapter(root,services,prefix,sv,runsv,python,root/"fake-watcher-state.json",run_validator=validate)
        prev=a.observe("luna-telegram")
        assert prev["state"]=="running"
        (path/"down").write_bytes(b"synthetic durable hold")
        assert not a.call("down","luna-telegram").returncode
        for _ in range(50):
            try:
                if a.observe("luna-telegram")["state"]=="down":break
            except Transient:pass
            time.sleep(.1)
        else:raise RuntimeError("not down")
        assert verify_runsv_environment(path,runsv,home,prefix)
        saved=run.read_bytes()
        run.write_bytes(saved+b"echo modified\n")
        try:a.call("up","luna-telegram")
        except RuntimeError:pass
        else:raise RuntimeError("altered run not blocked")
        assert cmd("status").stdout.startswith(b"down:")
        run.write_bytes(saved)
        assert not a.call("up","luna-telegram").returncode
        for _ in range(50):
            try:
                now=a.observe("luna-telegram")
                if now["state"]=="running":break
            except Transient:pass
            time.sleep(.1)
        else:raise RuntimeError("not running")
        assert a.ready("luna-telegram",prev["pid"],"new")
        assert now["start_id"]!=prev["start_id"]
        print("REAL_RUNIT_PUBLISHED_STYLE_RUN_AND_CHANGED_SCRIPT_REJECTED",flush=True)
    finally:
        cmd("exit")
        try:p.wait(timeout=10)
        except subprocess.TimeoutExpired:p.terminate();p.wait(timeout=10)
