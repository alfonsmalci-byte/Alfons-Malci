"""Reproducible one-file *read-only* preflight QA bundle, not an installer.
Build only from exact reconstructed/verified public inputs. The future
release needs a distinct external integrity pin and owner confirmation.
No live Termux access or release publication in this script.
"""
from pathlib import Path
import hashlib,sys,stat,zipfile

PINS={
"manual_entry_preflight_qa.py":"3e6b50ef565d51657b79b87909e3b9492832aade7d91afb4c1a472e5afb7058c",
"manual_entry_runner_qa.py":"f8fe7fbecf3059f7f84d0450cf37351dc5eee9d25681c544df781f73703857b4",
"manual_integrated_941_qa.py":"6547e8658eb561a069f11c918cba4348c8f84d013ba8d9152850deeb843814ed",
"manual_gate_qa.py":"9cdb4c1124eb9930336450d3edf899a2188dff8f3e76d5e246d407b5ab70717b",
"manual_lifecycle_qa.py":"347beff76a92d51391e1f14ff4d170d695b0c16dc89216c04872351cd09b35ce",
"manual_installer_ui_861_qa.py":"8a757f5b85d080f91ef69273ce69726bfb9eaf15402aa10748e7c70226713641",
"boot_guard_install_qa.py":"d7246268839599e5f72c967525bd9ec35374101f73914f436ff8c04e10ce1fad",
"boot_hold_guard_qa.py":"96380634b297190783f1e35542d9c5dac2398af25b126b94a8efa1611c2bb879",
"provision_parent_guard_qa.py":"826cce64d25cd2db5bf2d25c9ea6d89d7674d95ea46743090cc5877648bc7ed8",
"runit_identity_qa.py":"e84df5eca7c1331f5dd577f3a9f59ba966f73a4348cee8f017605fef56da570e",
"runit_identity_strict_qa.py":"65e952606fe555630ad6e9d114c786d2f72ba7f891bf36de1cbd43246d1b807b",
"run_script_env_gate_qa.py":"de9813fd6881e89b07d90e362c7bc6c9c54b228782b44eefd6d4cee2253fc5d9",
"manual_1126_installed_maps.json":"a1abeac135fd5e325c5782e1a7ec03c59680447de1f241b8c8e1b0aa5b40f0a2",
"old_boot_qa.sh":"e090c492ad4f80113a18d70bb0b52e5d02f712adc2fb8ea63239d95971298611",
"delta.literal":"9710a17a307e6d10c69e8c251ae78d571f28ac9f6f3730a5cbcb384686ec2a7a",
}
BOOTSTRAP=r'''
"""QA ONLY, no INSTALL or RECOVER entry. External SHA required for authenticity."""
import hashlib,os,stat,sys,zipfile
from pathlib import Path
PINS=__PINS__
def main():
    if not sys.flags.isolated or len(sys.argv)!=2 or sys.argv[1] not in ("--verificar-paquete","--check"):
        print("QA: solo comprobación; no hay instalación.",flush=True)
        return 2
    path=Path(sys.argv[0])
    try:
        # The external, independently delivered SHA authorizes the bytes
        # BEFORE Python starts. These internal pins detect corruption only.
        fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
        with os.fdopen(fd,"rb") as f:
            s=os.fstat(f.fileno())
            if not stat.S_ISREG(s.st_mode) or s.st_nlink!=1 or not 1<=s.st_size<=2*1024*1024:
                raise RuntimeError("paquete inesperado")
            with zipfile.ZipFile(f) as z:
                info=z.infolist()
                names=[i.filename for i in info]
                if len(names)!=len(set(names)) or set(names)!=set(PINS)|{"__main__.py"}:
                    raise RuntimeError("contenido no reconocido")
                if any(i.file_size>2*1024*1024 or i.is_dir() or i.flag_bits&1 for i in info) or sum(i.file_size for i in info)>3*1024*1024:
                    raise RuntimeError("tamaño no reconocido")
                data={n:z.read(n) for n in PINS}
                if any(hashlib.sha256(data[n]).hexdigest()!=pin for n,pin in PINS.items()):
                    raise RuntimeError("huellas no coinciden")
            after=os.fstat(f.fileno())
            if (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns)!=(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns):
                raise RuntimeError("paquete cambió")
        if sys.argv[1]=="--verificar-paquete":
            print("LUNA_QA_PAQUETE_INTEGRO_SIN_INSTALAR",flush=True)
            return 0
        # Read-only native check. Do not expose paths/keys or failure content.
        from manual_entry_preflight_qa import termux_layout,preflight
        print(preflight(termux_layout(),data["delta.literal"].decode("utf-8"),
                        data["manual_1126_installed_maps.json"],data["old_boot_qa.sh"]),flush=True)
        print("QA: ninguna instalación iniciada.",flush=True)
        return 0
    except (OSError,ValueError,RuntimeError,KeyError,TypeError,zipfile.BadZipFile):
        print("QA: comprobación no superada. No se instaló nada.",flush=True)
        return 1
if __name__=="__main__":raise SystemExit(main())
'''

def build(root,dest):
    root=Path(root);dest=Path(dest)
    data={}
    for n,h in PINS.items():
        p=root/n;s=p.lstat()
        if not stat.S_ISREG(s.st_mode) or not 0<s.st_size<=2*1024*1024:raise RuntimeError("invalid pinned input")
        b=p.read_bytes()
        if hashlib.sha256(b).hexdigest()!=h:raise RuntimeError("pin mismatch "+n)
        if n.endswith(".py"):compile(b,n,"exec")
        data[n]=b
    data["__main__.py"]=BOOTSTRAP.replace("__PINS__",repr(dict(sorted(PINS.items())))).encode()
    compile(data["__main__.py"],"__main__.py","exec")
    # Exclusive creation; never replace an existing bundle.
    with dest.open("xb") as f:
        with zipfile.ZipFile(f,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
            for n,b in sorted(data.items()):
                i=zipfile.ZipInfo(n,date_time=(1980,1,1,0,0,0))
                i.create_system=3;i.external_attr=(stat.S_IFREG|0o600)<<16
                i.compress_type=zipfile.ZIP_DEFLATED
                z.writestr(i,b,compresslevel=9)
    return hashlib.sha256(dest.read_bytes()).hexdigest()
if __name__=="__main__":
    if len(sys.argv)!=3:raise SystemExit(2)
    print(build(sys.argv[1],sys.argv[2]))
