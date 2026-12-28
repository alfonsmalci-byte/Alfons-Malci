#!/usr/bin/env python3
"""Actual native PDF handler on bounded synthetic fixtures. No real documents.
No production dependency activation. External pinned wheel process-only."""
import hashlib,importlib,importlib.metadata,importlib.util,json,os,resource,shutil,stat,subprocess,sys,tempfile,time
from pathlib import Path
assert sys.flags.isolated and sys.dont_write_bytecode
assert os.getuid()>=10000 and os.uname().machine=="x86_64" and sys.version_info[:3]==(3,14,11)
LAB=Path("/data/data/com.termux/files/home/luna-qa")
SOURCE=Path(__file__).resolve().parent
assert SOURCE==LAB/"native-entry"
PINS={"adaptive_lifecycle_seal_qa.py":"70c5ad9d14419017ecc1984ba0a396414ec070772565db26cf074dcd70b90eb2","adaptive_managed_maintenance_qa.py":"d6709c49aff1420fb0b53ea5b9b5c0cef5f0a1e16634d2a83a47a7e43f95c129","adaptive_worker_socket_filter_qa.py":"ae2e71f3a4d0080eb5272bac5cecbd1875502487ed1e117fb68d56d53628205c","adaptive_pdf_wheel_guard_qa.py":"9f0ef416441ce04bc32f53637e0ace7e765fb79aa9804d13fba6522fbb766262"}
for name,pin in PINS.items():
    p=SOURCE/name
    assert stat.S_ISREG(p.lstat().st_mode) and p.stat().st_uid==os.getuid() and p.stat().st_nlink==1 and not p.stat().st_mode&0o022 and hashlib.sha256(p.read_bytes()).hexdigest()==pin
sys.path.insert(0,str(SOURCE))
import adaptive_lifecycle_seal_qa as g
import adaptive_managed_maintenance_qa as m
import adaptive_worker_socket_filter_qa as sf
import adaptive_pdf_wheel_guard_qa as pg
PACKAGE="3937d76dd08196ea0719c6978367e98c439dcb91cbffea9ec6174fe4ac312af6"
DESC="cd20eef40759d90b9b786c0b8808e76ff7d3e321835f97f4401cff0a4906bde7"
def put(path,data,mode=0o600):path.write_bytes(data);path.chmod(mode)
def guard():
    for key,value in (("ro.kernel.qemu","1"),("ro.build.version.sdk","35"),("ro.product.cpu.abi","x86_64")):
        r=subprocess.run(["/system/bin/getprop",key],capture_output=True,timeout=5,env={"PATH":"/system/bin"})
        assert r.returncode==0 and r.stdout.strip()==value.encode()
    assert sf.install()
def metadata_receipt(root):
    # Lab-only installed canonical PREFIX and relocated runtime: no contents,
    # no private files. Detect metadata and entry-set change before/after.
    records={}
    for parent,dirs,files in os.walk(root,followlinks=False):
        for name in sorted(dirs+files):
            p=Path(parent)/name;s=p.lstat()
            assert len(records)<24000
            records[str(p.relative_to(root))]=(s.st_mode,s.st_size,s.st_mtime_ns,s.st_ino,os.readlink(p) if stat.S_ISLNK(s.st_mode) else None)
    return g.sha(g.json_bytes(records)),len(records)
def fixture(work):
    raw=(SOURCE/"fixture.json").read_bytes();assert g.sha(raw)==DESC
    d=json.loads(raw);assert d["state"]=="HELD_PUBLIC_ONLY_SYNTHETIC_WORKER_FIXTURE"
    managed=d["fixture"]["managed_new"];extras=d["fixture"]["preserved_top"];assert len(managed)==204 and len(extras)==10
    seed=SOURCE/"seed";stage=SOURCE/"stage"
    assert g.top_hashes(stage)==managed and g.top_hashes(seed)=={**d["fixture"]["managed_actual_old"],**extras}
    root=work/"luna";root.mkdir(mode=0o700)
    for group,source in ((managed,stage),(extras,seed)):
        with g.directory(source) as fd:
            for n,pin in group.items():
                b,mode,_=g.read_at(fd,n,g.MAX_FILE);assert g.sha(b)==pin;put(root/n,b,mode)
    for n in g.LOCKS:put(root/n,b"")
    private={".env":b"# synthetic fixture, no credentials\n",".telegram_owner":b"10001",".luna_pausar_actualizaciones":b"QA existing pause","memoria_privada.json":b'{"qa":"keep-exact"}\n',"model.gguf":b"GGUF_SYNTHETIC_PROTECTED","memoria_telegram_offset.json":b"499"}
    for n,b in private.items():put(root/n,b)
    active=root/g.SEALS[0];active.mkdir(mode=0o700)
    for n in managed:put(active/n,(root/n).read_bytes(),stat.S_IMODE((root/n).stat().st_mode))
    put(active/"manifest.json",g.json_bytes({"version":"8.0.44","creado":"QA_PUBLIC_PDF_FIXTURE","files":managed}))
    previous=g.tree_snapshot(seed/g.SEALS[1],want_version="8.0.42");assert len(previous["files"])==110
    shutil.copytree(seed/g.SEALS[1],root/g.SEALS[1]);g.same_tree(root/g.SEALS[1],previous)
    modes={n:x["mode"] for n,x in g.top_snapshot(root).items()}
    file=work/"policy.json";pin=m.save_policy(file,m.make_policy(managed,extras,PACKAGE,previous,modes))
    return root,file,pin,private,previous
def pdf(contents):
    # Independently constructed real PDF with xref, known Helvetica text pages.
    # No external files, malformed attack corpus, active content or OCR.
    objects=[b"<< /Type /Catalog /Pages 2 0 R >>",b"",b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    kids=[]
    for content in contents:
        stream=len(objects)+1;page=stream+1;kids.append(f"{page} 0 R")
        objects.append(b"<< /Length "+str(len(content)).encode()+b" >>\nstream\n"+content+b"\nendstream")
        objects.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 3 0 R >> >> /Contents {stream} 0 R >>".encode())
    objects[1]=f"<< /Type /Pages /Kids [{' '.join(kids)}] /Count {len(kids)} >>".encode()
    raw=b"%PDF-1.4\n";offsets=[0]
    for i,obj in enumerate(objects,1):
        offsets.append(len(raw));raw+=f"{i} 0 obj\n".encode()+obj+b"\nendobj\n"
    x=len(raw);raw+=f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode()+b"".join(f"{n:010d} 00000 n \n".encode() for n in offsets[1:])+f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{x}\n%%EOF\n".encode()
    return raw
def text(s):return b"BT /F1 20 Tf 50 700 Td ("+s.encode()+b") Tj ET"
def child(work,pin):
    assert work.parent==LAB/"fixture-tmp" and work.name.startswith("luna-pdf-") and work.stat().st_uid==os.getuid()
    guard()
    # Hard resource ceilings before importing any managed/PDF code.
    for key,limit in ((resource.RLIMIT_AS,512*1024*1024),(resource.RLIMIT_CPU,8),(resource.RLIMIT_FSIZE,1024*1024),(resource.RLIMIT_NOFILE,64)):
        old=resource.getrlimit(key);hard=old[1]
        assert hard==resource.RLIM_INFINITY or hard>=limit
        resource.setrlimit(key,(limit,limit))
    assert resource.getrlimit(resource.RLIMIT_AS)==(512*1024*1024,)*2
    policy=m.ManagedPolicy.load(work/"luna",work/"policy.json",pin,PACKAGE)
    assert policy.ready() is True and importlib.util.find_spec("pypdf") is None
    before=g.top_snapshot(policy.root)
    wheel=work/"dependency"/pg.NAME;receipt=pg.validate(wheel);wheelstat=wheel.stat()
    with m.verified_imports(policy) as finder:
        tl=importlib.import_module("telegram_luna")
        assert "pypdf" not in sys.modules
        probe=pdf([text("LUNA QA TEXTO LOCAL 87")])
        def reject(data,expected):
            try:tl.extraer_texto_documento(data,"qa.pdf","application/pdf")
            except tl.LunaError as e:assert expected in str(e),str(e)[:200]
            else:raise AssertionError("PDF expected held")
        reject(probe,"falta pypdf")
        sys.path.append(str(wheel))
        try:
            assert importlib.util.find_spec("pypdf") is not None
            pypdf=importlib.import_module("pypdf")
            assert pypdf.__version__==importlib.metadata.version("pypdf")=="7.4.2" and pypdf.__file__==str(wheel)+"/pypdf/__init__.py"
            one=tl.extraer_texto_documento(probe,"qa.pdf","application/pdf");assert one=="LUNA QA TEXTO LOCAL 87",repr(one)
            two=tl.extraer_texto_documento(pdf([text("PAGINA UNO 20"),text("PAGINA DOS 87")]),"qa.pdf","application/pdf")
            assert two=="PAGINA UNO 20\n\nPAGINA DOS 87",repr(two)
            audit=importlib.import_module("luna_auditoria_capacidades");assert audit.pdf(policy.root)=="PDF sintético extraído"
            reject(pdf([b""]),"no contiene texto legible")
            reject(b"%PDF-1.4\n","No pude extraer texto del PDF")
            limit=tl.extraer_texto_documento(pdf([text(f"PAGINA QA {i:03d}") for i in range(1,62)]),"qa.pdf","application/pdf")
            assert "PAGINA QA 060" in limit and "PAGINA QA 061" not in limit and "Lectura parcial" in limit
            reject(b"x"*(tl.MAX_DOWNLOAD_BYTES+1),"supera el límite")
        finally:sys.path.remove(str(wheel))
        assert not any(n in policy.preserved for n in finder.loaded)
        managed_imports=len(finder.loaded)
    assert g.top_snapshot(policy.root)==before and pg.validate(wheel)==receipt and g.ident(wheelstat)==g.ident(wheel.stat())
    # No global health or arbitrary document claim; actual limited text extraction.
    print("NATIVE_PDF_ORIGINAL_HANDLER_QA_PASS",json.dumps({"one":one,"two":two,"actual_audit_case":True,"absent_before":True,"blank_held":True,"malformed_held":True,"page_limit":60,"size_limit":tl.MAX_DOWNLOAD_BYTES,"managed_imports":managed_imports,"max_as":512*1024*1024,"cpu_seconds":8,"rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,"wheel":receipt,"arbitrary_pdf_held":True,"production_activation":False},sort_keys=True),flush=True)
def main():
    guard();tmp=LAB/"fixture-tmp";assert Path(os.environ["TMPDIR"]).resolve(strict=True)==tmp
    assert importlib.util.find_spec("pypdf") is None
    canonical=Path(os.environ["LUNA_QA_APP_PREFIX"]).resolve(strict=True);staged=Path(os.environ["PREFIX"]).resolve(strict=True)
    assert canonical==Path("/data/data/com.termux/files/usr") and staged==LAB/"usr"
    originals=(metadata_receipt(canonical),metadata_receipt(staged))
    with tempfile.TemporaryDirectory(prefix="luna-pdf-",dir=tmp) as d:
        work=Path(d);root,policy,pin,private,previous=fixture(work);before=g.top_snapshot(root)
        dep=work/"dependency";dep.mkdir(mode=0o700);wheel=dep/pg.NAME
        raw=pg.wheel_bytes(SOURCE/pg.NAME);put(wheel,raw,0o400)
        receipt=pg.validate(wheel)
        # Exact artifact tamper, missing/symlink inputs held before import.
        bad=work/"bad.whl";put(bad,raw[:-1]+bytes([raw[-1]^1]))
        alias=work/"alias.whl";alias.symlink_to(wheel)
        for p in (bad,alias,work/"missing.whl"):
            try:pg.validate(p)
            except (OSError,ValueError):pass
            else:raise AssertionError("bad wheel accepted")
        dep.chmod(0o500)
        env={k:os.environ[k] for k in ("PATH","PREFIX","TMPDIR","LANG","LC_ALL") if k in os.environ}
        env["HOME"]=str(work);env["LD_LIBRARY_PATH"]=str(staged/"lib")
        t=time.monotonic()
        try:
            r=subprocess.run([sys.executable,"-I","-B",__file__,"--child",str(work),pin],env=env,capture_output=True,text=True,timeout=20)
            print(r.stdout.strip(),flush=True)
            if r.returncode:print(r.stderr[-2000:],flush=True);raise AssertionError(("native PDF worker held",r.returncode))
            assert "NATIVE_PDF_ORIGINAL_HANDLER_QA_PASS" in r.stdout
            assert g.top_snapshot(root)==before and {n:(root/n).read_bytes() for n in private}==private
            g.same_tree(root/g.SEALS[1],previous);assert pg.validate(wheel)==receipt
            print("NATIVE_PDF_OPTIONAL_PRIVATE_WHEEL_NO_PREFIX_INSTALL",round(time.monotonic()-t,3),"seconds",flush=True)
        finally:dep.chmod(0o700)
    assert (metadata_receipt(canonical),metadata_receipt(staged))==originals and importlib.util.find_spec("pypdf") is None
    print("NATIVE_PDF_PREFIX_METADATA_UNCHANGED",originals,flush=True)
if __name__=="__main__":
    if len(sys.argv)==4 and sys.argv[1]=="--child":child(Path(sys.argv[2]),sys.argv[3])
    elif len(sys.argv)==1:main()
    else:raise SystemExit(75)
