"""One exact real-runit entry exercise, with actual automejora daemon.
Only CI rootless fixture: fake provider keys, synthetic Telegram transport,
network namespace isolated, no phone, no publication. Reuses proven setup.
"""
import hashlib,sys,os,time,json,io,subprocess
from pathlib import Path
lab=Path(sys.argv[1]).resolve(strict=True)
sys.path.insert(0,str(lab))
from manual_entry_preflight_qa import layout, adapter_for, existing_lock, inspect_locked, maps_from_bytes
from manual_entry_runner_qa import run_checked
from manual_gate_qa import LOCK
from manual_lifecycle_qa import JOURNAL, ORIGINAL
from manual_integrated_941_qa import code_map, verify_seal
from runit_identity_strict_qa import consumer_lock

def replace_once(s,a,b):
    assert s.count(a)==1,a[:100]
    return s.replace(a,b)

source=(lab/"manual_integrated_941_runit_fixture.py").read_text()
assert hashlib.sha256(source.encode()).hexdigest()=="7559a2f0266de543dfadf4f08f8d643e0fc1f367b5530d65ca122fc8f7e0d9dc"
source=source[:source.index("# Additional actual downgrade/re-upgrade history test")]
# Keep the already verified fixture's original lifecycle source pin.
# Change its disposable Case definition only, not the Luna source files.
anchor='exec(compile(source[:source.index(\'run_case("manual-success",success)\')],scope["__file__"],"exec"),scope)'
addition=r'''
a='exec(compile(defs,str(lab/"watcher_fixture.py"),"exec"),scope)'
extra = r"""
def only(old,new):
    global defs
    assert defs.count(old)==1,old
    defs=defs.replace(old,new)
only('self.prefix=self.base/"prefix"', 'self.prefix=self.base/"usr"')
only('(self.prefix/"bin/python").symlink_to(sys.executable)',
     'shutil.copy2(Path(sys.executable).resolve(),self.prefix/"bin/python")\n        shutil.copy2(sv,self.prefix/"bin/sv")\n        shutil.copy2(runsv,self.prefix/"bin/runsv")')
only('self.setup("luna-automejora","exec /bin/sleep 600")',
     'self.setup("luna-automejora",\'cd "$HOME/luna" || exit 1\\nexec "$PREFIX/bin/python" -u "$HOME/luna/automejora_luna.py" --daemon --no-notify\',down=True)')
only('path=self.base/"services"/name', 'path=self.prefix/"var/service"/name')
only('subprocess.Popen([str(runsv),str(path)]', 'subprocess.Popen([str(self.prefix/"bin/runsv"),str(path)]')
only('"PREFIX":str(self.prefix),"PATH":str(lab/"bin")',
     '"PREFIX":str(self.prefix),"TMPDIR":str(self.home),"LUNA_AUTOMEJORA_INTERVAL":"60","PATH":str(lab/"bin")')
"""
assert source.count(a)==1
source=source.replace(a,extra+"\n"+a)
'''
source=replace_once(source,anchor,addition+"\n"+anchor)
defs={"__name__":"real_auto_fixture_defs","__file__":str(lab/"manual_integrated_941_runit_fixture.py")}
exec(compile(source,defs["__file__"],"exec"),defs)
maps=defs["maps"]
package=defs["package"]
map_bytes=(lab/"manual_1126_installed_maps.json").read_bytes()
assert maps_from_bytes(map_bytes)==maps
# Running the exact old and new automejora scripts, never a sleeper.
c=defs["prepare"]("auto",worker=True)
try:
    with defs["context"](c):
        os.environ["PREFIX"]=str(c.prefix)
        defs["seed_old_state"](c)
        defs["seed_seal"](c)
        boot=defs["seed_boot"](c)
        (c.root/LOCK).touch(mode=0o600)
        # Existing synthetic owner preference: pause only external research
        # through actual .43 module before starting its daemon.
        q=subprocess.run([sys.executable,"-I","-c",'''
import sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from luna_curiosidad import Curiosidad
print(Curiosidad(Path(sys.argv[1])).agregar("pausa"))
''',str(c.root)],capture_output=True,timeout=10)
        assert q.returncode==0,(q.returncode,q.stderr)
        state=c.root/"estado_automejora.json"
        # This marker was created solely by our fixture setup, not an
        # existing owner marker. Start the genuine old maintenance worker.
        (c.paths["luna-automejora"]/"down").unlink()
        assert c.command("up","luna-automejora").returncode==0
        l=layout(c.home,c.prefix,executable=c.prefix/"bin/python")
        supervisor=adapter_for(l)
        def completed(version):
            try:
                d=json.loads(state.read_text())
                if d.get("version_luna")!=version:return False
                return d
            except (OSError,ValueError):return False
        old_report=defs["scope"]["wait"](lambda:completed("8.0.43"),"actual old automejora cycle",timeout=240)
        assert old_report["agentes"]["verificacion"]!="pruebas FALLARON",old_report["verificacion"]
        old_process=supervisor.observe("luna-automejora")
        assert any(e["event"]=="start" and e["pid"]==old_process["pid"] and e["sha"]==maps["old"]["automejora_luna.py"] for e in c.records())
        # Read-only gate uses real runit status for all three and real resource
        # module (not an injected resource allowance).
        with existing_lock(l.root):
            assert inspect_locked(l,package,maps,defs["BOOT"])=="BASE_43_COMPROBADA"
        print("ENTRY_REAL_43_AUTOMEJORA_CYCLE_AND_GATE_PASS",flush=True)
        before={n:(c.root/n).read_bytes() for n in (".env",".telegram_owner","memoria_telegram_offset.json","modelo-prueba.gguf")}
        # One explicit cancel after actual original motor preflight.
        screen=io.StringIO()
        assert run_checked(l,package,map_bytes,defs["BOOT"],ask=lambda _:"CANCELAR",screen=screen)=="cancelled",screen.getvalue()
        assert code_map(c.root)==maps["old"] and verify_seal(c.root,maps["old"],"8.0.43")
        assert boot.inspect()[0]=="legacy" and not boot.backup.exists()
        assert supervisor.observe("luna-automejora")["start_id"]==old_process["start_id"]
        print("ENTRY_REAL_CANCEL_PRESERVED_AUTOMEJORA_PASS",flush=True)
        screen=io.StringIO()
        assert run_checked(l,package,map_bytes,defs["BOOT"],ask=lambda _:"INSTALAR",screen=screen)=="installed",screen.getvalue()
        assert code_map(c.root)==maps["new"] and verify_seal(c.root,maps["new"],"8.0.44")
        assert boot.inspect()[0]=="guarded" and not (c.root/JOURNAL).exists() and not (c.root/ORIGINAL).exists()
        now=supervisor.observe("luna-automejora")
        assert now["start_id"]!=old_process["start_id"]
        assert any(e["event"]=="start" and e["pid"]==now["pid"] and e["sha"]==maps["new"]["automejora_luna.py"] for e in c.records())
        new_report=defs["scope"]["wait"](lambda:completed("8.0.44"),"actual new automejora cycle",timeout=240)
        assert new_report["agentes"]["verificacion"]!="pruebas FALLARON",new_report["verificacion"]
        assert supervisor.observe("luna-automejora")["start_id"]==now["start_id"]
        assert all((c.root/n).read_bytes()==v for n,v in before.items())
        with existing_lock(l.root):
            assert inspect_locked(l,package,maps,defs["BOOT"])=="CANDIDATO_COMPROBADO"
        assert consumer_lock(c.root/".luna_telegram.lock",supervisor.observe("luna-telegram")["pid"])
        assert all(not os.path.lexists(p/"down") for p in c.paths.values())
        print("ENTRY_REAL_1126_AUTOMEJORA_CYCLE_AND_PRESERVATION_PASS",flush=True)
finally:
    c.close()
