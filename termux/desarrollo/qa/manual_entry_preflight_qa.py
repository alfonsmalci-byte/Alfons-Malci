"""Read-only entry gate for the existing Termux Luna, QA only.

No installation, no service start/stop, no download, no secret output.
The future self-contained installer must repeat this gate under the
original channel lock, then call the tested integrated lifecycle.
"""
from __future__ import annotations
import contextlib, fcntl, hashlib, json, os, stat, sys, types
from dataclasses import dataclass
from pathlib import Path
from manual_gate_qa import regular, LOCK, RESOURCE_SHA, gate_locked
from manual_lifecycle_qa import JOURNAL, ORIGINAL, MOTOR_SHA, CANAL_SHA, Lifecycle, NAMES, MAINS
from manual_integrated_941_qa import code_map, verify_seal, verify_optional_previous, verify_recovery, EXPECTED
from boot_guard_install_qa import BootProtection
from runit_identity_strict_qa import RunitAdapter, consumer_lock
from run_script_env_gate_qa import validate_dir

MAP_SHA = "a1abeac135fd5e325c5782e1a7ec03c59680447de1f241b8c8e1b0aa5b40f0a2"
BASE = Path("/data/data/com.termux/files")

@dataclass(frozen=True)
class Layout:
    home: Path
    prefix: Path
    root: Path
    services: Path
    python: Path
    sv: Path
    runsv: Path
    state: Path

def safe_dir(path):
    path = Path(path)
    s = path.lstat()
    if not stat.S_ISDIR(s.st_mode) or s.st_uid != os.getuid() or s.st_mode & 0o022:
        raise RuntimeError("directorio no comprobable")
    return path

def owned_executable(path, bin_dir):
    path, bin_dir = Path(path), Path(bin_dir)
    target = path.resolve(strict=True)
    s = target.lstat()
    if target.parent != bin_dir.resolve(strict=True) or not stat.S_ISREG(s.st_mode) or s.st_uid != os.getuid() or s.st_mode & 0o022 or not s.st_mode & stat.S_IXUSR:
        raise RuntimeError("ejecutable no comprobable")
    return target

def layout(home, prefix, *, executable):
    """Explicit paths for isolated tests; production has no path override."""
    home, prefix = Path(home), Path(prefix)
    for path in (home, prefix, home/"luna", prefix/"bin", prefix/"var", prefix/"var/service"):
        safe_dir(path)
    if home.parent != prefix.parent or home.name != "home" or prefix.name != "usr":
        raise RuntimeError("ubicación de Termux no reconocida")
    for path in (home, prefix):
        if path.resolve(strict=True) != path:
            raise RuntimeError("ruta base no canónica")
    b = prefix/"bin"
    py = owned_executable(b/"python", b)
    if Path(executable).resolve(strict=True) != py:
        raise RuntimeError("Python actual no coincide")
    for name in ("sv", "runsv"):
        if (b/name).is_symlink():
            raise RuntimeError("supervisor simbólico no comprobado")
    state = home/".config/luna/estado_keys.json"
    for path in (state.parent.parent, state.parent):
        if os.path.lexists(path):
            safe_dir(path)
    if os.path.lexists(state):
        s = state.lstat()
        if not stat.S_ISREG(s.st_mode) or s.st_uid != os.getuid() or s.st_mode & 0o077:
            raise RuntimeError("estado privado no comprobable")
    return Layout(home, prefix, home/"luna", prefix/"var/service", py,
                  owned_executable(b/"sv", b), owned_executable(b/"runsv", b), state)

def termux_layout():
    if os.getuid() < 10000 or not sys.flags.isolated:
        raise RuntimeError("requiere UID de aplicación e intérprete aislado")
    home, prefix = BASE/"home", BASE/"usr"
    if os.environ.get("HOME") != str(home) or os.environ.get("PREFIX") != str(prefix):
        raise RuntimeError("entorno Termux no reconocido")
    return layout(home.resolve(strict=True), prefix.resolve(strict=True), executable=sys.executable)

def verified_module(root, name, pin):
    # Load only the pinned bytes, never imports via Luna's writable tree
    # or its bytecode cache. Both modules have stdlib-only top-level imports.
    b = regular(root/(name+".py"), 2*1024*1024)
    if hashlib.sha256(b).hexdigest() != pin:
        raise RuntimeError("módulo protegido no coincide")
    m = types.ModuleType(name)
    m.__file__ = str(root/(name+".py"))
    exec(compile(b, m.__file__, "exec"), m.__dict__)
    return m

def maps_from_bytes(b):
    if hashlib.sha256(b).hexdigest() != MAP_SHA:
        raise RuntimeError("mapa no coincide")
    obj = json.loads(b)
    if set(obj) != {"old", "new"} or len(obj["old"]) != 112 or len(obj["new"]) != 185:
        raise RuntimeError("mapa no reconocido")
    return obj

@contextlib.contextmanager
def existing_lock(root):
    # O_RDONLY and no O_CREAT: this audit never creates a lock or alters
    # the existing one. Actual installer will take the original lock again.
    p = root/LOCK
    fd = os.open(p, os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        s = os.fstat(fd)
        if not stat.S_ISREG(s.st_mode) or s.st_uid != os.getuid() or s.st_mode & 0o022 or s.st_nlink != 1:
            raise RuntimeError("bloqueo del canal no comprobado")
        fcntl.flock(fd, fcntl.LOCK_EX|fcntl.LOCK_NB)
        current = p.lstat()
        if (current.st_dev,current.st_ino) != (s.st_dev,s.st_ino):
            raise RuntimeError("bloqueo sustituido")
        yield
        current = p.lstat()
        if (current.st_dev,current.st_ino) != (s.st_dev,s.st_ino):
            raise RuntimeError("bloqueo cambió")
    finally:
        os.close(fd)

def adapter_for(l):
    def check_run(path, name):
        # Every supervisor invocation revalidates the existing shell grammar.
        return validate_dir(path, name, l.root, l.prefix, l.python, runsv=l.runsv)
    return RunitAdapter(l.root, l.services, l.prefix/"var", l.sv, l.runsv,
                        l.python, l.state, run_validator=check_run)

def validate_maintenance_lock(root):
    # The original motor opens this file using ordinary open("a+").
    # Refuse aliases/special files before entering that unchanged motor.
    p=root/".luna_automejora.lock"
    if os.path.lexists(p):
        s=p.lstat()
        if not stat.S_ISREG(s.st_mode) or s.st_uid!=os.getuid() or s.st_mode&0o022 or s.st_nlink!=1:
            raise RuntimeError("bloqueo de mantenimiento no comprobado")

def checked_code(root):
    for p in [*root.glob("*.py"),*root.glob("*.sh")]:
        if not p.name.startswith(".") and p.lstat().st_nlink != 1:
            raise RuntimeError("archivo de código enlazado")
    return code_map(root)

def verify_mixed_map(root,old,new):
    # The validated original journal only names the delta. Do not start
    # either version over altered unchanged files or extra executable code.
    current=checked_code(root)
    if not set(old) <= set(current) <= (set(old)|set(new)):
        raise RuntimeError("archivos fuera de transacción")
    if any(v not in (old.get(n),new.get(n)) for n,v in current.items()):
        raise RuntimeError("código fuera de transacción")
    return current

def inspect_locked(l, package, maps, boot_original, *, adapter_factory=adapter_for,
                   resources_factory=None):
    """Caller holds existing lock; test adapters never authorize a release."""
    root = safe_dir(l.root)
    validate_maintenance_lock(root)
    for name in ("luna_actualizador_motor.py","luna_canal_entrega.py","luna_recursos.py"):
        if (root/name).lstat().st_nlink != 1:
            raise RuntimeError("archivo protegido enlazado")
    motor = verified_module(root, "luna_actualizador_motor", MOTOR_SHA)
    if hashlib.sha256(regular(root/"luna_canal_entrega.py",2*1024*1024)).hexdigest() != CANAL_SHA:
        raise RuntimeError("canal no coincide")
    resources = verified_module(root, "luna_recursos", RESOURCE_SHA)
    if resources_factory is not None:
        resources = resources_factory()
    if hashlib.sha256(package.encode("utf-8")).hexdigest() != EXPECTED:
        raise RuntimeError("delta no coincide")
    boot = BootProtection(l.home,boot_original)
    boot_phase = boot.inspect()[0]
    supervisor = adapter_factory(l)
    old,new = maps["old"],maps["new"]
    if os.path.lexists(root/JOURNAL):
        gate_locked(root,package,EXPECTED,resources,recover=True)
        if boot_phase not in ("guarded","absent"):
            raise RuntimeError("arranque pendiente no protegido")
        lifecycle=Lifecycle(motor,root,package,supervisor)
        lifecycle.load()
        verify_recovery(root,lifecycle,old,new)
        verify_mixed_map(root,old,new)
        # Without original journal, full exact code and seal must match.
        if not os.path.lexists(root/ORIGINAL):
            current=checked_code(root)
            if not ((current==old and verify_seal(root,old,"8.0.43")) or
                    (current==new and verify_seal(root,new,"8.0.44"))):
                raise RuntimeError("estado pendiente no comprobado")
            if not verify_optional_previous(root):
                raise RuntimeError("sello previo no comprobado")
        return "RECUPERACION_COMPROBABLE"
    if os.path.lexists(root/ORIGINAL):
        raise RuntimeError("diario ajeno a recuperación manual")
    # Reject aliases/special files before any fresh transaction.
    current=checked_code(root)
    phase="old" if current==old else "new" if current==new else None
    if phase is None or not verify_seal(root,old if phase=="old" else new,
                                      "8.0.43" if phase=="old" else "8.0.44") or not verify_optional_previous(root):
        raise RuntimeError("código o sello no coincide")
    if phase=="new" and boot_phase not in ("guarded","absent"):
        raise RuntimeError("arranque no protegido")
    states={n:supervisor.observe(n) for n in NAMES}
    if any(states[n]["state"]!="running" or states[n]["marker"] for n in MAINS):
        raise RuntimeError("servicio principal parado")
    if states["luna-keys"]["state"]=="running":
        if states["luna-keys"]["marker"] or not os.path.lexists(l.state):
            raise RuntimeError("vigilante no comprobado")
    if not consumer_lock(root/".luna_telegram.lock",states["luna-telegram"]["pid"]):
        raise RuntimeError("consumidor no comprobado")
    if phase=="old":
        gate_locked(root,package,EXPECTED,resources)
    return "BASE_43_COMPROBADA" if phase=="old" else "CANDIDATO_COMPROBADO"

def preflight(l,package,maps_bytes,boot_original):
    """Read-only check. No operation can be selected by this entry point."""
    maps=maps_from_bytes(maps_bytes)
    with existing_lock(l.root):
        return inspect_locked(l,package,maps,boot_original)
