"""QA integrated entry, exact .43->941, actual runit and watcher.
No network or physical phone; Telegram and watcher real code, synthetic transport; automejora sleep fixture. Original channel
revisar() tested while locked, and after abrupt installer death.
"""
from pathlib import Path
import hashlib,sys,os,json,shutil,subprocess,io,importlib,importlib.util,time
lab=Path(sys.argv[1]).resolve(strict=True)
sys.path.insert(0,str(lab))
from manual_integrated_941_qa import integrated,code_map,verify_seal,EXPECTED
from manual_lifecycle_qa import JOURNAL,ORIGINAL,WATCHER,MAINS
from manual_gate_qa import channel_lock
from provision_parent_guard_qa import transfer,MODEL,AAR,CARD,LICENSE,THIRDPARTY,verify_directory, TARGET as ASSET_DIR
from boot_guard_install_qa import BootProtection
from boot_hold_guard_qa import guarded
import base64
source=(lab/"manual_lifecycle_runit_941_fixture.py").read_text()
assert hashlib.sha256(source.encode()).hexdigest()=="bde9fd73d5a3d9e575925e89ed2fe6127d0d4b8929c9e5b97d43d258dd4a277a"
scope={"__name__":"integrated_fixture_defs","__file__":str(lab/"manual_lifecycle_runit_941_fixture.py")}
exec(compile(source[:source.index('run_case("manual-success",success)')],scope["__file__"],"exec"),scope)
old=scope["old"];new=scope["new"];package=scope["package"]
prepare=scope["prepare"];context=scope["context"];load_motor=scope["load_motor"]
Supervisor=scope["Supervisor"];data=scope["data"];code=scope["code"]
maps=json.loads((lab/"manual_941_code_maps.json").read_text())
assert maps=={"old":code_map(old),"new":code_map(new)}
BOOT=(lab/"old_boot_qa.sh").read_bytes()
WORKER=base64.b64decode((lab/"worker.b64").read_bytes(),validate=False)
ASSETS={MODEL:lab/"assets/model.onnx",AAR:lab/"assets/ort.aar",CARD:lab/"assets/MODEL-CARD.md",
        LICENSE:lab/"assets/ONNXRUNTIME-LICENSE.txt",THIRDPARTY:lab/"assets/ONNXRUNTIME-THIRDPARTY.txt"}
def seed_boot(c):
    assert c.root==c.home/"luna"
    b=BootProtection(c.home,BOOT);b.boot.mkdir(parents=True,mode=0o700)
    b.path.write_bytes(BOOT);b.path.chmod(0o700)
    return b
def fetch_pinned(pin,dest):
    with ASSETS[pin].open("rb") as f: transfer(f,dest,pin)
def boot_during_pending(c):
    # Execute exact protected boot script with dummy daemon/sv commands
    # and actual pending journals/hold paths in this isolated fixture.
    b=BootProtection(c.home,BOOT)
    assert b.inspect()[0]=="guarded" and (c.root/JOURNAL).is_file()
    marker=c.paths["luna-telegram"]/"down";before=marker.read_bytes()
    prefix=c.base/"boot-prefix";bin_dir=prefix/"bin";bin_dir.mkdir(parents=True)
    (prefix/"var").mkdir();(prefix/"var/service").symlink_to(c.base/"services")
    for n,body in (("termux-wake-lock","exit 0"),("service-daemon","exit 0"),("sv",'printf up >> "$HOME/boot-event"')):
        p=bin_dir/n;p.write_text("#!/bin/sh\n"+body+"\n");p.chmod(0o700)
    r=subprocess.run(["/bin/sh"],input=b.path.read_bytes(),env={"HOME":str(c.home),"PREFIX":str(prefix),"PATH":str(bin_dir)+":/usr/bin:/bin"},capture_output=True,timeout=10)
    assert r.returncode==0 and marker.read_bytes()==before and not (c.home/"boot-event").exists()

class Resources:
    @staticmethod
    def memoria_kb():return {"MemAvailable":2*1024*1024}
    @staticmethod
    def mantenimiento_disponible():return True,"fixture"
def seed_seal(c):
    # The exact old fixture has no seal from physical .43. Construct
    # only a synthetic known-old seal for the tests; new seal is produced
    # by the real original motor, never fixture fabrication.
    base=c.root/".luna_last_good";base.mkdir(mode=0o700)
    for n in maps["old"]:shutil.copy2(c.root/n,base/n)
    (base/"manifest.json").write_text(json.dumps({"version":"8.0.43","files":maps["old"]}))
    assert verify_seal(c.root,maps["old"],"8.0.43")
def invoke(c,ask,**kwargs):
    screen=io.StringIO()
    result=integrated(c.root,c.home,load_motor(c.root),Resources,package,maps["old"],maps["new"],Supervisor(c),
                      ask=ask,screen=screen,boot_original=BOOT,**kwargs)
    return result,screen.getvalue()
def run(name,fn,**kwargs):
    c=prepare(name,**kwargs)
    try:
        with context(c):
            seed_seal(c);fn(c)
    finally:c.close()
def probe_channel(c):
    # Actual old canal.revisar must abort before callbacks as fd held
    # in DIFFERENT process. No real network/real Telegram.
    p=subprocess.run([sys.executable,"-I","-c","""
import sys
sys.path.insert(0,sys.argv[1])
from luna_canal_entrega import revisar
def fail(*a):raise AssertionError('callback called under lock')
print(revisar(sys.argv[1],leer=fail,instalar=fail,avisar=fail,recursos=fail))
""",str(c.root)],capture_output=True,text=True,timeout=10)
    assert p.returncode==0 and p.stdout.strip()=="ocupado",(p.returncode,p.stdout,p.stderr)
def send_synthetic(c,new_expected):
    rows=[{"update_id":500,"message":{"message_id":500,"date":1790000000,"chat":{"id":123,"type":"private"},"text":"/version"}}]
    if new_expected:rows.append({"update_id":501,"message":{"message_id":501,"date":1790000001,"chat":{"id":123,"type":"private"},"text":"17+35×2"}})
    temp=c.base/"requests.tmp";temp.write_text(json.dumps(rows));os.replace(temp,c.base/"requests.json")
    expected="version_new" if new_expected else "version_old"
    target=502 if new_expected else 501
    def check():
        try:offset=int((c.root/"memoria_telegram_offset.json").read_text())
        except (OSError,ValueError):return False
        events=c.records()
        if offset!=target or sum(e["event"]==expected for e in events)!=1:return False
        if new_expected:
            try:receipt=json.loads((c.root/"estado_entrega_telegram.json").read_text())
            except (OSError,ValueError):return False
            if receipt["active"] is not None or receipt["incidencias"]!=0 or sum(e["event"]=="math_87" for e in events)!=1:return False
        return True
    try:scope["wait"](check,"actual Telegram version"+(" and math" if new_expected else ""),timeout=15)
    except AssertionError:
        # Only synthetic result counts and numeric cursor; never message text.
        from collections import Counter
        try:receipt=json.loads((c.root/"estado_entrega_telegram.json").read_text())
        except (OSError,ValueError):receipt={}
        print("FIXTURE_REPLY_DIAGNOSTIC",dict(Counter(e["event"] for e in c.records())),receipt.get("cursor"),receipt.get("incidencias"),bool(receipt.get("active")),flush=True)
        raise
    time.sleep(.5)
    assert check()
    new_hash=maps["new"]["telegram_luna.py"]
    if new_expected:
        # Initial provider health cycle really runs after 8s; no generic
        # startup/catalog notification to the owner, but useful replies.
        scope["wait"](lambda:any(e["event"]=="catalog_check" and e.get("sha")==new_hash for e in c.records()),"actual quiet health cycle",timeout=15)
        telegram_pid=Supervisor(c).observe("luna-telegram")["pid"]
        assert not any(e["event"]=="notice" and e["pid"]==telegram_pid for e in c.records())
        print("INTEGRATED_ACTUAL_STARTUP_CATALOG_QUIET",flush=True)
        def emptied():
            try:receipt=json.loads((c.root/"estado_entrega_telegram.json").read_text())
            except (OSError,ValueError):return False
            return receipt["cola_vacia"] is True and not receipt["pendientes"]
        scope["wait"](emptied,"actual queue confirmed empty",timeout=10)
        before=len(c.records())
        # A synthetic new epoch, eight days later in server timestamps.
        # The previous high offset must not be sent on the idle poll.
        row={"update_id":12,"message":{"message_id":12,"date":1790000001+8*86400,"chat":{"id":123,"type":"private"},"text":"10×4÷2"}}
        temp=c.base/"requests.tmp";temp.write_text(json.dumps([row]));os.replace(temp,c.base/"requests.json")
        def lower():
            try:receipt=json.loads((c.root/"estado_entrega_telegram.json").read_text())
            except (OSError,ValueError):return False
            return (receipt["cursor"]==13 and receipt["epoca"]==1 and receipt["cola_vacia"]
                    and receipt["incidencias"]==0 and sum(e["event"]=="math_20" for e in c.records())==1)
        scope["wait"](lower,"actual new lower ID",timeout=15)
        assert not any(e["event"]=="poll" and e.get("offset")==502 and e.get("sha")==new_hash for e in c.records()[before:])
        print("INTEGRATED_ACTUAL_LOWER_EPOCH_NO_STALE_ACK",flush=True)
    assert not any(e["event"]=="poll" and e.get("sha")==new_hash and e.get("pending") for e in c.records())
    print("INTEGRATED_ACTUAL_SYNTHETIC_TELEGRAM_REPLY",expected,target,flush=True)
def memory_recall(c):
    path=c.root/"memoria_telegram.json";before=path.read_bytes()
    def ask(i,event):
        row={"update_id":i,"message":{"message_id":i,"date":1790000001+8*86400+i,"chat":{"id":123,"type":"private"},"text":"¿Qué te acabo de contar?"}}
        temp=c.base/"requests.tmp";temp.write_text(json.dumps([row]));os.replace(temp,c.base/"requests.json")
        def done():
            try:d=json.loads((c.root/"estado_entrega_telegram.json").read_text())
            except (OSError,ValueError):return False
            return (d["cursor"]==i+1 and d["cola_vacia"] and d["incidencias"]==0 and
                    sum(e["event"]==event for e in c.records())==1)
        scope["wait"](done,"history reply "+event,timeout=15)
        assert not any(e["event"]=="socket_denied" for e in c.records())
    ask(13,"history_owner")
    assert path.read_bytes()==before
    saved=c.root/"synthetic-history-original";path.rename(saved)
    path.write_bytes(b'{"broken":');path.chmod(0o600)
    ask(14,"history_unreadable")
    assert path.read_bytes()==b'{"broken":' and saved.read_bytes()==before
    print("INTEGRATED_ACTUAL_PRIVATE_HISTORY_RECALL_AND_CORRUPTION_REFUSAL",flush=True)
def success(c):
    b=seed_boot(c)
    def ask(_):
        probe_channel(c);assert b.inspect()[0]=="legacy";return "INSTALAR"
    result,screen=invoke(c,ask,vision_selected=False)
    assert result=="installed",(result,screen)
    assert "comprueba /version una sola vez" in screen
    assert b.inspect()[0]=="guarded" and not (c.root/ASSET_DIR).exists()
    assert (b.backup/"original.sh").read_bytes()==BOOT
    code(c,"new");assert verify_seal(c.root,maps["new"],"8.0.44")
    assert all(not os.path.lexists(p/"down") for p in c.paths.values())
    send_synthetic(c,True)
    memory_recall(c)
    print("INTEGRATED_REAL_CHANNEL_LOCK_AND_INSTALL_PASS",flush=True)
def cancel(c):
    b=seed_boot(c)
    def ask(_):
        probe_channel(c);return "NO"
    result,screen=invoke(c,ask,vision_selected=True,worker=WORKER,fetch=lambda *_:(_ for _ in ()).throw(AssertionError("provision before confirmation")))
    assert result=="cancelled",(result,screen)
    assert "Cancelado" in screen and not c.calls and b.inspect()[0]=="legacy" and not b.backup.exists()
    code(c,"old");print("INTEGRATED_CANCEL_REAL_PREFLIGHT_PASS",flush=True)
def pause(c):
    (c.root/".luna_pausar_actualizaciones").touch()
    result,screen=invoke(c,lambda _:(_ for _ in ()).throw(AssertionError("prompted while paused")))
    assert result=="preflight_failed",(result,screen)
    assert (c.root/".luna_pausar_actualizaciones").is_file() and not c.calls
    code(c,"old");print("INTEGRATED_PAUSE_PRESERVED",flush=True)
def crash(c,stage):
    seed_boot(c)
    pid=os.fork()
    if pid==0:
        invoke(c,lambda _:"INSTALAR",checkpoint=lambda s:os._exit(79) if s==stage else None)
        os._exit(4)
    _,status=os.waitpid(pid,0)
    assert os.waitstatus_to_exitcode(status)==79,(stage,status)
    assert (c.root/JOURNAL).is_file() and (c.root/ORIGINAL).is_file()
def recover_direct(c):
    crash(c,"down:"+WATCHER)
    result,screen=invoke(c,lambda _:"RECUPERAR")
    assert result=="restored",(result,screen)
    code(c,"old");assert verify_seal(c.root,maps["old"],"8.0.43")
    assert all(not os.path.lexists(p/"down") for p in c.paths.values())
    print("INTEGRATED_RECOVER_ORIGINAL_JOURNAL_PASS",flush=True)
def recover_after_channel(c):
    crash(c,"ready:"+WATCHER)
    assert code_map(c.root)==maps["new"]
    # New actual Telegram process owns the lock but cannot consume a
    # message or reserve a cursor while either journal is present.
    assert not (c.root/"estado_entrega_telegram.json").exists()
    new_hash=maps["new"]["telegram_luna.py"]
    assert not any(e["event"]=="poll" and e.get("sha")==new_hash for e in c.records())
    boot_during_pending(c)
    # Reuse actual old channel with original motor functions except
    # absolute fixture service paths (no host runit services). Running
    # old recovery after process death is possible as OS releases flock.
    # It restores files and main services, but doesn't manage watcher.
    # Run in a separate process as in production.
    p=subprocess.run([sys.executable,"-I","-c","""
import sys,json,subprocess
from pathlib import Path
root=Path(sys.argv[1]);sys.path.insert(0,str(root))
import luna_canal_entrega as canal
import luna_actualizador_motor as motor
sv=sys.argv[2]; services=json.loads(sys.argv[3])
def service(op,n):
    return subprocess.run([sv,op,services[n]],capture_output=True,text=True,timeout=20)
motor.servicio=service
def no_install(*a):raise AssertionError("candidate publication not authorized")
def local_catalog(*a):return b'{"canal":"luna-termux-1","schema":1,"versiones":[]}'
result=canal.revisar(root,leer=local_catalog,instalar=no_install,avisar=lambda *_:True,recursos=lambda:(True,"fixture"))
print(result)
""",str(c.root),str(scope["scope"]["sv"]),json.dumps({n:str(p) for n,p in c.paths.items()})],
        capture_output=True,text=True,timeout=60)
    assert p.returncode==0 and p.stdout.strip()=="actual",(p.returncode,p.stdout,p.stderr)
    assert not (c.root/ORIGINAL).exists() and (c.root/JOURNAL).exists()
    assert code_map(c.root)==maps["old"]
    assert verify_seal(c.root,maps["old"],"8.0.43")
    # Manual journal still owns pauses. It must not be discarded simply
    # because the original channel already restored code.
    result,screen=invoke(c,lambda _:"RECUPERAR")
    assert result=="restored",(result,screen)
    code(c,"old")
    assert all(not os.path.lexists(p/"down") for p in c.paths.values())
    after=[x for x in c.records() if x["event"]=="start"]
    assert after[-1]["sha"]==scope["OLD"],after[-2:]
    assert not (c.root/"estado_entrega_telegram.json").exists()
    send_synthetic(c,False)
    print("INTEGRATED_RECOVER_AFTER_ORIGINAL_CHANNEL_RESTORE_PASS",flush=True)
def invalid_asset(c):
    b=seed_boot(c);target=c.root/ASSET_DIR;target.mkdir(mode=0o700)
    (target/"foreign").write_bytes(b"fixture unknown")
    result,screen=invoke(c,lambda _:(_ for _ in ()).throw(AssertionError("must fail preflight")),vision_selected=True,worker=WORKER)
    assert result=="preflight_failed",(result,screen)
    assert b.inspect()[0]=="legacy" and not b.backup.exists()
    assert (target/"foreign").read_bytes()==b"fixture unknown" and not c.calls
    code(c,"old");print("INTEGRATED_UNKNOWN_ASSET_PRESERVED",flush=True)
def racing_asset(c):
    b=seed_boot(c);target=c.root/ASSET_DIR
    def race(pin,dest):
        fetch_pinned(pin,dest)
        if pin==MODEL:
            target.mkdir(mode=0o700);(target/"foreign").write_bytes(b"late unknown")
    result,screen=invoke(c,lambda _:"INSTALAR",vision_selected=True,worker=WORKER,fetch=race)
    assert result=="restored",(result,screen)
    assert b.inspect()[0]=="legacy" and not b.backup.exists() and not c.calls
    assert (target/"foreign").read_bytes()==b"late unknown"
    code(c,"old");print("INTEGRATED_RACING_ASSET_REJECTED_BEFORE_CODE",flush=True)
def unknown_boot(c):
    b=seed_boot(c);(b.boot/"other").write_bytes(b"synthetic unknown")
    try:invoke(c,lambda _:(_ for _ in ()).throw(AssertionError("unexpected confirm")))
    except RuntimeError as err:assert "otros scripts" in str(err)
    else:raise AssertionError("unknown boot hook accepted")
    code(c,"old");assert not c.calls and not b.backup.exists()
    print("INTEGRATED_UNKNOWN_BOOT_REFUSES",flush=True)
# Additional actual downgrade/re-upgrade history test, without phone or bot.
import tempfile
with tempfile.TemporaryDirectory(prefix="history-overlap-",dir=lab) as d:
    p=Path(d)/"memoria_telegram.json"
    code_new=r"""
import sys,json
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from telegram_luna import MemoriaChat
import luna_historial_guard as guard
p=Path(sys.argv[2]);m=MemoriaChat(p)
if sys.argv[3]=="initial":
    for i in range(20):assert m.agregar(42,f"synthetic turn {i}",f"synthetic reply {i}")
else:
    assert m.agregar(42,"candidate resumed","reply")
    merged=json.loads(p.read_bytes())["42"]
    assert len(merged)==44 and merged[0]["content"]=="synthetic turn 0"
    assert [x["content"] for x in merged[-4:]]==["old build new turn","old reply","candidate resumed","reply"]
    guard.inspect(p)
"""
    code_old=r"""
import sys,json
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from telegram_luna import MemoriaChat
p=Path(sys.argv[2]);MemoriaChat(p).agregar(42,"old build new turn","old reply")
assert len(json.loads(p.read_bytes())["42"])==16
"""
    subprocess.run([sys.executable,"-I","-c",code_new,str(new),str(p),"initial"],check=True,timeout=15)
    reserve=p.with_name("memoria_telegram_reserva.json");before=reserve.read_bytes()
    subprocess.run([sys.executable,"-I","-c",code_old,str(old),str(p)],check=True,timeout=15)
    assert reserve.read_bytes()==before
    subprocess.run([sys.executable,"-I","-c",code_new,str(new),str(p),"resumed"],check=True,timeout=15)
    print("INTEGRATED_ACTUAL_43_ROLLING_WRITE_44_HISTORY_ROWS_PRESERVED",flush=True)
run("integrated-success",success)
run("integrated-cancel",cancel)
run("integrated-recover",recover_direct)
run("integrated-channel-recover",recover_after_channel)
print("INTEGRATED_4_CASES_REAL_RUNIT_HISTORY_NO_PHONE",flush=True)
