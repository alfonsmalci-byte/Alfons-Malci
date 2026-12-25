"""QA-only one-file entry candidate. No release, no user installation.

Generate from the exact externally pinned 1127 read-only bundle. An
independently communicated outer SHA and a private copy are mandatory
before executing the resulting Python file. Embedded integrity checks
are not a replacement for that outer trust decision.
"""
import base64, hashlib, io, os, stat, sys, zipfile
from pathlib import Path

EXPECTED={
"manual_entry_preflight_qa.py":"677a580b6574b952249c3b5b932d0cfaaeff60b8d1f8404a4fa44a6038800751",
"manual_entry_runner_qa.py":"f8fe7fbecf3059f7f84d0450cf37351dc5eee9d25681c544df781f73703857b4",
"manual_integrated_941_qa.py":"1069ea7c001279552fd8a2dd8ffecf40875d22e0cd4a810a9dae46149366578b",
"manual_gate_qa.py":"9cdb4c1124eb9930336450d3edf899a2188dff8f3e76d5e246d407b5ab70717b",
"manual_lifecycle_qa.py":"347beff76a92d51391e1f14ff4d170d695b0c16dc89216c04872351cd09b35ce",
"manual_installer_ui_861_qa.py":"8a757f5b85d080f91ef69273ce69726bfb9eaf15402aa10748e7c70226713641",
"boot_guard_install_qa.py":"d7246268839599e5f72c967525bd9ec35374101f73914f436ff8c04e10ce1fad",
"boot_hold_guard_qa.py":"96380634b297190783f1e35542d9c5dac2398af25b126b94a8efa1611c2bb879",
"provision_parent_guard_qa.py":"826cce64d25cd2db5bf2d25c9ea6d89d7674d95ea46743090cc5877648bc7ed8",
"runit_identity_qa.py":"e84df5eca7c1331f5dd577f3a9f59ba966f73a4348cee8f017605fef56da570e",
"runit_identity_strict_qa.py":"65e952606fe555630ad6e9d114c786d2f72ba7f891bf36de1cbd43246d1b807b",
"run_script_env_gate_qa.py":"de9813fd6881e89b07d90e362c7bc6c9c54b228782b44eefd6d4cee2253fc5d9",
"manual_1126_installed_maps.json":"9eb9f40938e58af23d886e65295fec58f9aec5dace31d7c37abf2e27539d1662",
"old_boot_qa.sh":"e090c492ad4f80113a18d70bb0b52e5d02f712adc2fb8ea63239d95971298611",
"delta.literal":"c4ee674b3a0021d6dc1889cc244f185199d36c7f2b86ae925840345f3566e5fe",
}

TEMPLATE = r'''
"""Luna manual, candidato QA no distribuido. Ejecutar solo con SHA externa verificada."""
import base64, hashlib, importlib.abc, importlib.util, io, os, re, stat, sys, zipfile
from pathlib import Path
PINS = __PINS__
PAYLOAD_SHA = __PAYLOAD_SHA__
PAYLOAD = __PAYLOAD__

def verified_payload():
    raw = base64.b64decode(PAYLOAD, validate=True)
    if not 1 <= len(raw) <= 2*1024*1024 or hashlib.sha256(raw).hexdigest()!=PAYLOAD_SHA:
        raise RuntimeError("paquete incorrecto")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        entries=z.infolist()
        names=[i.filename for i in entries]
        if len(names)!=len(set(names)) or set(names)!=set(PINS):
            raise RuntimeError("contenido no reconocido")
        if any(i.file_size>2*1024*1024 or i.is_dir() or i.flag_bits&1 for i in entries) or sum(i.file_size for i in entries)>3*1024*1024:
            raise RuntimeError("tamaño no reconocido")
        data={n:z.read(n) for n in PINS}
        if any(hashlib.sha256(data[n]).hexdigest()!=h for n,h in PINS.items()):
            raise RuntimeError("huellas incorrectas")
        return data

class VerifiedModules(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    """Import only pinned in-memory bytes; do not reopen shared storage."""
    def __init__(self,data):
        self.sources={n[:-3]:b for n,b in data.items() if n.endswith(".py") and n!="__main__.py"}
        if any(not re.fullmatch(r"[a-zA-Z_]\w*",n) or n in sys.modules for n in self.sources):
            raise RuntimeError("módulo preexistente o desconocido")
    def find_spec(self,fullname,path=None,target=None):
        if fullname in self.sources:
            return importlib.util.spec_from_loader(fullname,self)
    def create_module(self,spec):
        return None
    def exec_module(self,mod):
        n=mod.__name__
        mod.__file__="<luna-verificado>/"+n+".py"
        exec(compile(self.sources[n],mod.__file__,"exec"),mod.__dict__)

def main():
    if not sys.flags.isolated or len(sys.argv)!=2 or sys.argv[1] not in ("--verificar-paquete","--check","--abrir"):
        print("QA: opción no reconocida. No se instaló nada.",flush=True)
        return 2
    mode=sys.argv[1]
    try:
        data=verified_payload()
        if mode=="--verificar-paquete":
            print("LUNA_QA_PAQUETE_INTEGRO_SIN_INSTALAR",flush=True)
            return 0
        # The imported modules are exclusively from the verified snapshot.
        finder=VerifiedModules(data)
        sys.meta_path.insert(0,finder)
        from manual_entry_preflight_qa import termux_layout,preflight
        l=termux_layout() # Reject host, staged prefix, unknown owner/runtime.
        package=data["delta.literal"].decode("utf-8")
        maps=data["manual_1126_installed_maps.json"]
        boot=data["old_boot_qa.sh"]
        if mode=="--check":
            print(preflight(l,package,maps,boot),flush=True)
            print("QA: ninguna instalación iniciada.",flush=True)
            return 0
        path=Path(os.path.abspath(sys.argv[0]))
        if path.resolve(strict=True)!=path or not path.is_relative_to(l.home):
            raise RuntimeError("copia fuera del HOME privado")
        st=path.lstat()
        if not stat.S_ISREG(st.st_mode) or st.st_uid!=os.getuid() or st.st_nlink!=1 or st.st_mode&0o077:
            raise RuntimeError("copia no privada")
        for parent in path.parents:
            if not parent.is_relative_to(l.home):break
            st=parent.lstat()
            if not stat.S_ISDIR(st.st_mode) or st.st_uid!=os.getuid() or st.st_mode&0o022:
                raise RuntimeError("directorio no privado")
        if not sys.stdin.isatty() or not sys.stdout.isatty():
            raise RuntimeError("se requiere terminal interactiva")
        # No unattended action: existing runner asks INSTALAR or RECUPERAR
        # based on inspected state, and rechecks under the actual lock.
        from manual_entry_runner_qa import run_checked
        result=run_checked(l,package,maps,boot)
        return 0 if result in ("installed","restored","cancelled","cancelled_recovery","already_installed") else 1
    except (OSError,ValueError,RuntimeError,KeyError,TypeError,ImportError,zipfile.BadZipFile):
        print("QA: comprobación no superada. Revisa el estado antes de reintentar.",flush=True)
        return 1
if __name__=="__main__": raise SystemExit(main())
'''

def build(bundle,expected_sha,dest):
    bundle=Path(bundle);dest=Path(dest)
    if not isinstance(expected_sha,str) or len(expected_sha)!=64:
        raise RuntimeError("missing external pin")
    fd=os.open(bundle,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as f:
        st=os.fstat(f.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1 or not 1<=st.st_size<=2*1024*1024:
            raise RuntimeError("bad bundle")
        raw=f.read(st.st_size+1)
        if len(raw)!=st.st_size or hashlib.sha256(raw).hexdigest()!=expected_sha:
            raise RuntimeError("bundle pin mismatch")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        entries=z.infolist()
        if len(entries)!=len({i.filename for i in entries}) or any(i.file_size>2*1024*1024 or i.is_dir() or i.flag_bits&1 for i in entries) or sum(i.file_size for i in entries)>3*1024*1024:
            raise RuntimeError("bad members")
        pins={i.filename:hashlib.sha256(z.read(i)).hexdigest() for i in entries}
    if set(pins)!=set(EXPECTED)|{"__main__.py"} or any(pins[n]!=h for n,h in EXPECTED.items()):
        raise RuntimeError("not exact 1127 entry")
    # Keep one immutable byte string for the embedded snapshot.
    script=TEMPLATE.replace("__PINS__",repr(dict(sorted(pins.items())))).replace("__PAYLOAD_SHA__",repr(expected_sha)).replace("__PAYLOAD__",repr(base64.b64encode(raw).decode("ascii")))
    compile(script,"<manual-1127-qa>","exec")
    fd=os.open(dest,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,"wb") as f:
        f.write(script.encode());f.flush();os.fsync(f.fileno())
    return hashlib.sha256(script.encode()).hexdigest()

if __name__=="__main__":
    if len(sys.argv)!=4:raise SystemExit(2)
    print(build(sys.argv[1],sys.argv[2],sys.argv[3]))
