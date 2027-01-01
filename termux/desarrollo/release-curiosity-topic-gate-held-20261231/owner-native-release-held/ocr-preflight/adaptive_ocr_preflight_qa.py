#!/usr/bin/env python3
"""QA-only bounded synthetic OCR compatibility gate. No language install.
Use only exact verified staged source, official pinned eng.fast data and
the existing explicitly selected Tesseract binary. The parent must run this
in a sanitized isolated subprocess before any live mutation. No private photos.
"""
from __future__ import annotations
import ast,hashlib,importlib.util,os,re,stat,subprocess,sys,tempfile
from pathlib import Path
OCR_SHA="322182dfaf8411d949a57874477b5a95cc42994ec77795801b9220228f68bd36"
RESOURCES_SHA="f20425977b247c98640a545cc8cd313df1679dbbbe05ff6c503ced3301792fe9"
AUDIT_SHA="53977f75dc84b670933bdc5450dd2aa2d5534a8ca03bfb9f20b1adbf80f8308b"
ENG_SHA="7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2"
ENG_SIZE=4113088
class Held(RuntimeError):pass

def h(b):return hashlib.sha256(b).hexdigest()

def bounded(p,size,sha=None):
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as f:
        st=os.fstat(f.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_size>size or st.st_size<=0:raise Held("fixture input bound")
        b=f.read(size+1)
        if len(b)!=st.st_size or (sha is not None and h(b)!=sha):raise Held("fixture input pin")
        return b

def stimulus(audit):
    """Extract only the known exact pure synthetic fixture function; never
    execute the full audit module or any private source."""
    tree=ast.parse(audit);fn=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="imagen_ocr_prueba"]
    if len(fn)!=1:raise Held("fixture function")
    scope={}
    exec(compile(ast.Module(body=fn,type_ignores=[]),"<pinned OCR stimulus>","exec"),scope)
    raw=scope["imagen_ocr_prueba"]()
    if type(raw) is not bytes or len(raw)>100000 or not raw.startswith(b"P5\n") or h(raw)!="a4403c41d1f94f4767a50bea834da2ca15e522b83f744986c4eac4e23735b1a4":raise Held("fixture stimulus")
    return raw

def run(stage,model,binary,expected):
    """Return only neutral fixture result and installed language categories.
    'expected' is verified target managed map, not computed from input files.
    """
    if not sys.flags.isolated or not sys.flags.no_site or not sys.dont_write_bytecode:raise Held("isolated Python required")
    stage,model,binary=map(Path,(stage,model,binary))
    if type(expected) is not dict or (expected.get("luna_ocr.py"),expected.get("luna_recursos.py"),expected.get("luna_auditoria_capacidades.py"))!=(OCR_SHA,RESOURCES_SHA,AUDIT_SHA):raise Held("target source map")
    ocr=bounded(stage/"luna_ocr.py",128*1024,expected["luna_ocr.py"])
    resources=bounded(stage/"luna_recursos.py",128*1024,expected["luna_recursos.py"])
    audit=bounded(stage/"luna_auditoria_capacidades.py",512*1024,expected["luna_auditoria_capacidades.py"])
    data=bounded(model,ENG_SIZE,ENG_SHA)
    if len(data)!=ENG_SIZE or not binary.is_absolute() or binary.is_symlink() or not binary.is_file() or not os.access(binary,os.X_OK):raise Held("binary/model")
    if os.path.realpath(binary)!=os.path.abspath(binary):raise Held("binary path")
    full_env={k:v for k,v in os.environ.items() if k in {"HOME","TMPDIR","LANG","LC_ALL","PATH","PREFIX","LD_LIBRARY_PATH","TESSDATA_PREFIX"}}
    # Caller supplies sanitized standard runtime environment only.
    full_env.update(OMP_THREAD_LIMIT="1",OMP_NUM_THREADS="1")
    if os.environ.get("HOME") is None or os.environ.get("TMPDIR") is None:raise Held("isolated home/tmp required")
    def actual(argv,**kw):
        if argv[0]!=str(binary):raise Held("only installed Tesseract")
        kw["env"]=full_env
        return subprocess.run(argv,**kw)
    version=actual([str(binary),"--version"],capture_output=True,text=True,timeout=10)
    if version.returncode or not version.stdout.splitlines() or not re.fullmatch(r"tesseract [0-9]+\.[0-9]+\.[0-9]+(?:[ -][A-Za-z0-9.+-]+)?",version.stdout.splitlines()[0]):raise Held("Tesseract version")
    version=version.stdout.splitlines()[0]
    langs=actual([str(binary),"--list-langs"],capture_output=True,text=True,timeout=10)
    if langs.returncode:raise Held("list languages")
    supported=tuple(n for n in ("spa","sqi","ita","eng") if n in {x.strip() for x in langs.stdout.splitlines()})
    if not supported or "eng" not in supported:raise Held("eng or default languages absent")
    image=stimulus(audit)
    uniform=b"P5\n32 32\n255\n"+bytes([255])*1024
    with tempfile.TemporaryDirectory(prefix="luna-ocr-compat-") as directory:
        root=Path(directory);root.chmod(0o700)
        for n,b in (("luna_recursos.py",resources),("luna_ocr.py",ocr)):
            p=root/n;p.write_bytes(b);p.chmod(0o600)
        md=root/"ocr-data";md.mkdir(mode=0o700);(md/"eng.traineddata").write_bytes(data);(md/"eng.traineddata").chmod(0o600)
        if any(n in sys.modules for n in ("luna_recursos","luna_ocr")):raise Held("preloaded managed source")
        # Load from exact private copy, never add live Luna root to sys.path.
        sys.path.insert(0,str(root))
        try:
            import luna_ocr as o
            if o.__file__!=str(root/"luna_ocr.py"):raise Held("unexpected OCR import")
            original_run=subprocess.run;calls=[]
            def real_record(argv,*args,**kwargs):
                if argv[0]!=str(binary):raise Held("unexpected OCR binary")
                # Execute actual Tesseract, not mock output; ignore path text
                # in receipt and record only the allowed language/PSM/OEM.
                calls.append(tuple(argv[1:]))
                kwargs["env"]=full_env
                return original_run(argv,*args,**kwargs)
            original_which=o.shutil.which
            # Verify PATH resolves the actual installed binary before running.
            if original_which("tesseract")!=str(binary):raise Held("binary PATH mismatch")
            o.subprocess.run=real_record
            try:
                for lang in (None,"eng"):
                    for mode in ("auto","linea"):
                        s=o.ocr_imagen(image,modo=mode,idioma=lang)
                        if s.partition("\n")[2].strip().upper()!="LUNA":raise Held("default or eng OCR mismatch")
                before=len(calls)
                try:o.ocr_imagen(uniform,modo="auto",idioma="eng")
                except ValueError as e:
                    if "imagen uniforme" not in str(e):raise Held("uniform guard wrong")
                else:raise Held("uniform falsely recognized")
                if calls[before:]!=[("--list-langs",)]:raise Held("uniform recognition or unexpected child")
                # Direct real PSM11 with the exact same synthetic image,
                # model and chosen language sets; fallback mode gate without
                # changing candidate's successful PSM3 control flow.
                p=root/"sample.pgm";p.write_bytes(image);p.chmod(0o600)
                combined="+".join(supported)
                for lang in set((combined,"eng")):
                    args=[str(binary),str(p),"stdout","-l",lang,"--psm","11"]
                    if lang=="eng":args+=["--tessdata-dir",str(md),"--oem","1"]
                    rr=original_run(args,capture_output=True,text=True,timeout=20,env=full_env)
                    if rr.returncode or rr.stdout.strip().upper()!="LUNA":raise Held("fallback PSM11 mismatch")
            finally:o.subprocess.run=original_run
            if not any("--tessdata-dir" in x and "--oem" in x and "eng" in x for x in calls):raise Held("pinned fast model not used")
            if not all(any("--psm" in c and c[c.index("--psm")+1]==p for c in calls) for p in ("3","7")):raise Held("missing actual mode")
        finally:
            sys.path.remove(str(root));sys.modules.pop("luna_ocr",None);sys.modules.pop("luna_recursos",None)
    return {"TESSERACT":version,"LANGS":supported,"AUTO3":"PASS","LINE7":"PASS","FALLBACK11":"PASS","ENG_PIN":"PASS","UNIFORM_NO_OCR":"PASS","scope":"synthetic existing runtime only"}
