#!/usr/bin/env python3
"""Exact source-only QA derivation from pinned historical old/new trees.
No installer, no execution/import of any managed source, no network/phone.
"""
import difflib,hashlib,json,os,sys
from pathlib import Path
def require(v):
    if not v:raise ValueError("HELD_SOURCE_MAP")
def sha(b):return hashlib.sha256(b).hexdigest()
def norm(s):return s.rstrip("\n")+"\n"
def text_sha(s):return sha(norm(s).encode())
def derive(old,new,out):
    require(sys.flags.isolated and sys.dont_write_bytecode)
    old,new,out=map(Path,(old,new,out))
    require(all(p.is_absolute() and p.resolve(strict=True)==p and not p.is_relative_to(Path("/data/data/com.termux")) for p in (old,new,out)))
    require(out.is_dir() and not any(out.iterdir()) and out not in old.parents and out not in new.parents and old not in out.parents and new not in out.parents)
    def code(root):
        files={}
        for p in sorted(root.glob("*.py")):
            require(p.is_file() and not p.is_symlink() and p.stat().st_size<=2*1024*1024)
            files[p.name]=p.read_bytes()
        return files
    x,y=code(old),code(new);before={n:sha(b) for n,b in x.items()};after={n:sha(b) for n,b in y.items()}
    require(len(before)==112 and len(after)==204 and set(before)<=set(after))
    maps=(json.dumps({"old":before,"new":after},sort_keys=True,indent=2)+"\n").encode()
    require(sha(maps)=="344b8373dedaf68bf92f8324c5332a058bf6307d86c857bd9027f3d23b0c1716")
    changes={}
    for n,b in sorted(y.items()):
        text=norm(b.decode("utf-8"))
        if n in x:
            previous=norm(x[n].decode("utf-8"))
            if previous==text:continue
            require(n not in {"luna_actualizador_motor.py","luna_canal_entrega.py"})
            left,right=previous.splitlines(keepends=True),text.splitlines(keepends=True)
            edits=[(i,j,"".join(right[k:l])) for tag,i,j,k,l in difflib.SequenceMatcher(None,left,right,autojunk=False).get_opcodes() if tag!="equal"]
            changes[n]={"base":text_sha(previous),"final":text_sha(text),"ediciones":edits}
        else:changes[n]={"base":None,"final":text_sha(text),"nuevo":text}
    package=("BASES = "+repr({text_sha(x["sabiduria_luna.py"].decode("utf-8")):changes})+"\n").encode()
    require(len(changes)==149 and sha(package)=="3937d76dd08196ea0719c6978367e98c439dcb91cbffea9ec6174fe4ac312af6")
    for n,b in (("manual_1126_installed_maps.json",maps),("delta.literal",package)):
        fd=os.open(out/n,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
        with os.fdopen(fd,"wb") as f:f.write(b);f.flush();os.fsync(f.fileno())
    print("HELD_EXACT_SOURCE_ONLY_MAPS_AND_DELTA_RECONSTRUCTED")
if __name__=="__main__":
    if len(sys.argv)!=4:raise SystemExit("USO: EXACT43 QUIET_QA EMPTY_PUBLIC_QA_OUT")
    try:derive(*sys.argv[1:])
    except Exception:raise SystemExit("HELD_SOURCE_MAP_NO_INSTALLER")
