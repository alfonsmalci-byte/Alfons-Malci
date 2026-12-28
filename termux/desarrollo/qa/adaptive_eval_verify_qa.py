#!/usr/bin/env python3
"""Verify integrity of an extracted PRIVATE EVAL-ONLY package, not install."""
import hashlib,json,os,re,stat,sys
from pathlib import Path
LIMIT=6*1024*1024
HEX=re.compile(r"[0-9a-f]{64}\Z")
PART=re.compile(r"[A-Za-z0-9_.-]{1,120}\Z")
def check(cond):
    if not cond:raise RuntimeError("integrity")
def read(fd,name,limit):
    s=os.stat(name,dir_fd=fd,follow_symlinks=False)
    check(stat.S_ISREG(s.st_mode) and s.st_uid==os.getuid() and s.st_nlink==1 and not s.st_mode&0o022 and 0<=s.st_size<=limit)
    n=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=fd)
    with os.fdopen(n,"rb") as f:
        t=os.fstat(f.fileno());check((s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns)==(t.st_dev,t.st_ino,t.st_size,t.st_mtime_ns))
        b=f.read(limit+1);u=os.fstat(f.fileno())
        check(len(b)==t.st_size and (t.st_dev,t.st_ino,t.st_size,t.st_mtime_ns)==(u.st_dev,u.st_ino,u.st_size,u.st_mtime_ns))
        return b
def verify(root,expected_manifest):
    check(HEX.fullmatch(expected_manifest) is not None)
    root=Path(root);check(root.resolve(strict=True)==root and not root.is_symlink())
    fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        raw=read(fd,"manifest.json",256*1024)
        check(hashlib.sha256(raw).hexdigest()==expected_manifest)
        m=json.loads(raw)
        check(m["state"]=="HELD_PRIVATE_EVAL_ONLY_NO_INSTALLER" and isinstance(m["files"],list) and 1<=len(m["files"])<=100)
        wanted={x["path"]:(x["bytes"],x["sha256"]) for x in m["files"]}
        check(len(wanted)==len(m["files"]) and "manifest.json" not in wanted)
        for name,(size,pin) in wanted.items():
            check(isinstance(name,str) and all(PART.fullmatch(x) and not x.startswith(".") for x in name.split("/")) and type(size) is int and 0<=size<=LIMIT and HEX.fullmatch(pin))
        seen=set();total=0
        def walk(h,prefix=""):
            nonlocal total
            names=os.listdir(h);check(len(names)<=100)
            for n in names:
                rel=prefix+n
                if rel=="manifest.json":continue
                s=os.stat(n,dir_fd=h,follow_symlinks=False)
                if stat.S_ISDIR(s.st_mode):
                    check(any(k.startswith(rel+"/") for k in wanted) and s.st_uid==os.getuid() and not s.st_mode&0o022)
                    d=os.open(n,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=h)
                    try:walk(d,rel+"/")
                    finally:os.close(d)
                else:
                    check(rel in wanted);size,pin=wanted[rel]
                    b=read(h,n,LIMIT);total+=len(b);check(total<=16*1024*1024 and len(b)==size and hashlib.sha256(b).hexdigest()==pin)
                    seen.add(rel)
        walk(fd);check(seen==set(wanted))
    finally:os.close(fd)
if __name__=="__main__":
    try:
        check(sys.flags.isolated and sys.dont_write_bytecode and len(sys.argv)==2)
        verify(Path(__file__).resolve().parent,sys.argv[1])
    except Exception:
        print("HELD_EVAL_INTEGRITY_NOT_VERIFIED_NO_INSTALLER")
        raise SystemExit(2)
    print("HELD_EVAL_ONLY_INTEGRITY_OK_NO_INSTALLER")
    raise SystemExit(2)
