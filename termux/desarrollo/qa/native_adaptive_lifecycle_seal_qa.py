"""Actual disposable Android Termux UID: noreplace and SIGKILL seal recovery.
No owner code/files, no production or actual service invocation. Reuses only
verified synthetic shape and helper, not the 43-case host test suite.
"""
from pathlib import Path
import ctypes
import errno
import os
import signal
import stat
import subprocess
import sys
import json
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parent))
import adaptive_lifecycle_seal_qa as g
from test_adaptive_lifecycle_seal_qa import GuardTest,PIN,put

def child(args):
    root,backup,failed,pin,metadata,marker,cut=args
    root,backup,failed,metadata,marker=map(Path,(root,backup,failed,metadata,marker))
    with g.fixture_locks(root) as token:
        receipt=g.journal_read(root,pin,PIN,token)
        new_seals=json.loads(metadata.read_bytes())
        def checkpoint(where):
            if where!=cut:return
            fd=os.open(marker,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
            with os.fdopen(fd,"wb") as stream:
                stream.write(where.encode("ascii"));stream.flush();os.fsync(stream.fileno())
            with g.directory(marker.parent) as fd:os.fsync(fd)
            os.kill(os.getpid(),signal.SIGKILL)
            raise AssertionError("SIGKILL returned")
        g.restore_seals(root,backup,receipt,new_seals,failed,token,checkpoint)
    raise AssertionError("requested checkpoint not reached")

def crash_case(cut):
    q=GuardTest("test_exact_physical_shape_and_stage")
    q.setUp()
    try:
        # Journal and backup already built from synthetic fixture, then fixture
        # materializes new code and managed seal. Never uses the old installer.
        with g.fixture_locks(q.root) as token:
            receipt=q.capture(token)
            assert len(receipt["old_top"])==123
            assert len(receipt["old_seals"][g.SEALS[0]]["files"])==197
            g.verify_backup(q.backup,receipt);g.assert_stage(q.stage,receipt)
            pin=g.journal_write(q.root,receipt,token);q.install_fixture()
            g.verify_phase(q.root,receipt,q.new_seals,"new",token)
        metadata=q.base/"new-seal-receipt.json";put(metadata,g.json_bytes(q.new_seals))
        marker=q.base/"killed-at";failed=q.failed()
        r=subprocess.run([sys.executable,"-I","-B",str(Path(__file__).resolve()),"child",
                          str(q.root),str(q.backup),str(failed),pin,str(metadata),str(marker),cut],
                         cwd=q.base,env=os.environ.copy(),capture_output=True,timeout=45)
        assert r.returncode==-signal.SIGKILL,(cut,r.returncode,r.stdout[-1000:],r.stderr[-1000:])
        assert marker.read_bytes()==cut.encode("ascii")
        assert stat.S_IMODE(marker.stat().st_mode)==0o600
        # Process genuinely exited: file locks release; new process invocation
        # recovers independently from exact prior journal (never captures mixed).
        assert q.released==[]
        with g.fixture_locks(q.root) as token:
            receipt2=g.journal_read(q.root,pin,PIN,token)
            assert receipt2==receipt
            g.restore_seals(q.root,q.backup,receipt2,q.new_seals,q.failed(),token)
            g.verify_backup(q.backup,receipt2)
            # Fixture performs code restoration separately; guard must NOT
            # authorize release merely because old recursive seals returned.
            try:g.verify_then_release(q.root,receipt2,q.new_seals,"old",token,lambda:q.released.append("wrong"))
            except g.Held:pass
            else:raise AssertionError("mixed code release")
            assert q.released==[]
            q.restore_code_fixture()
            g.verify_then_release(q.root,receipt2,q.new_seals,"old",token,lambda:q.released.append("old"))
            assert q.released==["old"]
            g.same_tree(failed/g.SEALS[0],q.new_seals[g.SEALS[0]])
            assert g.top_snapshot(q.root)==receipt2["old_top"]
            assert not any(p.name.startswith(".luna-stage-tree-") for p in q.root.iterdir())
            assert not (q.root/"UNMANAGED_RAN").exists()
        print("LUNA_ADAPTIVE_NATIVE_ACTUAL_SIGKILL_RECOVERED",cut,"123-top 196-recursive + previous",flush=True)
    finally:q.tearDown()

def main():
    assert sys.flags.isolated and os.getuid()>=10000
    assert os.uname().machine=="x86_64"
    assert sys.version_info[:3]==(3,14,11),sys.version
    # App-local isolated workspace, not real ~/luna; no user data.
    base=Path(os.environ["TMPDIR"]).resolve(strict=True)
    assert os.environ["HOME"]=="/data/data/com.termux/files/home"
    assert base.parent==(Path(os.environ["HOME"])/"luna-qa").resolve(strict=True)
    try:domain=Path("/proc/self/attr/current").read_text().strip("\x00\n").split(":")[2]
    except (OSError,IndexError):domain="unavailable"
    print("LUNA_ADAPTIVE_NATIVE_UID",os.getuid(),os.uname().machine,domain,sys.version_info[:3],flush=True)
    libc=ctypes.CDLL(None,use_errno=True)
    if getattr(libc,"renameat2",None) is None:
        print("LUNA_ADAPTIVE_NATIVE_HELD_RENAMEAT2_SYMBOL_ABSENT",flush=True)
        return
    with tempfile.TemporaryDirectory(prefix="native-rename-probe-",dir=base) as tmp:
        root=Path(tmp).resolve()
        src=root/"src";dest=root/"dest";src.mkdir();dest.mkdir()
        with g.directory(root) as fd:
            try:g.move_noreplace(fd,"src",fd,"dest")
            except OSError as exc:
                if exc.errno not in (errno.EEXIST,errno.ENOTEMPTY):
                    print("LUNA_ADAPTIVE_NATIVE_HELD_NOREPLACE_ERRNO",exc.errno,flush=True);return
            else:raise AssertionError("empty destination replaced")
            assert src.is_dir() and dest.is_dir()
            try:g.move_noreplace(fd,"src",fd,"free")
            except OSError as exc:
                print("LUNA_ADAPTIVE_NATIVE_HELD_PUBLISH_OR_FSYNC_ERRNO",exc.errno,flush=True);return
            assert not src.exists() and (root/"free").is_dir() and dest.is_dir()
        print("LUNA_ADAPTIVE_NATIVE_RENAMEAT2_NOREPLACE_FSYNC_PASS",flush=True)
    for cut in ("candidate_preserved:"+g.SEALS[0],"stage_verified","tree_published"):
        crash_case(cut)
    print("LUNA_ADAPTIVE_NATIVE_THREE_REAL_PROCESS_DEATHS_PASS_QA_ONLY",flush=True)

if __name__=="__main__":
    if len(sys.argv)>1 and sys.argv[1]=="child":child(sys.argv[2:])
    else:main()
