#!/usr/bin/env python3
"""Public QA recipe: rebuild exact private HELD review ZIP from supplied
pinned public-code/asset inputs. No download, no install, no phone access.
Caller must independently obtain exact refs listed in the input manifest.
"""
import hashlib,io,json,os,re,stat,sys,zipfile
from pathlib import Path
MANIFEST="d918f52ab52ff230ae0dfd77c2e778be541acc2bf6a91e6291d7d9fc87de33eb"
ARCHIVE="988a521532695a670aca000dafe44495f62afc0b03e65fe16ab0b8e3c6b42d4b"
SIZE=2433744
MAX_FILE=6*1024*1024
PART=re.compile(r"[A-Za-z0-9_.-]{1,120}\Z")
HEX=re.compile(r"[0-9a-f]{64}\Z")
def require(value):
    if not value:raise ValueError("HELD_INPUT_OR_PIN")
def sha(b):return hashlib.sha256(b).hexdigest()
def load(path):
    s=path.lstat();require(stat.S_ISREG(s.st_mode) and not path.is_symlink() and s.st_uid==os.getuid() and s.st_nlink==1 and not s.st_mode&0o022 and 0<=s.st_size<=MAX_FILE)
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as f:
        t=os.fstat(f.fileno());require((s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns)==(t.st_dev,t.st_ino,t.st_size,t.st_mtime_ns))
        b=f.read(MAX_FILE+1);u=os.fstat(f.fileno());require(len(b)==t.st_size and (t.st_dev,t.st_ino,t.st_size,t.st_mtime_ns)==(u.st_dev,u.st_ino,u.st_size,u.st_mtime_ns))
    return b
def build_bytes(all_bytes):
    b=io.BytesIO()
    with zipfile.ZipFile(b,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=9,strict_timestamps=True) as z:
        for n in sorted(all_bytes):
            info=zipfile.ZipInfo(n,date_time=(2026,12,28,0,0,0));info.create_system=3;info.external_attr=0o100600<<16;info.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(info,all_bytes[n],compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    return b.getvalue()
def reconstruct(root,out):
    require(sys.flags.isolated and sys.dont_write_bytecode)
    root,out=Path(root),Path(out)
    require(root.is_absolute() and root.resolve(strict=True)==root and not root.is_symlink() and out.is_absolute() and out.parent.resolve(strict=True)==out.parent and not os.path.lexists(out))
    require(not root.is_relative_to(Path("/data/data/com.termux")) and not out.is_relative_to(Path("/data/data/com.termux")) and root not in out.parents)
    raw=load(root/"manifest.json");require(sha(raw)==MANIFEST)
    m=json.loads(raw);require(m["state"]=="HELD_PRIVATE_EVAL_ONLY_NO_INSTALLER" and m["production_signature"] is False and m["owner_delivery"] is False)
    wanted={x["path"]:(x["bytes"],x["sha256"]) for x in m["files"]}
    require(len(wanted)==len(m["files"])==51 and "manifest.json" not in wanted)
    actual=set()
    for p in root.rglob("*"):
        require(not p.is_symlink())
        if p.is_file():actual.add(p.relative_to(root).as_posix())
        elif not p.is_dir():raise ValueError("HELD_INPUT_TYPE")
    require(actual==set(wanted)|{"manifest.json"})
    values={"manifest.json":raw};total=len(raw)
    for n,(size,pin) in wanted.items():
        require(isinstance(n,str) and all(PART.fullmatch(x) and not x.startswith(".") for x in n.split("/")) and type(size) is int and 0<=size<=MAX_FILE and HEX.fullmatch(pin))
        b=load(root/n);total+=len(b);require(total<=16*1024*1024 and len(b)==size and sha(b)==pin);values[n]=b
    result=build_bytes(values);require(result==build_bytes(values) and sha(result)==ARCHIVE and len(result)==SIZE)
    with zipfile.ZipFile(io.BytesIO(result)) as z:
        require(len(z.namelist())==52 and set(z.namelist())==set(values) and z.testzip() is None)
        require(all(z.read(n)==b for n,b in values.items()))
    fd=os.open(out,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,"wb") as f:f.write(result);f.flush();os.fsync(f.fileno())
    require(load(out)==result)
    print("HELD_PRIVATE_EVAL_REBUILT_INTEGRITY_OK_NO_INSTALLER",ARCHIVE,SIZE)
if __name__=="__main__":
    if len(sys.argv)!=3:raise SystemExit("USO: INPUT_PUBLIC_QA DIR_OUT_ARCHIVE")
    try:reconstruct(*sys.argv[1:])
    except Exception:raise SystemExit("HELD_INPUT_OR_PIN_NO_INSTALLER")
