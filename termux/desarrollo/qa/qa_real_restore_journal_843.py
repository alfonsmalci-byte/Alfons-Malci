"""P1 integration in a disposable copy: real restoration method -> existing journal.
No live installation, release, services or network. Callbacks measure real bytes;
run the full candidate regression separately. Includes successive operations in a lab copy.
"""
import hashlib
import json
import os
from pathlib import Path
import runpy
import shutil
import signal
import subprocess
import sys
import tempfile

OP = "a"*32

def prepare_journal(qa, dest):
    dest.mkdir(mode=0o700)
    sys.path.insert(0, str(qa))
    import qa_absent_original_843 as absent
    absent.prepare(dest)
    shutil.copy2(qa/"qa_sequential_repair_843.py",dest/"qa_sequential_repair_843.py")
    # Parameterize the existing fixtures, not a second transaction engine.
    absent.change(dest, "qa_operation_binding_843.py",
        "def manifest(records):\n    if type(records) is not dict or set(records) != {'a.py', 'b.py'}:",
        "NAMES = ('a.py', 'b.py')\n\n\ndef manifest(records):\n    if type(records) is not dict or set(records) != set(NAMES):")
    # Keep the existing 16 KiB bound; measured 52-path manifest fits it.
    # Refuse any future expansion that exceeds the existing bound.

def configure(lab, root):
    sys.path.insert(0, str(lab/"journal"))
    sys.path.insert(0, str(lab/"candidate"))
    import automejora_luna as m
    import qa_repair_journal_843 as journal
    import qa_journal_schema_843 as schema
    import qa_operation_binding_843 as binding
    import qa_bound_disk_843 as disk
    from qa_service_gate_843 import lease
    obj = m.SistemaAutomejora.__new__(m.SistemaAutomejora)
    obj.root = root/"live"
    obj.baseline = root/"base"
    obj.backups = root/"copias"
    obj._evento = lambda *a: None
    names = tuple(sorted(p.name for p in (lab/"source").glob("*.py")
                         if obj._relativa_segura(p.name) and obj._solo_codigo(p.name)
                         and not p.name.startswith("test_")))
    assert 2 <= len(names) <= 112 and all(Path(n).name == n for n in names)
    journal.NAMES = schema.NAMES = binding.NAMES = names
    return m, obj, names, disk, lease, schema, binding

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def initialize(lab, root):
    m, obj, names, disk, lease, schema, binding = configure(lab, root)
    for p in (obj.root, obj.baseline, obj.backups):
        p.mkdir(mode=0o700)
    for n in names:
        shutil.copy2(lab/"source"/n, obj.baseline/n)
        if n != names[1]:
            shutil.copy2(lab/"source"/n, obj.root/n)
    with (obj.root/names[0]).open("ab") as f:
        f.write(b"\n# synthetic prior revision\n")
    (obj.root/"memoria_telegram_offset.json").write_bytes(b"124\n")
    (obj.root/"memoria_telegram.json").write_bytes(b'{"synthetic":[]}')
    (root/"gate.lock").touch(mode=0o600)
    (root/"consumer.lock").touch(mode=0o600)
    expected = {n:sha(obj.baseline/n) for n in names}
    (obj.baseline/"manifest.json").write_text(json.dumps({"files":expected}))
    assert obj._baseline_valida()
    print("QA_REAL_ALLOWLIST_COUNT", len(names), flush=True)
    records = {n:{"old":{"sha":"a"*64,"mode":384},"new":{"sha":"b"*64,"mode":384}} for n in names}
    raw = json.dumps({"id":OP,"phase":"pending","files":records}).encode()
    assert len(raw) <= 16384
    assert schema.parse(raw)["files"] == records
    print("QA_REAL_JOURNAL_BYTES",len(raw),"OLD_LIMIT",16384,flush=True)

def repair(lab, root, mode):
    m, obj, names, disk, lease, schema, binding = configure(lab, root)
    expected = json.loads((obj.baseline/"manifest.json").read_text())["files"]
    old = binding.manifest(disk.measure(obj.root))
    obj._archivos_codigo = lambda: [(n,obj.root/n) for n in names if (obj.root/n).is_file()]
    # The complete candidate method still builds and verifies its private staging
    # directory; this test adapter replaces only its legacy write callback.
    def verify(path, **kw):
        matches = all(sha(path/n)==expected[n] for n in names)
        if mode == "live_rejected" and path == obj.root:
            assert matches, "live verification must occur after all replacements"
            print("QA_REAL_RESTORE_LIVE_VERIFIER_REJECTED", flush=True)
            return False, "synthetic live verification failure"
        return matches, "byte check in isolated copy"
    obj.verificar_directorio = verify
    def apply(live, staged, selected, backups, verify_live):
        assert live == obj.root and backups == obj.backups
        assert tuple(sorted(selected)) == names
        assert all(sha(staged/n)==expected[n] for n in names)
        tx = disk.BoundDisk(root)
        tx.base = staged
        new = binding.manifest(disk.measure(staged,False))
        def hook(point):
            if mode=="interrupt" and point=="replace-1":
                os.kill(os.getpid(),signal.SIGKILL)
        with lease(root,repair=True):
            result = tx.start(OP,old,new,lambda:verify_live()[0] is True,hook)
        return result=="restart_required",result
    m.aplicar_restauracion = apply
    ok, detail = obj.restaurar_codigo()
    if mode == "live_rejected":
        assert ok is False and detail == "rolled_back_blocked", detail
    else:
        assert ok is True, detail

def check(lab, root, mode):
    m, obj, names, disk, lease, schema, binding = configure(lab, root)
    tx = disk.BoundDisk(root)
    expected = binding.manifest(disk.measure(obj.baseline,False))
    if mode in ("interrupt", "live_rejected"):
        if mode == "interrupt":
            assert tx.read()["phase"]=="pending"
        else:
            assert tx.resume(OP)=="rolled_back_blocked"
        try:
            with tx.service_lease(OP,expected,consumer=True):
                raise AssertionError("unapproved journal admitted")
        except binding.Blocked:
            pass
        with lease(root,repair=True):
            assert tx.resume(OP)=="rolled_back_blocked"
            assert tx.resume(OP)=="rolled_back_blocked"
        assert not (obj.root/names[1]).exists()
        assert (obj.root/names[0]).read_bytes().endswith(b"# synthetic prior revision\n")
        assert sha(tx.store/OP/"rolled_back_new"/names[1])==sha(obj.baseline/names[1])
        old = binding.manifest(disk.measure(obj.root))
        assert old == tx.read_intent()["old"]
        # Repeated repair is not authorized by a previous terminal operation.
        try:
            with tx.service_lease(OP,expected,consumer=True):
                raise AssertionError("rejected new code admitted")
        except binding.Blocked:
            pass
        with tx.service_lease(OP,old,side="old",consumer=True):
            assert binding.manifest(disk.measure(obj.root)) == old
    else:
        assert tx.resume(OP)=="restart_required"
        with tx.service_lease(OP,expected,consumer=True):
            assert all(sha(obj.root/n)==sha(obj.baseline/n) for n in names)
            try:
                with tx.service_lease(OP,expected,consumer=True):
                    raise AssertionError("second consumer admitted")
            except BlockingIOError:
                pass
    assert (obj.root/"memoria_telegram_offset.json").read_bytes()==b"124\n"
    assert (obj.root/"memoria_telegram.json").read_bytes()==b'{"synthetic":[]}'

def sequence(lab, root, phase):
    """Compose the real staged restoration with the tested sequential engine.
    Independent authorization is a synthetic fixture, not a production policy.
    """
    m, obj, names, disk, lease, schema, binding = configure(lab, root)
    from qa_sequential_repair_843 import Sequential
    first, second = "a"*32, "b"*32

    class StagedSequential(Sequential):
        staged = None
        def scoped(self, op):
            tx = super().scoped(op)
            if self.staged is not None:
                tx.base = self.staged
            return tx

    seq = StagedSequential(root)
    auth_path = root/"qa-authorized-manifests.json"
    hist_path = root/"qa-first-terminal-history.json"

    def history():
        tx = seq.scoped(first)
        paths = [tx.intent_path(), tx.journal]
        paths += sorted(p for p in (tx.store/first).rglob("*") if p.is_file())
        return {str(p.relative_to(root)):sha(p) for p in paths}

    def private_data():
        assert (obj.root/"memoria_telegram_offset.json").read_bytes()==b"124\n"
        assert (obj.root/"memoria_telegram.json").read_bytes()==b'{"synthetic":[]}'

    if phase == "authorize":
        auth_path.write_text(json.dumps({
            "old": binding.manifest(disk.measure(obj.root)),
            "new": binding.manifest(disk.measure(obj.baseline,False))}))
        return
    auth = json.loads(auth_path.read_text())
    old, new = auth["old"], auth["new"]
    if phase in ("interrupt", "retry"):
        op = first if phase == "interrupt" else second
        expected = json.loads((obj.baseline/"manifest.json").read_text())["files"]
        obj._archivos_codigo = lambda: [(n,obj.root/n) for n in names if (obj.root/n).is_file()]
        obj.verificar_directorio = lambda path, **kw: (
            all(sha(path/n)==expected[n] for n in names), "synthetic byte check")

        def apply(live, staged, selected, backups, verify_live):
            assert live == obj.root and backups == obj.backups
            assert tuple(sorted(selected)) == names
            assert all(sha(staged/n)==expected[n] for n in names)
            assert binding.manifest(disk.measure(staged,False)) == new
            seq.staged = staged

            def hook(point):
                if phase == "interrupt" and point == "replace-1":
                    os.kill(os.getpid(),signal.SIGKILL)

            previous = None if op == first else (first,old,"old")
            result = seq.start_next(op,old,new,lambda:verify_live()[0] is True,
                                    previous=previous,hook=hook)
            return result == "restart_required", result

        m.aplicar_restauracion = apply
        ok, detail = obj.restaurar_codigo()
        assert phase == "retry" and ok is True, detail
        return
    if phase == "recover":
        assert seq.active() == first
        assert seq.scoped(first).read()["phase"] == "pending"
        try:
            with seq.service(first,new):
                raise AssertionError("pending code admitted")
        except binding.Blocked:
            pass
        for _ in range(2):
            assert seq.resume(first) == "rolled_back_blocked"
        assert not (obj.root/names[1]).exists()
        assert binding.manifest(disk.measure(obj.root)) == old
        with seq.service(first,old,"old"):
            private_data()
        # The same runit gate must admit the authorized rollback revision only.
        runit_admission(lab, root, old, seq, lease, op=first, side="old")
        private_data()
        hist_path.write_text(json.dumps(history(),sort_keys=True))
        print("QA_REAL_SEQUENTIAL_RECOVER_PASS",flush=True)
        return
    if phase == "check":
        assert seq.active() == second
        assert seq.resume(second) == "restart_required"
        assert history() == json.loads(hist_path.read_text()), "history changed"
        try:
            with seq.service(first,old,"old"):
                raise AssertionError("obsolete operation admitted")
        except binding.Blocked:
            pass
        with seq.service(second,new):
            assert binding.manifest(disk.measure(obj.root)) == new
            try:
                with seq.service(second,new):
                    raise AssertionError("second consumer admitted")
            except BlockingIOError:
                pass
            private_data()
        # Check stale admission without a concurrent consumer (no lock masking).
        for stale_op, stale_digest, stale_side in ((first, old, "old"), ("-", old, "new")):
            probe = subprocess.run([sys.executable, __file__, "supervised-worker",
                                    str(lab), str(root), stale_digest, "probe",
                                    str(root/"unused"), stale_op, stale_side], timeout=12)
            assert probe.returncode == 73, ("stale supervisor admitted", probe.returncode)
        runit_admission(lab, root, new, seq, lease, op=second, side="new")
        assert history() == json.loads(hist_path.read_text()), "history changed after supervised restart"
        private_data()
        print("QA_REAL_SEQUENTIAL_RETRY_PASS",flush=True)
        return
    raise ValueError("unknown sequential phase")




def supervised_worker(lab, root, expected, role, ready, op="-", side="new"):
    """Same-process lifetime lease. Synthetic worker, no API or live service."""
    import time
    _, _, _, _, _, _, binding = configure(lab, root)
    from qa_sequential_repair_843 import Sequential
    if role not in ("consumer", "ordinary", "probe"):
        raise ValueError("invalid test role")
    def terminate(*_):
        raise SystemExit(0)
    signal.signal(signal.SIGTERM, terminate)
    try:
        seq = Sequential(root)
        admission = (seq.initial_service(expected, consumer=role != "ordinary")
                     if op == "-" else seq.service(op, expected, side, consumer=role != "ordinary"))
        with admission:
            if role == "probe":
                return 0
            ready.write_text(str(os.getpid()), encoding="ascii")
            while True:
                time.sleep(0.1)
    except (binding.Blocked, BlockingIOError):
        return 73


def runit_admission(lab, root, expected, seq, lease, *, op=None, side="new"):
    """Real runsv + sv, not the installer shim. Synthetic service bodies only."""
    import shlex
    import time
    bindir = lab/"runit-bin"
    runsv, sv = bindir/"runsv", bindir/"sv"
    assert runsv.is_file() and sv.is_file()
    processes = []
    supervisors = {}
    services = {}
    ready = {}
    suffix = "-" + side if op is not None else ""
    op_arg = op if op is not None else "-"
    def control(role, action):
        subprocess.run([str(sv), "-w", "8", action, str(services[role])],
                       check=True, timeout=12, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT)
    def wait_ready(role, old=None):
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            try:
                pid = int(ready[role].read_text(encoding="ascii"))
                if pid != old and pid > 1:
                    os.kill(pid, 0)
                    return pid  # marker is published only inside the lease
            except (FileNotFoundError, ProcessLookupError, ValueError):
                pass
            time.sleep(0.05)
        raise AssertionError("supervised worker readiness timeout: " + role)
    def launch(role):
        directory = services[role]
        p = subprocess.Popen([str(runsv), str(directory)],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             start_new_session=True)
        processes.append(p)
        supervisors[role] = p
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            assert p.poll() is None, "runsv exited"
            status = subprocess.run([str(sv), "status", str(directory)],
                                    timeout=2, stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT)
            if status.returncode == 0 and status.stdout.startswith((b"run:", b"down:")):
                return
            time.sleep(0.05)
        raise AssertionError("runsv startup failed: " + role)
    def exit_supervisor(role):
        control(role, "exit")
        supervisors[role].wait(timeout=8)
    def assert_down(role):
        status = subprocess.run([str(sv), "status", str(services[role])],
                                check=True, timeout=3, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT)
        assert status.stdout.startswith(b"down:"), (role, status.stdout)
    def duplicate():
        p = subprocess.run([sys.executable, __file__, "supervised-worker",
                            str(lab), str(root), expected, "probe", str(root/"unused"), op_arg, side],
                           timeout=12)
        assert p.returncode == 73, ("duplicate consumer admitted", p.returncode)
    def repair_blocked():
        try:
            with lease(root, repair=True):
                pass
        except BlockingIOError:
            return
        raise AssertionError("exclusive repair admitted during service")
    try:
        for role in ("ordinary", "consumer"):
            directory = root/("service-"+role+suffix)
            directory.mkdir(mode=0o700)
            services[role] = directory
            ready[role] = root/("ready-"+role+suffix)
            (directory/"down").touch(mode=0o600)
            script = directory/"run"
            argv = [sys.executable, __file__, "supervised-worker", str(lab),
                    str(root), expected, role, str(ready[role]), op_arg, side]
            script.write_text("#!/bin/sh\nexec " + shlex.join(argv) + "\n",
                              encoding="utf-8")
            script.chmod(0o700)
            launch(role)
            control(role, "start")
            wait_ready(role)
        duplicate()
        repair_blocked()
        ordinary_old = wait_ready("ordinary")
        old = wait_ready("consumer")
        control("consumer", "kill")
        new = wait_ready("consumer", old)
        assert old != new
        duplicate()
        control("consumer", "stop")
        repair_blocked()
        control("ordinary", "stop")
        with lease(root, repair=True):
            assert seq.active() == (op if op is not None else "bootstrap:" + expected)
        control("ordinary", "start")
        wait_ready("ordinary", ordinary_old)
        control("consumer", "start")
        wait_ready("consumer", new)
        duplicate()
        repair_blocked()
        if op is None:
            # Distinguish the saved startup policy from sv's in-memory target.
            # Only synthetic service directories in this private QA root.
            consumer_down = services["consumer"] / "down"
            ordinary_down = services["ordinary"] / "down"
            consumer_down.unlink()  # explicitly enabled at supervisor startup
            control("ordinary", "stop")  # explicitly disabled, not merely between PIDs
            policy = {role: (directory/"down").exists()
                      for role, directory in services.items()}
            assert policy == {"ordinary": True, "consumer": False}
            old_consumer = wait_ready("consumer")
            old_markers = {role: path.read_bytes() for role, path in ready.items()}
            # Crash the coordinator itself at two persistence boundaries. Reuse
            # the existing journal's atomic writer, not a second repair engine.
            import qa_repair_journal_843 as journal
            plan = root/"qa-pause-intent.json"
            authority = "bootstrap:" + expected
            def load_policy():
                raw = plan.read_bytes()
                assert len(raw) <= 1024
                saved = json.loads(raw)
                assert set(saved) == {"authority", "prior_down"}
                assert saved["authority"] == authority == seq.active()
                prior = saved["prior_down"]
                assert set(prior) == set(services)
                assert all(type(value) is bool for value in prior.values())
                return prior
            def crash(action):
                pid = os.fork()
                if pid == 0:
                    try:
                        action()
                        os.kill(os.getpid(), signal.SIGKILL)
                    except BaseException:
                        os._exit(91)
                _, status = os.waitpid(pid, 0)
                assert os.WIFSIGNALED(status) and os.WTERMSIG(status) == signal.SIGKILL, status
            def persist_plan():
                assert not plan.exists()
                journal.atomic(plan, json.dumps({"authority": authority,
                                                "prior_down": policy}, sort_keys=True).encode())
            crash(persist_plan)
            assert load_policy() == policy
            assert not consumer_down.exists()
            assert wait_ready("consumer") == old_consumer
            def persist_pause():
                prior = load_policy()
                assert not prior["consumer"] and prior["ordinary"]
                assert not consumer_down.exists()
                journal.atomic(consumer_down, b"")
            crash(persist_pause)
            assert load_policy() == policy and consumer_down.is_file()
            # A new coordinator can now finish the pause from disk even if the
            # old process died before issuing sv stop.
            control("consumer", "stop")
            with lease(root, repair=True):
                # Actual supervisor exit/recreation while the repair gate is exclusive.
                for role in services:
                    exit_supervisor(role)
                    launch(role)
                    assert_down(role)
                time.sleep(1.2)
                for role in services:
                    assert_down(role)
                    assert ready[role].read_bytes() == old_markers[role]
                    assert (services[role]/"down").is_file()
                assert seq.active() == "bootstrap:" + expected
            # Restore only the originally enabled service, deriving policy from
            # the durable record rather than a surviving coordinator's memory.
            saved = load_policy()
            assert ordinary_down.is_file() and saved["ordinary"]
            assert not saved["consumer"] and consumer_down.is_file()
            consumer_down.unlink()
            journal.syncdir(consumer_down.parent)
            assert load_policy() == policy  # retain synthetic recovery evidence
            exit_supervisor("consumer")
            launch("consumer")
            assert wait_ready("consumer", old_consumer) != old_consumer
            assert_down("ordinary")
            assert ordinary_down.is_file()
            assert ready["ordinary"].read_bytes() == old_markers["ordinary"]
            duplicate()
            repair_blocked()
            print("QA_REAL_RUNIT_COORDINATOR_CRASH_PASS", flush=True)
            print("QA_REAL_RUNIT_PERSISTENT_PAUSE_PASS", flush=True)
        marker = ("QA_REAL_RUNIT_LIFETIME_PASS" if op is None else
                  "QA_REAL_RUNIT_TERMINAL_" + side.upper() + "_PASS")
        print(marker, flush=True)
    finally:
        for role in reversed(list(services)):
            try:
                control(role, "stop")
                control(role, "exit")
            except (OSError, subprocess.SubprocessError):
                pass
        for p in processes:
            try:
                p.wait(timeout=5)
            except subprocess.TimeoutExpired:
                # Only the isolated supervisor process group created above.
                try:
                    os.killpg(p.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                p.wait(timeout=5)

def pinned_initial_admission(lab, qa, root):
    """Derive the initial authority from the verified release archive, not live,
    baseline, or selector. Private lab only; mode 0600 is an explicit QA policy.
    """
    import base64
    prep = runpy.run_path(str(qa/"qa_prepare_product_lock_843.py"))
    compressed = base64.b64decode(b"".join((lab/"source.b64").read_bytes().split()), validate=True)
    files = prep["read_archive"](compressed,
        "2769f0af1c51bc2c2afb2ed004d0bcf670c3637387f211a33c4c8f4513e4665d",
        112, 900876)
    _, obj, names, disk, lease, schema, binding = configure(lab, root)
    from qa_sequential_repair_843 import Sequential
    assert len(names) == 52
    expected = binding.manifest({n: {"sha": hashlib.sha256(files[n]).hexdigest(),
                                    "mode": 0o600} for n in names})
    for p in (obj.root, obj.baseline, obj.backups):
        p.mkdir(mode=0o700)
    for n in ("gate.lock", "consumer.lock"):
        (root/n).touch(mode=0o600)
    for n in names:
        for folder in (obj.root, obj.baseline):
            p = folder/n
            with p.open("xb") as f:
                f.write(files[n])
                os.fchmod(f.fileno(), 0o600)
    private = obj.root/"memoria_telegram.json"
    private.write_bytes(b'{"synthetic":[]}')
    seq = Sequential(root)
    def rejected(call):
        try:
            call()
        except binding.Blocked:
            return
        raise AssertionError("unauthorized initial state accepted")
    target = obj.root/names[0]
    target.write_bytes(files[names[0]] + b"\n# synthetic alteration\n")
    # Forging the baseline to match live must not change independent authority.
    (obj.baseline/names[0]).write_bytes(target.read_bytes())
    forged = binding.manifest(disk.measure(obj.root))
    assert forged != expected
    rejected(lambda: seq.initialize(expected))
    assert seq.active() is None
    target.write_bytes(files[names[0]])
    target.chmod(0o644)
    rejected(lambda: seq.initialize(expected))
    assert seq.active() is None
    target.chmod(0o600)
    assert seq.initialize(expected)
    # A clean release can start even when the mutable backup is inconsistent.
    with seq.initial_service(expected, consumer=False):
        with seq.initial_service(expected):
            assert private.read_bytes() == b'{"synthetic":[]}'
    runit_admission(lab, root, expected, seq, lease)
    def admit():
        with seq.initial_service(expected):
            raise AssertionError("unauthorized service admitted")
    target.write_bytes(files[names[0]] + b"\n# synthetic alteration\n")
    # A forged local selector must not replace the pinned digest.
    import qa_repair_journal_843 as journal
    journal.atomic(seq.pointer, ("bootstrap:" + forged + "\n").encode("ascii"))
    rejected(admit)
    assert private.read_bytes() == b'{"synthetic":[]}'
    print("QA_PINNED_INITIAL_AUTHORITY_PASS", len(names), flush=True)

def main(lab, qa):
    prepare_journal(qa,lab/"journal")
    with tempfile.TemporaryDirectory(dir=lab,prefix="pinned-admission-") as tmp:
        pinned_initial_admission(lab,qa,Path(tmp))
    for mode in ("success","interrupt","live_rejected"):
        with tempfile.TemporaryDirectory(dir=lab,prefix="compose-") as tmp:
            root=Path(tmp)
            for phase in ("initialize","repair","check"):
                p=subprocess.run([sys.executable,"-W","error::ResourceWarning",__file__,
                                  phase,str(lab),str(root),mode],timeout=120)
                assert p.returncode==(-signal.SIGKILL if phase=="repair" and mode=="interrupt" else 0),(phase,p.returncode)
            print("QA_REAL_RESTORE_JOURNAL_"+mode.upper()+"_PASS",flush=True)
    with tempfile.TemporaryDirectory(dir=lab,prefix="compose-sequential-") as tmp:
        root=Path(tmp)
        subprocess.run([sys.executable,__file__,"initialize",str(lab),str(root),"sequence"],check=True,timeout=120)
        for phase in ("authorize","interrupt","recover","retry","check"):
            p=subprocess.run([sys.executable,"-W","error::ResourceWarning",__file__,
                              "sequence",str(lab),str(root),phase],timeout=120)
            assert p.returncode==(-signal.SIGKILL if phase=="interrupt" else 0),(phase,p.returncode)

if __name__=="__main__":
    action=sys.argv[1]
    if action=="main":
        main(Path(sys.argv[2]),Path(sys.argv[3]))
    elif action=="initialize":
        initialize(Path(sys.argv[2]),Path(sys.argv[3]))
    elif action=="repair":
        repair(Path(sys.argv[2]),Path(sys.argv[3]),sys.argv[4])
    elif action=="check":
        check(Path(sys.argv[2]),Path(sys.argv[3]),sys.argv[4])
    elif action=="sequence":
        sequence(Path(sys.argv[2]),Path(sys.argv[3]),sys.argv[4])
    elif action=="supervised-worker":
        raise SystemExit(supervised_worker(Path(sys.argv[2]), Path(sys.argv[3]),
                                           sys.argv[4], sys.argv[5], Path(sys.argv[6]),
                                           *sys.argv[7:]))
    else:
        raise SystemExit("unknown action")
