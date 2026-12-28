"""Exact managed 204-source + synthetic preserved extras investigation.
Actual original .44 verification/cycle through separate adaptive prototype.
Inputs are public reconstructed synthetic stage/old fixture + pinned descriptor,
never owner files. No provider/real service/action; host network denied outside.
"""
from pathlib import Path
import contextlib
import hashlib
import importlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import types
import unittest

assert sys.flags.isolated and sys.dont_write_bytecode
assert len(sys.argv)==5
STAGE,OLD,DESCRIPTOR=map(lambda x:Path(x).resolve(strict=True),sys.argv[1:4])
POLICY_SHA=sys.argv[4]
BASE=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def load_trusted(name,path,pin):
    st=path.lstat()
    assert stat.S_ISREG(st.st_mode) and not path.is_symlink() and st.st_uid==os.getuid() and st.st_nlink==1 and st.st_mode&0o022==0
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
    with os.fdopen(fd,"rb") as f:raw=f.read(512*1024+1)
    assert len(raw)<=512*1024 and sha(raw)==pin
    module=types.ModuleType(name);module.__file__=str(path);sys.modules[name]=module
    exec(compile(raw,str(path),"exec"),module.__dict__)
    return module
g=load_trusted("adaptive_lifecycle_seal_qa",BASE/"adaptive_lifecycle_seal_qa.py","70c5ad9d14419017ecc1984ba0a396414ec070772565db26cf074dcd70b90eb2")
p=load_trusted("adaptive_managed_maintenance_qa",BASE/"adaptive_managed_maintenance_qa.py",POLICY_SHA)
raw_desc=DESCRIPTOR.read_bytes()
assert sha(raw_desc)=="91507f1ab8d1587dfc2501e08149778a5be99be857f41c4c23730acf773b19e0"
D=json.loads(raw_desc)["fixture"];MANAGED=D["managed_new"];EXTRAS=D["preserved_top"]
assert len(MANAGED)==204 and len(EXTRAS)==11
assert g.top_hashes(STAGE)==MANAGED
PACKAGE="ede5a6d54900e9285a1100cac99a1bd25492774f3b3708bab754756856deeb63"
MARK=Path("/tmp/LUNA_MUST_NOT_EXECUTE")

def put(path,data,mode=0o600):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(data);path.chmod(mode)
def fixture_seal(path,files,version):
    path.mkdir(mode=0o700)
    for n,(b,mode) in files.items():put(path/n,b,mode)
    for d,_,_ in os.walk(path):Path(d).chmod(0o700)
    put(path/"manifest.json",g.json_bytes({"version":version,"creado":"QA synthetic fixture","files":{n:sha(b) for n,(b,_) in files.items()}}))

class Fixture:
    def __init__(self):
        self.temp=tempfile.TemporaryDirectory(prefix="luna-policy-fixture-")
        self.base=Path(self.temp.name).resolve();self.root=self.base/"luna";self.root.mkdir(mode=0o700)
        for group,source in ((MANAGED,STAGE),(EXTRAS,OLD)):
            for n,expected in group.items():
                with g.directory(source) as fd:b,mode,_=g.read_at(fd,n,g.MAX_FILE)
                assert sha(b)==expected,n
                put(self.root/n,b,mode)
        for n in g.LOCKS:put(self.root/n,b"")
        self.private={"memoria_privada.json":b'{"qa":"keep-exact"}\n',".env":b"# synthetic fixture, no credentials\n"}
        for n,b in self.private.items():put(self.root/n,b)
        self.prefix=self.base/"prefix";self.prefix.mkdir(mode=0o700)
        managed_bytes={n:((self.root/n).read_bytes(),stat.S_IMODE((self.root/n).stat().st_mode)) for n in MANAGED}
        self.managed_bytes=managed_bytes
        fixture_seal(self.root/g.SEALS[0],managed_bytes,"8.0.44")
        # Previous seal from synthetic legacy same shape, not physical owner.
        old_tree=OLD/g.SEALS[0];legacy=json.loads((old_tree/"manifest.json").read_bytes())["files"]
        legacy_bytes={}
        for n,expected in legacy.items():
            b=(old_tree/n).read_bytes();assert sha(b)==expected
            legacy_bytes[n]=(b,stat.S_IMODE((old_tree/n).stat().st_mode))
        assert len(legacy_bytes)==196
        fixture_seal(self.root/g.SEALS[1],legacy_bytes,"8.0.43")
        self.previous=g.tree_snapshot(self.root/g.SEALS[1])
        self.modes={n:x["mode"] for n,x in g.top_snapshot(self.root).items()}
        self.raw=p.make_policy(MANAGED,EXTRAS,PACKAGE,self.previous,self.modes)
        self.file=self.base/"policy.json";self.pin=p.save_policy(self.file,self.raw)
        self.policy=p.ManagedPolicy.load(self.root,self.file,self.pin,PACKAGE)
        self.original_top=g.top_snapshot(self.root)
        self.extra_top={n:self.original_top[n] for n in EXTRAS}
        self.calls=0
    def close(self):self.temp.cleanup()
    def unchanged_extra_private(self):
        actual=g.top_snapshot(self.root)
        assert all(actual[n]==v for n,v in self.extra_top.items())
        assert all((self.root/n).read_bytes()==v for n,v in self.private.items())
        g.same_tree(self.root/g.SEALS[1],self.previous)
        assert not MARK.exists()
    def fake_verifier(self,stage,tests):
        # Controlled callback verifying the curated stage; not the genuine
        # managed test suite. Actual original verifier exercised separately.
        self.calls+=1
        assert tests is True and g.top_hashes(stage)==MANAGED
        assert set(os.listdir(stage))==set(MANAGED)
        assert not set(EXTRAS)&set(os.listdir(stage))
        assert stage!=self.root
        return True,"fixture verification"
    def restore_managed(self,n):
        b,mode=self.managed_bytes[n];put(self.root/n,b,mode)

class GuardTests(unittest.TestCase):
    def setUp(self):self.f=Fixture()
    def tearDown(self):self.f.close()
    def reject(self,fn):
        with self.assertRaises((g.Held,OSError,ValueError,TypeError)):fn()
    def test_exact_ready_and_policy_pin(self):
        f=self.f;self.assertTrue(f.policy.ready())
        self.reject(lambda:p.ManagedPolicy.load(f.root,f.file,"0"*64,PACKAGE))
        self.reject(lambda:p.ManagedPolicy.load(f.root,f.file,f.pin,"0"*64))
        f.unchanged_extra_private()
    def test_unmanaged_added_blocks_before_import(self):
        f=self.f;put(f.root/"unknown.py",b"raise Exception('never execute')\n")
        with self.assertRaises(g.Held):
            with p.verified_imports(f.policy):self.fail("entered import boundary")
        self.assertNotIn("automejora_luna",sys.modules)
    def test_shadow_package_blocks_before_import(self):
        f=self.f;(f.root/"socket").mkdir()
        put(f.root/"socket"/"__init__.py",b"raise Exception('never execute')\n")
        with self.assertRaises(g.Held):
            with p.verified_imports(f.policy):self.fail("entered import boundary")
        self.assertNotIn("automejora_luna",sys.modules)
    def test_foreign_pyc_blocks(self):
        f=self.f;put(f.root/"luna_foreign.pyc",b"foreign")
        self.reject(f.policy.ready)
    def test_pending_journal_blocks_before_import(self):
        f=self.f
        for n in p.JOURNALS:
            put(f.root/n,b"synthetic pending")
            with self.assertRaises(g.Held):
                with p.verified_imports(f.policy):self.fail("entered import boundary")
            (f.root/n).unlink()
        self.assertNotIn("automejora_luna",sys.modules)
        self.assertTrue(f.policy.ready())
    def test_changed_managed_bytes_not_overwritten(self):
        f=self.f;n="luna.py";put(f.root/n,b"# owner change must remain\n",f.modes[n])
        self.reject(lambda:f.policy.restore_missing(f.fake_verifier))
        self.assertEqual((f.root/n).read_bytes(),b"# owner change must remain\n")
        self.assertEqual(f.calls,0);f.unchanged_extra_private()
    def test_preserved_mode_or_content_tamper_no_verify(self):
        f=self.f;n=next(iter(EXTRAS));orig=(f.root/n).read_bytes()
        (f.root/n).chmod(0o640)
        self.reject(lambda:f.policy.verify(f.fake_verifier))
        put(f.root/n,orig+b"# changed",f.modes[n])
        self.reject(lambda:f.policy.restore_missing(f.fake_verifier))
        self.assertEqual(f.calls,0)
    def test_managed_mode_tamper_held(self):
        f=self.f;n="luna.py";(f.root/n).chmod(0o640)
        self.reject(f.policy.ready);self.reject(lambda:f.policy.restore_missing(f.fake_verifier))
        self.assertEqual(f.calls,0)
    def test_local_manifest_cannot_rebase(self):
        f=self.f;n="luna.py"
        put(f.root/g.SEALS[0]/n,b"# foreign contents\n",f.modes[n])
        m=json.loads((f.root/g.SEALS[0]/"manifest.json").read_bytes());m["files"][n]=sha(b"# foreign contents\n")
        put(f.root/g.SEALS[0]/"manifest.json",g.json_bytes(m))
        self.reject(f.policy.ready)
        self.reject(lambda:f.policy.seal_if_absent(f.fake_verifier))
        self.assertEqual(f.calls,0);f.unchanged_extra_private()
    def test_previous_seal_modified_held(self):
        f=self.f;n=next(iter(f.previous["files"]))
        path=f.root/g.SEALS[1]/n
        put(path,path.read_bytes()+b" ")
        self.reject(f.policy.ready)
    def test_missing_known_file_repaired_only_from_exact_seal(self):
        f=self.f;n="luna.py";(f.root/n).unlink()
        self.reject(f.policy.ready)
        self.assertTrue(f.policy.restore_missing(f.fake_verifier)[0])
        self.assertEqual(f.calls,1);self.assertEqual(g.top_snapshot(f.root),f.original_top)
        f.unchanged_extra_private()
    def test_missing_with_mutated_other_file_not_repaired(self):
        f=self.f;n="luna.py";(f.root/n).unlink();put(f.root/"nube_luna.py",b"# change\n",f.modes["nube_luna.py"])
        self.reject(lambda:f.policy.restore_missing(f.fake_verifier));self.assertFalse((f.root/n).exists())
        self.assertEqual(f.calls,0)
    def test_missing_without_exact_seal_not_repaired(self):
        f=self.f;n="luna.py";(f.root/n).unlink()
        put(f.root/g.SEALS[0]/n,b"bad")
        self.reject(lambda:f.policy.restore_missing(f.fake_verifier));self.assertFalse((f.root/n).exists())
        self.assertEqual(f.calls,0)
    def test_missing_file_race_no_overwrite(self):
        f=self.f;n="luna.py";(f.root/n).unlink()
        def race(where):
            if where=="before:"+n:put(f.root/n,b"# foreign arrived\n")
        self.reject(lambda:f.policy.restore_missing(f.fake_verifier,race))
        self.assertEqual((f.root/n).read_bytes(),b"# foreign arrived\n")
        f.unchanged_extra_private()
    def test_missing_seal_exact_create_preserves_previous(self):
        f=self.f;shutil.rmtree(f.root/g.SEALS[0])
        self.assertTrue(f.policy.seal_if_absent(f.fake_verifier)[0])
        self.assertEqual(f.calls,1);self.assertTrue(f.policy.ready());f.unchanged_extra_private()
        self.assertTrue(f.policy.seal_if_absent(f.fake_verifier)[0]);self.assertEqual(f.calls,1)
    def test_missing_seal_failed_QA_never_published(self):
        f=self.f;shutil.rmtree(f.root/g.SEALS[0])
        self.reject(lambda:f.policy.seal_if_absent(lambda *_:(False,"synthetic failure")))
        self.assertFalse((f.root/g.SEALS[0]).exists());f.unchanged_extra_private()
    def test_missing_seal_unknown_extra_held_without_QA(self):
        f=self.f;shutil.rmtree(f.root/g.SEALS[0]);put(f.root/"unknown.py",b"never execute")
        self.reject(lambda:f.policy.seal_if_absent(f.fake_verifier))
        self.assertEqual(f.calls,0);self.assertFalse((f.root/g.SEALS[0]).exists())
    def test_stage_full_QA_callback_only_managed(self):
        f=self.f;self.assertTrue(f.policy.verify(f.fake_verifier)[0]);self.assertEqual(f.calls,1);f.unchanged_extra_private()
    def test_stage_tamper_after_verifier_blocked(self):
        f=self.f
        def tamper(stage,tests):
            f.fake_verifier(stage,tests);put(stage/"unknown.py",b"never execute");return True,"bad"
        self.reject(lambda:f.policy.verify(tamper))
        f.unchanged_extra_private()

class Observer:
    def __init__(self,fixture):
        self.fixture=fixture;self.full=[];self.notifications=0;self.commands=[]
    def enviar(self,_):
        self.notifications+=1
        raise AssertionError("external notification forbidden in QA")
    def __call__(self,args,**kw):
        self.commands.append(str(args[0]))
        if Path(args[0]).name=="sv":
            return subprocess.CompletedProcess(args,127,"","synthetic no runit")
        if Path(args[0]).name in {"curl","wget","ssh","pkg","apt","pip","pip3","systemctl"}:
            raise AssertionError("forbidden command")
        is_suite="-c" in args and any(isinstance(t,str) and "unittest.defaultTestLoader.discover" in t for t in args)
        if is_suite:
            cwd=Path(kw["cwd"]).resolve()
            assert cwd!=self.fixture.root and g.top_hashes(cwd)==MANAGED
            assert not set(EXTRAS)&set(os.listdir(cwd))
        result=subprocess.run(args,**kw)
        if is_suite:
            out=(result.stdout or "")+"\n"+(result.stderr or "")
            m=re.search(r"Ran (\d+) tests? in ([\d.]+)s",out)
            if not m:raise AssertionError("no managed QA count")
            rec={"rc":result.returncode,"ran":int(m[1]),"seconds":m[2],"status":next((x for x in out.splitlines() if x.startswith(("OK","FAILED"))),"unknown")}
            self.full.append(rec);print("LUNA_ACTUAL_MANAGED_ORIGINAL_SUITE",json.dumps(rec),flush=True)
            if result.returncode!=0:print("LUNA_ACTUAL_MANAGED_ORIGINAL_SUITE_FAILURE_TAIL",out[-3000:],flush=True)
        return result

def actual_gate():
    f=Fixture();o=Observer(f)
    try:
        # Managed imports only, never add root to sys.path or invoke any extra.
        with p.verified_imports(f.policy) as finder:
            module=importlib.import_module("automejora_luna")
            assert sha(Path(module.__file__).read_bytes())==p.AUTO_SHA
            try:importlib.import_module("test_fixture_side_effect")
            except ImportError:pass
            else:raise AssertionError("preserved module executed")
            Derived=p.adapted_system(module,f.policy)
            s=Derived(f.root,prefix=f.prefix,ejecutor=o,notificador=o)
            # Original complete verifier called once, no unknown code.
            start=time.monotonic();ok,detail=s.verificar_directorio(f.root,con_pruebas=True)
            print("LUNA_ACTUAL_MANAGED_VERIFIER",ok,detail,flush=True)
            assert ok is True and len(o.full)==1 and o.full[0]["rc"]==0 and o.full[0]["ran"]>=506
            assert s._estado_codigo_actual()==MANAGED
            assert set(n for n,_ in s._archivos_codigo())==set(MANAGED)
            assert all(n not in EXTRAS for n in finder.loaded)
            # Exercise original cycle with policy namespace cache; suppress
            # optional missing pypdf recommendation as recently inspected.
            s.estado["ultimo_intento_pypdf"]=time.time()
            module.registrar_verificacion(s.estado,f.policy.fingerprint(),True,time.monotonic()-start)
            module.guardar_json_atomico(s.state_file,s.estado)
            result=s.ciclo(avisar=False)
            print("LUNA_ACTUAL_MANAGED_CYCLE",json.dumps({"ok":result.get("ok"),"verification":result.get("verificacion"),"mode":result.get("modo_verificacion"),"held":result.get("held"),"evolution":result.get("evolucion"),"pending":len(result.get("pendientes",[]))},ensure_ascii=False),flush=True)
            assert "held" not in result and result.get("modo_verificacion")=="reutilizadas",result
            assert len(o.full)==1 and result.get("evolucion")=="sin cambios gestionados; no se promocionan archivos ajenos"
            f.unchanged_extra_private()
            before=s.state_file.read_bytes()
            # Runtime tamper after import: actual guarded cycle must return
            # before local integration, tests, repairs, notifications or state write.
            n=next(iter(EXTRAS));orig=(f.root/n).read_bytes();put(f.root/n,orig+b"# modified",f.modes[n])
            count=len(o.commands)
            held=s.ciclo(avisar=False)
            assert held.get("ok") is False and "held" in held and len(o.commands)==count
            assert s.state_file.read_bytes()==before
            assert s.reparar([])==[] and s._cuarentenar_codigo(n)[0] is False and s._reiniciar_servicio()[0] is False
            assert (f.root/n).read_bytes()==orig+b"# modified";put(f.root/n,orig,f.modes[n])
            for journal in p.JOURNALS:
                put(f.root/journal,b"synthetic pending")
                held=s.ciclo(avisar=False)
                assert held.get("ok") is False and "held" in held and len(o.commands)==count and s.state_file.read_bytes()==before
                (f.root/journal).unlink()
            # Foreign extra and modified known managed path: no restart,
            # verification, promotion, quarantine, or overwrite.
            put(f.root/"unknown.py",b"# unrelated; never execute\n")
            held=s.ciclo(avisar=False);assert held.get("ok") is False and "held" in held
            assert (f.root/"unknown.py").exists() and len(o.commands)==count
            (f.root/"unknown.py").unlink()
            name="luna.py";data=f.managed_bytes[name][0];put(f.root/name,data+b"# unexpected\n",f.modes[name])
            assert s.restaurar_codigo()[0] is False and s.sellar_version_buena()[0] is False
            assert s._observar_evolucion(False)==p.HELD and (f.root/name).read_bytes()==data+b"# unexpected\n"
            put(f.root/name,data,f.modes[name])
            assert s._managed_ready() and o.notifications==0 and len(o.full)==1
            f.unchanged_extra_private()
            print("LUNA_ACTUAL_MANAGED_CYCLE_EARLY_HELD_BOUNDARIES_PASS",len(finder.loaded),"managed imports no preserved",flush=True)
    finally:f.close()

if __name__=="__main__":
    assert not MARK.exists(),"isolated marker already exists"
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(GuardTests))
    print("LUNA_MANAGED_POLICY_FIXTURE",result.testsRun,len(result.failures),len(result.errors),flush=True)
    if not result.wasSuccessful():raise SystemExit(1)
    actual_gate()
    assert not MARK.exists()
    print("LUNA_MANAGED_POLICY_ACTUAL_SOURCE_PASS_HELD_QA_ONLY",flush=True)
