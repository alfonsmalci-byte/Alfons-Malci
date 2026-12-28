"""Synthetic-only exact recursive lifecycle guard regression; no owner files."""
import hashlib
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import adaptive_lifecycle_seal_qa as g

PIN="a"*64
class Cut(BaseException):pass
def hash_bytes(b):return hashlib.sha256(b).hexdigest()
def put(path,data,mode=0o600):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(data);path.chmod(mode)
def make_seal(path,files,version):
    path.mkdir(mode=0o700)
    for n,b in files.items():put(path/n,b,0o640 if n.endswith(".md") else 0o600)
    put(path/"manifest.json",(json.dumps({"version":version,"creado":"QA fixture","files":{n:hash_bytes(b) for n,b in files.items()}},sort_keys=True,indent=2)+"\n").encode())
    for d,_,_ in os.walk(path):Path(d).chmod(0o700)
def hashes(m):return {n:hash_bytes(v) for n,v in m.items()}

class GuardTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix="luna-adaptive-seal-")
        self.base=Path(self.temp.name).resolve()
        self.root=self.base/"luna";self.root.mkdir(mode=0o700)
        self.backup=self.base/"backup";self.backup.mkdir(mode=0o700)
        self.stage=self.base/"managed-stage";self.stage.mkdir(mode=0o700)
        self.candidate=self.base/"new-seal"
        self.old={f"luna_managed_{i:03}.py":f"VALUE = {i}\n".encode() for i in range(110)}
        self.old.update({"luna_actualizador_motor.py":b"VALUE = 1\n","luna_canal_entrega.py":b"VALUE = 2\n"})
        self.extra={f"qa_preserved_{i}.py":f"VALUE = {i}\n".encode() for i in range(7)}
        self.extra["test_preserved_sideeffect.py"]=b"from pathlib import Path\nPath('UNMANAGED_RAN').write_text('never execute')\n"
        self.extra.update({f"preserved_{i}.sh":b"echo never-execute\n" for i in range(3)})
        self.new=dict(self.old);self.new["luna_managed_000.py"]=b"VALUE = 44\n"
        self.new.update({f"luna_new_{i:03}.py":f"VALUE = {i}\n".encode() for i in range(91)})
        self.new["test_managed_qa.py"]=b"import unittest\nclass Test(unittest.TestCase):\n def test_exact(self): self.assertEqual(4+5,9)\n"
        self.allold={**self.old,**self.extra}
        self.oldh=hashes(self.old);self.newh=hashes(self.new);self.extrah=hashes(self.extra)
        for n,b in self.allold.items():put(self.root/n,b,0o640 if n.endswith(".sh") else 0o600)
        for n in g.LOCKS:put(self.root/n,b"")
        self.legacy=dict(self.allold)
        self.legacy.update({f"nested/py/legacy_{i}.py":b"VALUE = 1\n" for i in range(46)})
        self.legacy.update({f"nested/sh/legacy_{i}.sh":b"echo old\n" for i in range(21)})
        self.legacy.update({f"nested/doc/legacy_{i}.md":b"legacy documentation\n" for i in range(6)})
        make_seal(self.root/g.SEALS[0],self.legacy,"8.0.43")
        make_seal(self.root/g.SEALS[1],{"older/nested.py":b"OLD = 1\n"},"8.0.42")
        for n in self.allold:shutil.copy2(self.root/n,self.backup/n)
        for n in g.SEALS:shutil.copytree(self.root/n,self.backup/n)
        for n,b in self.new.items():put(self.stage/n,b)
        make_seal(self.candidate,self.new,"8.0.44")
        self.new_seals={g.SEALS[0]:g.tree_snapshot(self.candidate),g.SEALS[1]:None}
        self.released=[]
    def tearDown(self):self.temp.cleanup()
    def capture(self,token):
        return g.capture(self.root,self.oldh,self.newh,self.extrah,PIN,token)
    def failed(self):
        return Path(tempfile.mkdtemp(prefix="attempt-",dir=self.backup))
    def install_fixture(self,partial=False):
        # Synthetic only; simulate already verified updater's exact new files.
        for n,b in self.new.items():
            if n in self.old and self.old[n]==b:continue
            if partial and n not in ("luna_managed_000.py","luna_new_000.py"):continue
            put(self.root/n,b)
        for n in g.SEALS:
            if (self.root/n).exists():shutil.rmtree(self.root/n)
        shutil.copytree(self.candidate,self.root/g.SEALS[0])
    def restore_code_fixture(self):
        # Code restoration belongs to separately reviewed installer adapter.
        # This fixture restores only synthetic files, never owner data.
        for n in self.new:
            if n not in self.old:
                p=self.root/n
                if p.exists():p.unlink()
            elif self.old[n]!=self.new[n]:
                shutil.copy2(self.backup/n,self.root/n)
    def assert_released(self,receipt,phase,token):
        self.assertTrue(g.verify_then_release(self.root,receipt,self.new_seals,phase,token,lambda:self.released.append(phase) or True))
        self.assertEqual(self.released,[phase])
    def assert_reject(self,fn):
        with self.assertRaises((g.Held,OSError,ValueError,TypeError)):fn()
        self.assertEqual(self.released,[])
    def test_exact_physical_shape_and_stage(self):
        with g.fixture_locks(self.root) as t:
            r=self.capture(t)
            self.assertEqual((len(r["managed_old"]),len(r["managed_new"]),len(r["preserved_top"])),(112,204,11))
            self.assertEqual(sum(n.endswith(".py") for n in r["old_top"]),120)
            self.assertEqual(sum(n.endswith(".sh") for n in r["old_top"]),3)
            entries=set(r["old_seals"][g.SEALS[0]]["files"])-{"manifest.json"}
            self.assertEqual((len(entries),sum(n.endswith(".py") for n in entries),sum(n.endswith(".sh") for n in entries)),(196,166,24))
            g.assert_stage(self.stage,r);g.verify_backup(self.backup,r)
            self.assertEqual(set(os.listdir(self.stage)),set(self.new))
            g.journal_write(self.root,r,t);self.assert_released(r,"old",t)
        # Run an explicitly pinned managed synthetic test from the verified stage.
        # The extra side-effecting test is never loaded or executed.
        with g.fixture_locks(self.root) as t:
            r=self.capture(t);g.assert_stage(self.stage,r)
            script="import runpy,unittest,sys; p=runpy.run_path(sys.argv[1]); r=unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromTestCase(p['Test'])); raise SystemExit(not r.wasSuccessful())"
            result=subprocess.run([sys.executable,"-I","-c",script,str(self.stage/"test_managed_qa.py")],cwd=self.stage,env={"PATH":os.environ["PATH"],"HOME":str(self.stage),"TMPDIR":str(self.stage)},capture_output=True,timeout=10)
            self.assertEqual(result.returncode,0,result.stderr)
        self.assertFalse((self.root/"UNMANAGED_RAN").exists());self.assertFalse((self.stage/"UNMANAGED_RAN").exists())
    def test_new_phase_exact_managed_and_preserved(self):
        with g.fixture_locks(self.root) as t:
            r=self.capture(t);g.journal_write(self.root,r,t);self.install_fixture()
            self.assert_released(r,"new",t)
            self.assertEqual(len(g.top_snapshot(self.root)),215)
    def test_new_phase_omitted_seal_cannot_release(self):
        with g.fixture_locks(self.root) as t:
            r=self.capture(t);g.journal_write(self.root,r,t);self.install_fixture()
            self.assert_reject(lambda:g.verify_then_release(self.root,r,{},"new",t,lambda:self.released.append("new")))
    def test_mixed_code_never_release(self):
        with g.fixture_locks(self.root) as t:
            r=self.capture(t);g.journal_write(self.root,r,t);self.install_fixture(partial=True)
            g.verify_mixed_top(self.root,r)
            self.assert_reject(lambda:g.verify_then_release(self.root,r,self.new_seals,"new",t,lambda:self.released.append("new")))
    def test_new_seal_must_pin_managed_bytes(self):
        with g.fixture_locks(self.root) as t:
            r=self.capture(t);self.install_fixture()
            forged={**self.new_seals,g.SEALS[0]:r["old_seals"][g.SEALS[0]]}
            self.assert_reject(lambda:g.verify_phase(self.root,r,forged,"new",t))
    def test_unknown_extra_rejected(self):
        put(self.root/"unproven.py",b"never execute\n")
        with g.fixture_locks(self.root) as t:self.assert_reject(lambda:self.capture(t))
    def test_even_cataloged_shadow_rejected(self):
        put(self.root/"socket.py",b"raise Exception('never execute')\n")
        with g.fixture_locks(self.root) as t:
            self.assert_reject(lambda:g.capture(self.root,self.oldh,self.newh,{**self.extrah,"socket.py":hash_bytes((self.root/"socket.py").read_bytes())},PIN,t))
    def test_identical_new_collision_not_admitted(self):
        put(self.root/"luna_new_000.py",self.new["luna_new_000.py"])
        with g.fixture_locks(self.root) as t:self.assert_reject(lambda:self.capture(t))
    def test_differing_new_collision_not_admitted(self):
        put(self.root/"luna_new_000.py",b"DIFFERENT\n")
        with g.fixture_locks(self.root) as t:self.assert_reject(lambda:self.capture(t))
    def test_extra_map_collision_rejected(self):
        with g.fixture_locks(self.root) as t:
            self.assert_reject(lambda:g.capture(self.root,self.oldh,self.newh,{**self.extrah,"luna_new_000.py":self.newh["luna_new_000.py"]},PIN,t))
    def test_explicit_reconciled_old_collision_preserved(self):
        name="luna_new_000.py";put(self.root/name,self.new[name])
        active=self.root/g.SEALS[0];shutil.rmtree(active)
        make_seal(active,{**self.legacy,name:self.new[name]},"8.0.43")
        with g.fixture_locks(self.root) as t:
            r=g.capture(self.root,{**self.oldh,name:self.newh[name]},self.newh,self.extrah,PIN,t)
            self.assertIn(name,r["managed_old"]);self.assertIn(name,r["old_top"])
            g.assert_old(self.root,r,t)
    def test_symlink_top_rejected(self):
        p=self.root/"qa_preserved_0.py";p.unlink();p.symlink_to(self.backup/p.name)
        with g.fixture_locks(self.root) as t:self.assert_reject(lambda:self.capture(t))
    def test_hardlink_top_rejected(self):
        os.link(self.root/"qa_preserved_0.py",self.root/"alias.py")
        with g.fixture_locks(self.root) as t:self.assert_reject(lambda:self.capture(t))
    def test_changed_extra_second_lock_and_release_block(self):
        with g.fixture_locks(self.root) as t:r=self.capture(t)
        put(self.root/"qa_preserved_0.py",b"changed outside transaction\n")
        with g.fixture_locks(self.root) as t:
            self.assert_reject(lambda:g.assert_old(self.root,r,t))
            self.assert_reject(lambda:g.verify_mixed_top(self.root,r))
    def test_changed_old_mode_blocked(self):
        with g.fixture_locks(self.root) as t:r=self.capture(t)
        (self.root/"qa_preserved_0.py").chmod(0o640)
        with g.fixture_locks(self.root) as t:self.assert_reject(lambda:g.assert_old(self.root,r,t))
    def test_wrong_version_or_nested_tamper(self):
        seal=self.root/g.SEALS[0]
        put(seal/"nested/py/legacy_0.py",b"WRONG\n")
        with g.fixture_locks(self.root) as t:self.assert_reject(lambda:self.capture(t))
    def test_nested_missing(self):
        (self.root/g.SEALS[0]/"nested/py/legacy_0.py").unlink()
        with g.fixture_locks(self.root) as t:self.assert_reject(lambda:self.capture(t))
    def test_nested_extra(self):
        put(self.root/g.SEALS[0]/"nested/py/unlisted.py",b"extra\n")
        with g.fixture_locks(self.root) as t:self.assert_reject(lambda:self.capture(t))
    def test_nested_empty_directory(self):
        (self.root/g.SEALS[0]/"unexpected").mkdir()
        with g.fixture_locks(self.root) as t:self.assert_reject(lambda:self.capture(t))
    def test_nested_symlink(self):
        p=self.root/g.SEALS[0]/"nested/py/legacy_0.py";p.unlink();p.symlink_to(self.backup/g.SEALS[0]/"nested/py/legacy_0.py")
        with g.fixture_locks(self.root) as t:self.assert_reject(lambda:self.capture(t))
    def test_nested_hardlink(self):
        p=self.root/g.SEALS[0]/"nested/py/legacy_0.py";p.unlink();os.link(self.backup/g.SEALS[0]/"nested/py/legacy_0.py",p)
        with g.fixture_locks(self.root) as t:self.assert_reject(lambda:self.capture(t))
    def test_legacy_manifest_path_traversal(self):
        p=self.root/g.SEALS[0]/"manifest.json";m=json.loads(p.read_bytes());m["files"]["../out.py"]="b"*64;put(p,json.dumps(m).encode())
        with g.fixture_locks(self.root) as t:self.assert_reject(lambda:self.capture(t))
    def test_legacy_manifest_unsupported_private_type(self):
        p=self.root/g.SEALS[0]/"manifest.json";m=json.loads(p.read_bytes());m["files"]["private.json"]="b"*64;put(p,json.dumps(m).encode())
        with g.fixture_locks(self.root) as t:self.assert_reject(lambda:self.capture(t))
    def test_legacy_duplicate_manifest_key(self):
        put(self.root/g.SEALS[0]/"manifest.json",b'{"version":"8.0.43","version":"8.0.44","creado":"QA","files":{}}')
        with g.fixture_locks(self.root) as t:self.assert_reject(lambda:self.capture(t))
    def test_previous_seal_exact_after_reopen(self):
        with g.fixture_locks(self.root) as t:r=self.capture(t)
        p=self.root/g.SEALS[1]/"manifest.json"
        m=json.loads(p.read_bytes());m["creado"]="substituted";put(p,json.dumps(m).encode())
        with g.fixture_locks(self.root) as t:self.assert_reject(lambda:g.assert_old(self.root,r,t))
    def test_stage_extra_blocks_curated_execution(self):
        with g.fixture_locks(self.root) as t:
            r=self.capture(t);put(self.stage/"test_preserved_sideeffect.py",self.extra["test_preserved_sideeffect.py"])
            self.assert_reject(lambda:g.assert_stage(self.stage,r))
            self.assertFalse((self.stage/"UNMANAGED_RAN").exists())
    def test_stage_nested_content_blocked(self):
        with g.fixture_locks(self.root) as t:
            r=self.capture(t);(self.stage/"unknown").mkdir()
            self.assert_reject(lambda:g.assert_stage(self.stage,r))
    def test_journal_exact_private_and_reopen(self):
        with g.fixture_locks(self.root) as t:
            r=self.capture(t);pin=g.journal_write(self.root,r,t)
        with g.fixture_locks(self.root) as t:
            self.assertEqual(g.journal_read(self.root,pin,PIN,t),r)
            self.assert_reject(lambda:g.journal_read(self.root,pin,"b"*64,t))
            self.assert_reject(lambda:g.journal_write(self.root,r,t))
    def test_release_without_journal_blocked(self):
        with g.fixture_locks(self.root) as t:
            r=self.capture(t)
            self.assert_reject(lambda:g.verify_then_release(self.root,r,self.new_seals,"old",t,lambda:self.released.append("old")))
    def test_journal_corruption_blocked(self):
        with g.fixture_locks(self.root) as t:
            r=self.capture(t);pin=g.journal_write(self.root,r,t)
            p=self.root/g.JOURNAL;d=json.loads(p.read_bytes());d["receipt"]["package"]="b"*64;put(p,g.json_bytes(d))
            self.assert_reject(lambda:g.journal_read(self.root,pin,PIN,t))
    def test_missing_or_busy_lock_no_creation(self):
        p=self.root/g.LOCKS[0];p.unlink()
        self.assert_reject(lambda:self._lock_capture())
        self.assertFalse(p.exists());put(p,b"")
        with g.fixture_locks(self.root) as t:self.assert_reject(lambda:self._lock_capture())
    def _lock_capture(self):
        with g.fixture_locks(self.root) as t:return self.capture(t)
    def test_lock_token_expired(self):
        with g.fixture_locks(self.root) as t:r=self.capture(t)
        self.assert_reject(lambda:g.assert_old(self.root,r,t))
    def test_immediate_exception_restore_exact(self):
        with g.fixture_locks(self.root) as t:
            r=self.capture(t);pin=g.journal_write(self.root,r,t);self.install_fixture(partial=True)
            attempt=self.failed();g.restore_seals(self.root,self.backup,r,self.new_seals,attempt,t)
            g.same_tree(attempt/g.SEALS[0],self.new_seals[g.SEALS[0]])
            self.assert_reject(lambda:g.verify_then_release(self.root,r,self.new_seals,"old",t,lambda:self.released.append("old")))
            self.restore_code_fixture()
            self.assertEqual(g.journal_read(self.root,pin,PIN,t),r)
            self.assert_released(r,"old",t)
    def test_recovery_unknown_mixed_extra_never_moves_seals(self):
        with g.fixture_locks(self.root) as t:
            r=self.capture(t);g.journal_write(self.root,r,t);self.install_fixture();put(self.root/"qa_preserved_0.py",b"changed\n")
            before=g.tree_snapshot(self.root/g.SEALS[0]);attempt=self.failed()
            self.assert_reject(lambda:g.restore_seals(self.root,self.backup,r,self.new_seals,attempt,t))
            self.assertEqual(g.tree_snapshot(self.root/g.SEALS[0]),before);self.assertEqual(list(attempt.iterdir()),[])
    def test_recovery_tampered_backup_never_moves_seals(self):
        with g.fixture_locks(self.root) as t:
            r=self.capture(t);g.journal_write(self.root,r,t);self.install_fixture()
            put(self.backup/g.SEALS[1]/"older/nested.py",b"tamper\n")
            before=g.tree_snapshot(self.root/g.SEALS[0]);attempt=self.failed()
            self.assert_reject(lambda:g.restore_seals(self.root,self.backup,r,self.new_seals,attempt,t))
            self.assertEqual(g.tree_snapshot(self.root/g.SEALS[0]),before);self.assertEqual(list(attempt.iterdir()),[])
    def test_existing_partial_seal_never_overwritten(self):
        with g.fixture_locks(self.root) as t:
            r=self.capture(t);g.journal_write(self.root,r,t);self.install_fixture()
            (self.root/g.SEALS[0]/"luna_managed_001.py").unlink()
            attempt=self.failed();self.assert_reject(lambda:g.restore_seals(self.root,self.backup,r,self.new_seals,attempt,t))
            self.assertFalse((self.root/g.SEALS[0]/"luna_managed_001.py").exists());self.assertEqual(list(attempt.iterdir()),[])
    def interrupted(self,stage):
        with g.fixture_locks(self.root) as t:
            r=self.capture(t);pin=g.journal_write(self.root,r,t);self.install_fixture()
            first=self.failed()
            def cut(where):
                if where==stage:raise Cut(where)
            with self.assertRaises(Cut):g.restore_seals(self.root,self.backup,r,self.new_seals,first,t,cut)
            self.assertEqual(self.released,[])
        with g.fixture_locks(self.root) as t:
            r=g.journal_read(self.root,pin,PIN,t)
            g.restore_seals(self.root,self.backup,r,self.new_seals,self.failed(),t)
            self.restore_code_fixture()
            self.assert_released(r,"old",t)
            g.verify_backup(self.backup,r)
            g.same_tree(first/g.SEALS[0],self.new_seals[g.SEALS[0]])
            self.assertFalse(any(p.name.startswith(".luna-stage-tree-") for p in self.root.iterdir()))
    def test_restart_after_candidate_moved(self):self.interrupted("candidate_preserved:"+g.SEALS[0])
    def test_restart_after_stage_created(self):self.interrupted("stage_created")
    def test_restart_after_stage_verified(self):self.interrupted("stage_verified")
    def test_restart_after_tree_published(self):self.interrupted("tree_published")
    def test_stage_destination_race_preserved(self):
        r=g.tree_snapshot(self.backup/g.SEALS[0]);dest=self.base/"race-target"
        def race(where):
            if where=="stage_verified":dest.mkdir();put(dest/"foreign.txt",b"KEEP\n")
        self.assert_reject(lambda:g.stage_tree(self.backup/g.SEALS[0],dest,r,race))
        self.assertEqual((dest/"foreign.txt").read_bytes(),b"KEEP\n")
    def test_stage_source_changes_before_publish(self):
        source=self.backup/g.SEALS[0];r=g.tree_snapshot(source);dest=self.base/"not-published"
        def race(where):
            if where=="stage_verified":put(source/"nested/doc/legacy_0.md",b"changed\n")
        self.assert_reject(lambda:g.stage_tree(source,dest,r,race))
        self.assertFalse(dest.exists())
    def test_no_replace_kernel_guard(self):
        # Empty-directory collision is the POSIX rename pitfall: no-replace
        # must preserve both source and destination; never use rename fallback.
        src=self.base/"from";dst=self.base/"to";src.mkdir();dst.mkdir()
        with g.directory(self.base) as fd:
            self.assert_reject(lambda:g.move_noreplace(fd,src.name,fd,dst.name))
        self.assertTrue(src.exists() and dst.exists())

if __name__=="__main__":
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(GuardTest))
    print("LUNA_ADAPTIVE_SEAL_SYNTHETIC",result.testsRun,len(result.failures),len(result.errors),flush=True)
    raise SystemExit(not result.wasSuccessful())
