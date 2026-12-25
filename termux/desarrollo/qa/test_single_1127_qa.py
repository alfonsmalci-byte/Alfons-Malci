"""Host only, with exact reconstructed 1127 bundle. No installation."""
import hashlib, os, runpy, subprocess, sys, tempfile, types, zipfile
from pathlib import Path
assert sys.flags.isolated and len(sys.argv)==3
builder=runpy.run_path(sys.argv[1])
bundle=Path(sys.argv[2]).resolve(strict=True)
h=hashlib.sha256(bundle.read_bytes()).hexdigest()
with tempfile.TemporaryDirectory(prefix="luna-single-qa-") as tmp:
    root=Path(tmp);a=root/"a.py";b=root/"b.py"
    assert builder["build"](bundle,h,a)==builder["build"](bundle,h,b)
    assert a.read_bytes()==b.read_bytes() and a.stat().st_mode&0o777==0o600
    print("SINGLE_1127_REPRODUCIBLE",a.stat().st_size,hashlib.sha256(a.read_bytes()).hexdigest(),flush=True)
    def launch(p,*args,isolated=True):
        return subprocess.run([sys.executable,*(["-I"] if isolated else []),str(p),*args],capture_output=True,text=True,timeout=20,input="INSTALAR\n")
    q=launch(a,"--verificar-paquete")
    assert q.returncode==0 and q.stdout.strip()=="LUNA_QA_PAQUETE_INTEGRO_SIN_INSTALAR",(q.returncode,q.stdout,q.stderr)
    for mode in ("--check","--abrir"):
        q=launch(a,mode)
        assert q.returncode==1 and "QA: comprobación no superada" in q.stdout,(q.returncode,q.stdout,q.stderr)
    for mode in ("INSTALAR","RECUPERAR","--install"):
        q=launch(a,mode)
        assert q.returncode==2 and "No se instaló nada" in q.stdout
    q=launch(a,"--verificar-paquete",isolated=False)
    assert q.returncode==2
    print("SINGLE_1127_HOST_MUTATION_REFUSED",flush=True)
    raw=a.read_text()
    scope=runpy.run_path(str(a))
    payload=scope["PAYLOAD"]
    flip=("A" if payload[30]!="A" else "B")
    tampered=root/"tampered.py"
    tampered.write_text(raw.replace(payload,payload[:30]+flip+payload[31:],1))
    q=launch(tampered,"--verificar-paquete")
    assert q.returncode==1 and "QA: comprobación no superada" in q.stdout
    try:builder["build"](bundle,"0"*64,root/"bad.py")
    except RuntimeError:pass
    else:raise AssertionError("bad external pin")
    assert not (root/"bad.py").exists()
    try:builder["build"](bundle,h,a)
    except FileExistsError:pass
    else:raise AssertionError("overwriting output")
    print("SINGLE_1127_TAMPER_AND_REPLACEMENT_REFUSED",flush=True)
    payload=scope["verified_payload"]()
    # Existing untrusted module with a matching name must fail closed.
    sys.modules["manual_gate_qa"]=types.ModuleType("manual_gate_qa")
    try:
        try:scope["VerifiedModules"](payload)
        except RuntimeError:pass
        else:raise AssertionError("module collision allowed")
    finally:del sys.modules["manual_gate_qa"]
    bad=root/"manual_gate_qa.py"
    bad.write_text("raise AssertionError('unverified source loaded')")
    finder=scope["VerifiedModules"](payload)
    sys.path.insert(0,str(root))
    sys.meta_path.insert(0,finder)
    try:
        import manual_gate_qa
        assert manual_gate_qa.__file__=="<luna-verificado>/manual_gate_qa.py"
        assert manual_gate_qa.LOCK
    finally:
        sys.meta_path.remove(finder);sys.path.remove(str(root))
        for name in finder.sources:sys.modules.pop(name,None)
    print("SINGLE_1127_VERIFIED_SNAPSHOT_IMPORT_PASS",flush=True)
    # Pinned members, not only an arbitrary archive hash. A new valid ZIP
    # with a changed pin must fail even if its own outer digest is supplied.
    changed=root/"changed.pyz"
    with zipfile.ZipFile(bundle) as z, zipfile.ZipFile(changed,"w") as w:
        for i in z.infolist():
            data=z.read(i)
            if i.filename=="delta.literal":data+=b"\n"
            w.writestr(i,data)
    try:builder["build"](changed,hashlib.sha256(changed.read_bytes()).hexdigest(),root/"unknown.py")
    except RuntimeError:pass
    else:raise AssertionError("changed member accepted")
    assert not (root/"unknown.py").exists()
    print("SINGLE_1127_MEMBER_PIN_REFUSAL_PASS",flush=True)
