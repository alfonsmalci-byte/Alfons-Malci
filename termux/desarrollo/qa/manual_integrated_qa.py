"""QA orchestration only. No runnable installer, no network by default.
Integrates the existing channel lock, exact code maps, original motor,
lifecycle hooks and private UI. Caller supplies fixture/verified adapter.
"""
from pathlib import Path
import os,json,hashlib,stat,re
from manual_gate_qa import channel_lock,gate_locked,regular,LOCK,RESOURCE_SHA
from manual_lifecycle_qa import Lifecycle,JOURNAL,ORIGINAL,NAMES,MAINS,MOTOR_SHA,CANAL_SHA
from manual_installer_ui_qa import run as ui
EXPECTED="60dd9f34f0e99669ec5776c57526d5d51ab01358fa948362308b3b1f5f62b1b1"
TARGET="8.0.44"

def code_map(root):
    root=Path(root)
    out={}
    for path in sorted([*root.glob("*.py"),*root.glob("*.sh")]):
        if path.name.startswith("."):continue
        out[path.name]=hashlib.sha256(regular(path,2*1024*1024)).hexdigest()
    return out

def verify_seal(root,expected,version):
    base=root/".luna_last_good"
    if base.is_symlink() or not base.is_dir():return False
    manifest=json.loads(regular(base/"manifest.json",256*1024))
    if not isinstance(manifest,dict) or manifest.get("version")!=version or manifest.get("files")!=expected:return False
    return code_map(base)==expected

def verify_recovery(root,lifecycle,old):
    # The original channel may have already restored the code after the
    # caller died. If its journal still exists, verify that it is the
    # transaction for this exact delta and that the preserved old code
    # required for rollback is intact. Do not repair unknown journals.
    path=root/ORIGINAL
    if not os.path.lexists(path):return
    j=json.loads(regular(path,128*1024))
    if not isinstance(j,dict) or set(j)!={"backup","archivos","objetivo"} or j["objetivo"]!=TARGET:
        raise RuntimeError("diario original distinto")
    names=j["archivos"]
    if not isinstance(names,list) or len(names)!=len(lifecycle.desc) or set(names)!=set(lifecycle.desc):
        raise RuntimeError("diario original no coincide con delta")
    backup=Path(j["backup"])
    if backup.is_symlink() or not backup.is_dir() or backup.parent!=Path.home().resolve() or not backup.name.startswith("luna-respaldo-auto-"):
        raise RuntimeError("copia original no comprobable")
    s=backup.stat()
    if s.st_uid!=os.getuid() or s.st_mode&0o077:raise RuntimeError("copia original no privada")
    for n in names:
        p=backup/n
        if n in old:
            if hashlib.sha256(regular(p,2*1024*1024)).hexdigest()!=old[n]:raise RuntimeError("copia original no coincide")
        elif os.path.lexists(p):
            raise RuntimeError("archivo nuevo inesperado en copia")

def integrated(root,home,motor,resources,package,old,new,supervisor,*,ask=input,screen=None,checkpoint=lambda _:None,provision=lambda:None):
    """The original channel lock is held from initial check through final
    inspection, including explicit confirmation. No auto-channel action.
    The immutable code manifest is a caller pin, not a local seal alone.
    Asset provision is optional and must be called only after confirmation
    and before any code mutation; failure aborts installation.
    """
    with channel_lock(root) as root:
        # Check bounded regular files before Lifecycle parses the package.
        for name,pin in (("luna_actualizador_motor.py",MOTOR_SHA),("luna_canal_entrega.py",CANAL_SHA),("luna_recursos.py",RESOURCE_SHA)):
            if hashlib.sha256(regular(root/name,2*1024*1024)).hexdigest()!=pin:raise RuntimeError("revisión protegida no coincide")
        if hashlib.sha256(package.encode()).hexdigest()!=EXPECTED:raise RuntimeError("delta no coincide")
        lifecycle=Lifecycle(motor,root,package,supervisor,checkpoint)
        original_states=None
        def state():
            nonlocal original_states
            if os.path.lexists(root/JOURNAL):return "pending"
            if os.path.lexists(root/ORIGINAL):return "unknown"
            try:
                current=code_map(root)
                phase="old" if current==old else "new" if current==new else "unknown"
                if phase=="unknown" or not verify_seal(root,old if phase=="old" else new,"8.0.43" if phase=="old" else TARGET):return "unknown"
                got={n:supervisor.observe(n) for n in NAMES}
                if any(got[n]["state"]!="running" or got[n]["marker"] for n in MAINS):return "unknown"
                if got["luna-keys"]["state"]=="running" and got["luna-keys"]["marker"]:return "unknown"
                wanted=original_states
                if wanted is not None:
                    for n,v in got.items():
                        if (v["state"],v["marker"],v["run_hash"])!=(wanted[n]["state"],wanted[n]["marker"],wanted[n]["run_hash"]):return "unknown"
                elif phase=="old":
                    original_states=got
                # A clean already-new entry is not called newly installed.
                # Lifecycle verifies each own readiness before removing
                # holds. If a normal final callback failed, UI reports so.
                return phase
            except (OSError,ValueError,RuntimeError,KeyError,TypeError):
                return "unknown"
        def gate(recover=False):
            return gate_locked(root,package,EXPECTED,resources,recover=recover)
        def preflight():
            gate()
            if state()!="old":raise RuntimeError("estado inicial no coincide")
            motor.aplicar(root,package,TARGET,verificar=True)
            return state()=="old"
        def install():
            gate()
            if state()!="old":raise RuntimeError("Luna cambió antes de instalar")
            provision()
            gate()
            if state()!="old":raise RuntimeError("Luna cambió durante provisión")
            return lifecycle.apply(TARGET)
        def recover():
            nonlocal original_states
            gate(recover=True)
            lifecycle.load()
            original_states=lifecycle.j["services"]
            verify_recovery(root,lifecycle,old)
            return lifecycle.recover()
        return ui(home,state,preflight,install,recover,ask=ask,screen=screen)
