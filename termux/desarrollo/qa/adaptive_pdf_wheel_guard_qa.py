#!/usr/bin/env python3
"""HELD QA only: stage exact public pure Python wheel via isolated zipimport.
Only generated PDF fixtures are processed. No pip, arbitrary document path,
owner data, canonical PREFIX writes, network or production activation."""
import base64,csv,email,hashlib,io,json,os,re,stat,sys,zipfile
from pathlib import Path,PurePosixPath
PIN="50c057d2928b337757944aff50d9da4f72666381f9f94f3684f490f1380bd3f7"
NAME="pypdf-7.4.2-py3-none-any.whl"
DIST="pypdf-7.4.2.dist-info"
MAX_WHEEL=450000
MAX_EXPANDED=5*1024*1024
MAX_MEMBER=768*1024
class Held(ValueError):pass
def require(ok):
    if not ok:raise Held("optional PDF QA held")
def sha(b):return hashlib.sha256(b).hexdigest()
def wheel_bytes(path):
    path=Path(path);s=path.lstat()
    require(stat.S_ISREG(s.st_mode) and s.st_uid==os.getuid() and s.st_nlink==1 and not s.st_mode&0o022 and 0<s.st_size<=MAX_WHEEL)
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as f:
        t=os.fstat(f.fileno());raw=f.read(MAX_WHEEL+1)
        require((s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns)==(t.st_dev,t.st_ino,t.st_size,t.st_mtime_ns) and len(raw)==s.st_size)
    require(sha(raw)==PIN)
    return raw
def validate(path):
    raw=wheel_bytes(path);data={}
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        count=total=0
        for v in z.infolist():
            n=v.filename;count+=1;total+=v.file_size
            require(count<=512 and total<=MAX_EXPANDED and v.file_size<=MAX_MEMBER and not v.is_dir())
            require(re.fullmatch(r"[A-Za-z0-9._/-]+",n) is not None and not n.startswith("/") and not any(x in (".","..","") for x in n.split("/")))
            require(PurePosixPath(n).parts[0] in ("pypdf",DIST) and n not in data and not n.lower().endswith((".pth",".so",".dll",".pyd",".pyc")))
            typ=stat.S_IFMT(v.external_attr>>16)
            require(typ in (0,stat.S_IFREG) and not v.flag_bits&1 and v.compress_type in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED))
            with z.open(v) as f:b=f.read(MAX_MEMBER+1)
            require(len(b)==v.file_size);data[n]=b
    record=DIST+"/RECORD";require(record in data)
    seen=set()
    for row in csv.reader(io.StringIO(data[record].decode("utf-8"))):
        require(len(row)==3);n,h,size=row
        require(n in data and n not in seen);seen.add(n)
        if n==record:require(h==size=="")
        else:
            require(h=="sha256="+base64.urlsafe_b64encode(hashlib.sha256(data[n]).digest()).rstrip(b"=").decode() and size==str(len(data[n])))
    require(seen==set(data))
    meta=email.message_from_bytes(data[DIST+"/METADATA"]);wheel=email.message_from_bytes(data[DIST+"/WHEEL"])
    require(meta["Name"]=="pypdf" and meta["Version"]=="7.4.2" and meta["License-Expression"]=="BSD-3-Clause" and wheel["Root-Is-Purelib"].lower()=="true" and wheel.get_all("Tag")==["py3-none-any"])
    # Only optional extras; no default dependency installation.
    deps=meta.get_all("Requires-Dist",[])
    require(sys.version_info>=(3,11) and all(d=="typing_extensions >= 4.0; python_version < '3.11'" or re.search(r";\s*extra\s*==\s*['\"][a-z0-9_-]+['\"]\s*$",d) is not None for d in deps))
    licenses=[k for k in data if k.startswith(DIST+"/licenses/") and PurePosixPath(k).name.lower() in ("license","license.txt","license.md")]
    require(len(licenses)>=1 and any(b"Redistribution and use in source and binary forms" in data[n] and b"THIS SOFTWARE IS PROVIDED" in data[n] for n in licenses))
    require("pypdf/__init__.py" in data)
    return {"wheel_bytes":len(raw),"members":len(data),"expanded":total,"license":"BSD-3-Clause","license_sha256":{n:sha(data[n]) for n in licenses},"default_dependencies":0,"sha256":PIN}
if __name__=="__main__":
    if not sys.flags.isolated or not sys.dont_write_bytecode or len(sys.argv)!=2:raise SystemExit(75)
    result=validate(Path(sys.argv[1]));print("HELD_QA_PUBLIC_PDF_WHEEL_RECORD_VERIFIED",json.dumps(result,sort_keys=True))
