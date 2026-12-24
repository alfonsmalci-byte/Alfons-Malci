"""QA orchestration only. No runnable installer, no network by default.
Integrates the existing channel lock, exact code maps, original motor,
lifecycle hooks and private UI. Caller supplies fixture/verified adapter.
"""
from pathlib import Path
import os,json,hashlib,stat,re,shutil
from manual_gate_qa import channel_lock,gate_locked,regular,LOCK,RESOURCE_SHA
from manual_lifecycle_qa import Lifecycle,JOURNAL,ORIGINAL,NAMES,MAINS,MOTOR_SHA,CANAL_SHA
from manual_installer_ui_861_qa import run as ui
from boot_guard_install_qa import BootProtection
from provision_parent_guard_qa import PINNED,TARGET as ASSET_DIR,verify_directory,provision as provision_assets
EXPECTED="9807c3f449c3e223a975ec4b0d167c465864cdaf952ee42bdfd76bff00018b10"
TARGET="8.0.44"

def code_map(root):
    root=Path(root)
    out={}
    for path in sorted([*root.glob("*.py"),*root.glob("*.sh")]):
        if path.name.startswith("."):continue
        out[path.name]=hashlib.sha256(regular(path,2*1024*1024)).hexdigest()
    return out

def verify_seal(root,expected,version):
    return verify_tree(root/".luna_last_good",expected,version)
def verify_tree(base,expected=None,version=None):
    if base.is_symlink() or not base.is_dir():return False
    st=base.lstat()
    if st.st_uid!=os.getuid() or st.st_mode&0o022:return False
    manifest=json.loads(regular(base/"manifest.json",256*1024))
    if not isinstance(manifest,dict):return False
    files=manifest.get("files")
    if not isinstance(files,dict) or not files or len(files)>500:return False
    if not all(re.fullmatch(r"[A-Za-z0-9_]+\.(?:py|sh)",n) and isinstance(v,str) and re.fullmatch(r"[0-9a-f]{64}",v) for n,v in files.items()):return False
    if expected is not None and files!=expected:return False
    if version is not None and manifest.get("version")!=version:return False
    if set(os.listdir(base))!=set(files)|{"manifest.json"}:return False
    return code_map(base)==files
def verify_optional_previous(root):
    p=root/".luna_last_good.previous"
    return not os.path.lexists(p) or verify_tree(p)
def verify_exact_assets(root):
    p=root/ASSET_DIR
    return verify_directory(p) and set(os.listdir(p))==set(PINNED)
def accept_provision(result,selected,verify):
    if selected:
        if result not in ("prepared_verified","already_verified") or verify() is not True:
            raise RuntimeError("visión seleccionada no verificada; activos conservados")
    elif result!="not_requested":
        raise RuntimeError("provisión inesperada sin selección explícita")


def verify_recovery(root,lifecycle,old,new):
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
        active=root/n
        if os.path.lexists(active):
            # Never restore over unrelated content or copy a special file.
            digest=hashlib.sha256(regular(active,2*1024*1024)).hexdigest()
            if digest not in (old.get(n),new.get(n)):raise RuntimeError("archivo cambiado fuera de transacción")
        elif n in old and n in new:
            raise RuntimeError("archivo original faltante")
    if not verify_seal(backup,old,"8.0.43") or not verify_optional_previous(backup):
        raise RuntimeError("sello de respaldo original no comprobable")
    # Original motor may have moved either active seal to backup during
    # replacement; absence is acceptable, an unexpected tree isn't.
    for name in (".luna_last_good",".luna_last_good.previous"):
        p=root/name
        if os.path.lexists(p) and not verify_tree(p):raise RuntimeError("sello actual no comprobable")

def integrated(root,home,motor,resources,package,old,new,supervisor,*,boot_original,vision_selected=False,worker=None,fetch=None,ask=input,screen=None,checkpoint=lambda _:None):
    """The original channel lock is held from initial check through final
    inspection, including explicit confirmation. No auto-channel action.
    The immutable code manifest is a caller pin, not a local seal alone.
    Asset provision is optional and must be called only after confirmation
    and before any code mutation; failure aborts installation.
    """
    if type(vision_selected) is not bool:raise RuntimeError("selección de visión no comprobable")
    boot=BootProtection(home,boot_original)
    with channel_lock(root) as root:
        # Check bounded regular files before Lifecycle parses the package.
        for name,pin in (("luna_actualizador_motor.py",MOTOR_SHA),("luna_canal_entrega.py",CANAL_SHA),("luna_recursos.py",RESOURCE_SHA)):
            if hashlib.sha256(regular(root/name,2*1024*1024)).hexdigest()!=pin:raise RuntimeError("revisión protegida no coincide")
        if hashlib.sha256(package.encode()).hexdigest()!=EXPECTED:raise RuntimeError("delta no coincide")
        lifecycle=Lifecycle(motor,root,package,supervisor,checkpoint)
        original_states=None
        boot_initial=boot.inspect()
        boot_changed=False
        def state():
            nonlocal original_states
            if os.path.lexists(root/JOURNAL):return "pending"
            if os.path.lexists(root/ORIGINAL):return "unknown"
            try:
                current=code_map(root)
                phase="old" if current==old else "new" if current==new else "unknown"
                if phase=="unknown" or not verify_seal(root,old if phase=="old" else new,"8.0.43" if phase=="old" else TARGET) or not verify_optional_previous(root):return "unknown"
                b=boot.inspect()
                if phase=="new" and b[0] not in ("guarded","absent"):return "unknown"
                if phase=="new" and vision_selected and not verify_exact_assets(root):return "unknown"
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
            if state()!="old" or boot.inspect()!=boot_initial:raise RuntimeError("estado inicial no coincide")
            if vision_selected and not verify_exact_assets(root) and shutil.disk_usage(root).free<300*1024*1024:
                raise RuntimeError("espacio insuficiente para activos y respaldo")
            if vision_selected and os.path.lexists(root/ASSET_DIR) and not verify_exact_assets(root):
                raise RuntimeError("activos ajenos o incompletos conservados")
            motor.aplicar(root,package,TARGET,verificar=True)
            return state()=="old"
        def install():
            gate()
            if state()!="old":raise RuntimeError("Luna cambió antes de instalar")
            if boot.inspect()!=boot_initial:raise RuntimeError("arranque cambió antes de instalar")
            result=(provision_assets(root,worker,**({"fetch":fetch} if fetch is not None else {})) if vision_selected else "not_requested")
            accept_provision(result,vision_selected,lambda:verify_exact_assets(root))
            gate()
            if state()!="old" or boot.inspect()!=boot_initial:raise RuntimeError("Luna cambió durante provisión")
            nonlocal boot_changed
            b=boot.protect(boot_initial,confirmed=True)
            boot_changed=(boot_initial[0]=="legacy" and b=="guarded")
            if boot.inspect()[0] not in ("guarded","absent"):raise RuntimeError("arranque no protegido")
            gate()
            return lifecycle.apply(TARGET)
        def recover():
            nonlocal original_states
            gate(recover=True)
            lifecycle.load()
            original_states=lifecycle.j["services"]
            if boot.inspect()[0] not in ("guarded","absent"):raise RuntimeError("arranque pendiente no protegido")
            verify_recovery(root,lifecycle,old,new)
            return lifecycle.recover()
        detail=("Se comprobarán activos locales de visión (descarga pública de unos 69 MB si faltan; no confirma inferencia)." if vision_selected else "No se descargarán activos nuevos de visión.")
        if boot_initial[0]=="legacy":
            detail+=" Se conservará una copia del script de arranque existente y se protegerá la pausa durante futuras recuperaciones."
        result=ui(home,state,preflight,install,recover,ask=ask,screen=screen,confirmation_note=detail)
        if boot_changed and result!="installed":
            print("La guarda de arranque quedó protegida con copia original; el código no se confirma instalado.",file=screen or __import__("sys").stdout,flush=True)
        return result
