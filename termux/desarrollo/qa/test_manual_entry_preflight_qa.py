"""Synthetic filesystem and exact public .43/1126 source; no service or network.
Uses a real flock, checks drift and byte/mtime preservation. Supervisor status
is fixture evidence only; real native lifecycle is a separate gate.
"""
import contextlib,fcntl,hashlib,json,os,shutil,stat,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import manual_entry_preflight_qa as e
from manual_lifecycle_qa import JOURNAL, ORIGINAL
from manual_gate_qa import LOCK, PAUSE, STATE

LAB=Path(__file__).parent
MAPS=e.maps_from_bytes((LAB/"manual_1126_installed_maps.json").read_bytes())
PACKAGE=(LAB/"delta.literal").read_text()
BOOT=(LAB/"old_boot_qa.sh").read_bytes()
class Resources:
    def memoria_kb(self):return {"MemAvailable":2*1024*1024}
    def mantenimiento_disponible(self):return True,"fixture"
class Supervisor:
    def __init__(self,l):
        self.paths={}
        self.states={n:{"state":"running","pid":os.getpid(),"start_id":"0"*36+":1","marker":False,"run_hash":"f"*64} for n in e.NAMES}
    def observe(self,n):return self.states[n]
class Test(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        home=Path(self.temp.name)/"home"; home.mkdir()
        prefix=home.parent/"usr";b=prefix/"bin";b.mkdir(parents=True)
        for n in ("python","sv","runsv"):
            p=b/n;p.write_bytes(b"fixture");p.chmod(0o700)
        service=prefix/"var/service";service.mkdir(parents=True)
        root=home/"luna";shutil.copytree(LAB/"exact43",root,ignore=shutil.ignore_patterns("__pycache__"))
        state=home/".config/luna/estado_keys.json";state.parent.mkdir(parents=True);state.write_text("{}");state.chmod(0o600)
        self.l=e.layout(home,prefix,executable=b/"python")
        self.root=root
        (root/LOCK).touch(mode=0o600)
        self.lock=(root/".luna_telegram.lock").open("w+");self.lock.write(str(os.getpid()));self.lock.flush()
        self.addCleanup(self.lock.close);fcntl.flock(self.lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        self.seal("old")
        self.supervisor=Supervisor(self.l)
        (root/"memoria_telegram.json").write_text('{"synthetic":"do not change"}');(root/"memoria_telegram.json").chmod(0o600)
    def seal(self,phase):
        p=self.root/".luna_last_good";p.mkdir(mode=0o700)
        for n in MAPS[phase]:shutil.copy2(self.root/n,p/n)
        (p/"manifest.json").write_text(json.dumps({"version":"8.0.43" if phase=="old" else "8.0.44","files":MAPS[phase]}))
    def snapshot(self):
        result={}
        for p in self.l.home.rglob("*"):
            if p.is_file() and not p.is_symlink():result[str(p)]=(p.read_bytes(),p.stat().st_mtime_ns,stat.S_IMODE(p.stat().st_mode))
        return result
    def inspect(self,package=PACKAGE, maps=MAPS):
        with e.existing_lock(self.root):
            return e.inspect_locked(self.l,package,maps,BOOT,adapter_factory=lambda _:self.supervisor,resources_factory=Resources)
    def refuse(self):
        before=self.snapshot()
        with self.assertRaises((OSError,ValueError,RuntimeError,KeyError,TypeError)):self.inspect()
        self.assertEqual(self.snapshot(),before)
    def test_exact_43_read_only(self):
        before=self.snapshot();self.assertEqual(self.inspect(),"BASE_43_COMPROBADA");self.assertEqual(self.snapshot(),before)
    def test_lock_busy(self):
        with e.existing_lock(self.root):
            self.refuse()
    def test_missing_lock_no_create(self):
        (self.root/LOCK).unlink();self.refuse();self.assertFalse((self.root/LOCK).exists())
    def test_symlink_lock(self):
        (self.root/LOCK).unlink();(self.root/LOCK).symlink_to(self.root/"memoria_telegram.json");self.refuse()
    def test_forged_code(self):
        (self.root/"luna.py").write_text("raise Exception('not executed')");self.refuse()
    def test_extra_code(self):
        (self.root/"unexpected.py").write_text("raise Exception('not executed')");self.refuse()
    def test_hardlinked_code(self):
        os.link(self.root/"luna.py",self.l.home/"other");self.refuse()
    def test_forged_seal(self):
        (self.root/".luna_last_good/luna.py").write_text("not original");self.refuse()
    def test_bad_previous(self):
        (self.root/".luna_last_good.previous").mkdir();self.refuse()
    def test_unknown_boot(self):
        d=self.l.home/".termux/boot";d.mkdir(parents=True);(d/"other").write_text("unknown");self.refuse()
    def test_pause(self):
        (self.root/PAUSE).touch();self.refuse()
    def test_quarantine(self):
        (self.root/STATE).write_text(json.dumps({"bloqueado":e.EXPECTED}));self.refuse()
    def test_original_journal_only(self):
        (self.root/ORIGINAL).write_text("{}");self.refuse()
    def seed_manual_journal(self):
        p=self.root/JOURNAL
        p.write_text(json.dumps({"schema":1,"package":e.EXPECTED,"token":"a"*32,
                                 "services":self.supervisor.states,"ready":{}}))
        p.chmod(0o600)
    def test_recovery_read_only(self):
        self.seed_manual_journal()
        before=self.snapshot()
        self.assertEqual(self.inspect(),"RECUPERACION_COMPROBABLE")
        self.assertEqual(self.snapshot(),before)
    def test_recovery_refuses_extra_code(self):
        self.seed_manual_journal()
        (self.root/"unexpected.py").write_text("foreign")
        self.refuse()
    def test_recovery_refuses_modified_unchanged(self):
        self.seed_manual_journal()
        n=next(n for n,v in MAPS["old"].items() if MAPS["new"].get(n)==v and n not in {"luna_actualizador_motor.py","luna_canal_entrega.py","luna_recursos.py"})
        (self.root/n).write_text("foreign")
        self.refuse()
    def test_manual_unknown_journal(self):
        p=self.root/JOURNAL;p.write_text("{}");p.chmod(0o600);self.refuse()
    def test_not_running(self):
        self.supervisor.states["luna-automejora"]["state"]="down";self.refuse()
    def test_consumer_not_owned(self):
        fcntl.flock(self.lock,fcntl.LOCK_UN);self.refuse()
    def test_consumer_wrong_pid(self):
        self.supervisor.states["luna-telegram"]["pid"]=os.getpid()+1;self.refuse()
    def test_unknown_watcher_state(self):
        self.l.state.unlink();self.refuse()
    def test_package_mismatch(self):
        with self.assertRaises(RuntimeError):self.inspect(PACKAGE+"\n")
    def test_maintenance_lock_symlink(self):
        (self.root/".luna_automejora.lock").symlink_to(self.root/"memoria_telegram.json")
        self.refuse()
    def test_maintenance_lock_fifo(self):
        os.mkfifo(self.root/".luna_automejora.lock")
        with self.assertRaises(RuntimeError):self.inspect()
    def test_map_mismatch(self):
        with self.assertRaises(RuntimeError):e.maps_from_bytes(b"{}")
    def test_unchanged_files_recovery_gate(self):
        self.assertEqual(e.verify_mixed_map(self.root,MAPS["old"],MAPS["new"]),MAPS["old"])
        p=self.root/"luna.py";p.write_text("foreign")
        with self.assertRaises(RuntimeError):e.verify_mixed_map(self.root,MAPS["old"],MAPS["new"])
    def test_extra_code_recovery_gate(self):
        (self.root/"extra.sh").write_text("foreign")
        with self.assertRaises(RuntimeError):e.verify_mixed_map(self.root,MAPS["old"],MAPS["new"])
    def test_layout_symlink(self):
        b=self.l.prefix/"bin";p=b/"sv";p.unlink();p.symlink_to(b/"runsv")
        with self.assertRaises(RuntimeError):e.layout(self.l.home,self.l.prefix,executable=b/"python")
    def test_wrong_runtime(self):
        with self.assertRaises(RuntimeError):e.layout(self.l.home,self.l.prefix,executable=self.l.sv)
    def test_state_permission(self):
        self.l.state.chmod(0o644)
        with self.assertRaises(RuntimeError):e.layout(self.l.home,self.l.prefix,executable=self.l.python)

if __name__=="__main__":unittest.main(verbosity=2)
