"""HELD QA only: bounded EXIF rotation for JPEG before existing OCR.
No download, installation, arbitrary EXIF tags, metadata output, or in-place edits.
"""
import os,re,struct,subprocess,sys
from pathlib import Path

MAX_BYTES=8*1024*1024
MAX_META=256*1024
MAX_PIXELS=1024*1024
MAX_PNG=5*1024*1024
ERR="OCR no pudo comprobar la orientación EXIF de esta imagen JPEG."
SOF={0xc0,0xc1,0xc2,0xc3,0xc5,0xc6,0xc7,0xc9,0xca,0xcb,0xcd,0xce,0xcf}

def _bad():
    raise ValueError(ERR)

def _tiff_orientation(raw):
    if len(raw)<8 or raw[:2] not in (b"II",b"MM"): _bad()
    order="<" if raw[:2]==b"II" else ">"
    if struct.unpack_from(order+"H",raw,2)[0]!=42: _bad()
    off=struct.unpack_from(order+"I",raw,4)[0]
    if off<8 or off+2>len(raw): _bad()
    count=struct.unpack_from(order+"H",raw,off)[0]
    begin=off+2
    if count>512 or begin+12*count+4>len(raw): _bad()
    result=None
    for i in range(count):
        p=begin+12*i
        tag,kind,n=struct.unpack_from(order+"HHI",raw,p)
        if tag!=274: continue
        if result is not None or kind!=3 or n!=1: _bad()
        result=struct.unpack_from(order+"H",raw,p+8)[0]
        if result not in range(1,9): _bad()
    return result

def _plan(data):
    # Non-JPEG input is unchanged. Read only JPEG structural markers;
    # IFD0 orientation is the sole EXIF field interpreted.
    if type(data) is not bytes or not data.startswith(b"\xff\xd8"): return None
    if len(data)>MAX_BYTES: _bad()
    p=2;segments=0;metadata=0;seen_exif=False
    orientation=None;dimensions=None;scan=False;saw_scan=False
    while p<len(data):
        if scan:
            p=data.find(b"\xff",p)
            if p<0: _bad()
        elif data[p]!=0xff: _bad()
        while p<len(data) and data[p]==0xff: p+=1
        if p>=len(data): _bad()
        code=data[p];p+=1;segments+=1
        if segments>65536: _bad()
        if scan and (code==0 or 0xd0<=code<=0xd7): continue
        scan=False
        if code==0xd9:
            if not saw_scan or p!=len(data): _bad()
            if orientation in (None,1): return None
            if dimensions is None: _bad()
            w,h,kind,precision,channels=dimensions
            if kind not in (0xc0,0xc1,0xc2) or precision!=8 or channels not in (1,3) or not 0<w*h<=MAX_PIXELS: _bad()
            return orientation,w,h
        if code in (0,0x01,0xd8) or 0xd0<=code<=0xd7 or p+2>len(data): _bad()
        length=int.from_bytes(data[p:p+2],"big")
        if length<2 or p+length>len(data): _bad()
        q=p+2;end=p+length
        if 0xe0<=code<=0xef or code==0xfe:
            metadata+=length
            if metadata>MAX_META: _bad()
        if code==0xe1 and data[q:q+6]==b"Exif\x00\x00":
            if seen_exif or saw_scan: _bad()
            seen_exif=True
            orientation=_tiff_orientation(data[q+6:end])
        if code in SOF:
            if dimensions is not None or end-q<6: _bad()
            precision,h,w,channels=struct.unpack_from(">BHHB",data,q)
            if end-q!=6+3*channels or not w or not h: _bad()
            dimensions=w,h,code,precision,channels
        if code==0xda:
            if dimensions is None or end-q<6: _bad()
            # Preserve the ordinary/no-orientation path. A JPEG with an
            # explicit transform is fully scanned to EOI before decoding.
            if orientation in (None,1): return None
            saw_scan=True;scan=True
        p=end
    _bad()

def _library(binary):
    # Reuse only a colocated Leptonica of the existing Tesseract installation.
    # No ctypes search path, environment-selected override, installation or download.
    try:
        b=Path(binary).resolve(strict=True)
        if b.name!="tesseract" or b.parent.name!="bin": return None
        prefix=b.parent.parent
        if str(prefix)=="/usr":
            import sysconfig
            arch=sysconfig.get_config_var("MULTIARCH")
            if arch not in ("x86_64-linux-gnu","aarch64-linux-gnu"): return None
            directories=(prefix/"lib"/arch,prefix/"lib")
        elif str(prefix).startswith("/data/data/com.termux/files/"):
            directories=(prefix/"lib",)
        else: return None
        found=set()
        for d in directories:
            if not d.is_dir(): continue
            d=d.resolve(strict=True)
            for name in ("liblept.so","liblept.so.5","libleptonica.so","libleptonica.so.6"):
                candidate=d/name
                if candidate.exists():
                    resolved=candidate.resolve(strict=True)
                    if resolved.parent!=d or not resolved.is_file(): return None
                    if not re.fullmatch(r"liblept(?:onica)?\.so(?:\.\d+)*",resolved.name): return None
                    found.add(resolved)
        return next(iter(found)) if len(found)==1 else None
    except (OSError,ValueError):
        return None

# Child receives anonymous immutable bytes via stdin. Never reopens an input
# path. Calls only the existing decoder's documented pix ABI. Native fault,
# bad dimensions, missing library, resource limit, timeout, malformed JPEG and
# unsupported decoding fail the child without leaking stdout/stderr metadata.
_CHILDCODE=r'''
import ctypes as c,resource,sys
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
resource.setrlimit(resource.RLIMIT_CPU,(2,2))
resource.setrlimit(resource.RLIMIT_AS,(256*1024*1024,256*1024*1024))
path,orient,w,h=sys.argv[1:];orient,w,h=map(int,(orient,w,h))
if orient not in range(2,9) or not 0<w*h<=1048576:raise SystemExit(2)
raw=sys.stdin.buffer.read(8388609)
if not raw or len(raw)>8388608:raise SystemExit(2)
lib=c.CDLL(path)
P=c.c_void_p
I=c.c_int
def api(name,ret,*args):
 f=getattr(lib,name);f.restype=ret;f.argtypes=args;return f
read=api("pixReadMem",P,P,c.c_size_t)
width=api("pixGetWidth",I,P);height=api("pixGetHeight",I,P)
depth=api("pixGetDepth",I,P)
rotate=api("pixRotateOrth",P,P,I);lr=api("pixFlipLR",P,P,P);tb=api("pixFlipTB",P,P,P)
destroy=api("pixDestroy",None,c.POINTER(P))
write=api("pixWriteMemPng",I,c.POINTER(P),c.POINTER(c.c_size_t),P,c.c_float)
free=api("lept_free",None,P)
buf=c.create_string_buffer(raw);pix=read(buf,len(raw))
if not pix:raise SystemExit(2)
out=P();size=c.c_size_t()
try:
 if width(pix)!=w or height(pix)!=h or depth(pix) not in (8,32):raise SystemExit(2)
 def swap(new):
  global pix
  if not new:raise SystemExit(2)
  if new!=pix:
   p=P(pix);destroy(c.byref(p));pix=new
 if orient in (3,5,6,7,8): swap(rotate(pix,{3:2,5:1,6:1,7:1,8:3}[orient]))
 if orient in (2,5): swap(lr(None,pix))
 if orient in (4,7): swap(tb(None,pix))
 want=(h,w) if orient>=5 else (w,h)
 if (width(pix),height(pix))!=want:raise SystemExit(2)
 if write(c.byref(out),c.byref(size),pix,0.0)!=0 or not out.value or not 0<size.value<=5242880:raise SystemExit(2)
 sys.stdout.buffer.write(c.string_at(out,size.value))
finally:
 if out.value:free(out)
 if pix:
  p=P(pix);destroy(c.byref(p))
'''

def normalizar(data,binary,*,timeout=4,comprobar_recursos=None):
    plan=_plan(data)
    if plan is None:return data
    if comprobar_recursos is not None:comprobar_recursos()
    library=_library(binary)
    if library is None:raise ValueError(ERR)
    orient,w,h=plan
    # Limit library search to the same canonical lib directory. Ignore
    # LD_PRELOAD, PYTHONPATH and similar ambient overrides in this child.
    env={"PATH":"/usr/bin:/bin:/system/bin","LANG":"C.UTF-8",
         "LD_LIBRARY_PATH":str(library.parent),"OMP_THREAD_LIMIT":"1","OMP_NUM_THREADS":"1"}
    try:
        r=subprocess.run([sys.executable,"-I","-B","-c",_CHILDCODE,str(library),str(orient),str(w),str(h)],
                         input=data,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                         timeout=timeout,check=True,env=env)
    except (OSError,subprocess.SubprocessError) as ex:
        # Never pass metadata or untrusted stderr to caller.
        raise ValueError(ERR) from None
    out=r.stdout
    # Only the derived private raster is sent to Tesseract; leave original
    # photo bytes unmodified. Result PNG contains no EXIF.
    if len(out)<24 or len(out)>MAX_PNG or out[:8]!=b"\x89PNG\r\n\x1a\n" or out[12:16]!=b"IHDR":
        _bad()
    want=(h,w) if orient>=5 else (w,h)
    if struct.unpack_from(">II",out,16)!=want:_bad()
    return out
