"""HELD QA only: bounded legacy recursive seal and exact phase/rollback primitives.

Never imports or executes owner code. No installer/phone entry point. The caller
must independently authorize managed/extra byte maps from public provenance,
and hold the cooperating channel + maintenance locks. This module's lock helper
is for the standalone synthetic fixture; do not nest it inside the old motor's
own maintenance flock. Same-UID noncooperating adversaries are out of scope.
"""
from __future__ import annotations
import ctypes
import fcntl
import hashlib
import json
import os
import re
import stat
import sys
import tempfile
from pathlib import Path
from contextlib import contextmanager

MAX_FILE=2*1024*1024
MAX_MANIFEST=256*1024
MAX_TREE=25*1024*1024
MAX_ENTRIES=500
SEALS=(".luna_last_good",".luna_last_good.previous")
LOCKS=(".luna_canal.lock",".luna_automejora.lock")
# Only fixture's recognized legacy code/tree types. Production policy must be
# derived from actual provenance and explicitly reviewed; never admit private
# data or widen this merely because an unfamiliar suffix appears on a phone.
TYPES=frozenset({".py",".sh",".md",".txt",".js",".html",".css"})
DIGEST=re.compile(r"[0-9a-f]{64}")
TOP=re.compile(r"[A-Za-z][A-Za-z0-9_]*\.(?:py|sh)")
PART=re.compile(r"[A-Za-z0-9_.-]{1,120}")
JOURNAL=".luna_adaptive_lifecycle_HELD_QA.json"
class Held(RuntimeError):pass

def sha(raw):return hashlib.sha256(raw).hexdigest()

def bounded_map(m):
    if not isinstance(m,dict) or not m or len(m)>MAX_ENTRIES:
        raise Held("map bound")
    for n,h in m.items():
        if not isinstance(n,str) or not TOP.fullmatch(n) or not isinstance(h,str) or not DIGEST.fullmatch(h):
            raise Held("map entry")
    return dict(m)

def safe_part(n):
    return isinstance(n,str) and PART.fullmatch(n) and n not in (".","..")

def safe_relative(n):
    return isinstance(n,str) and 1<=len(n)<=240 and all(safe_part(x) for x in n.split("/"))

def owner_dir(s):
    if not stat.S_ISDIR(s.st_mode) or s.st_uid!=os.getuid() or s.st_mode&0o022:
        raise Held("directory not safe")

def owner_regular(s,limit):
    if not stat.S_ISREG(s.st_mode) or s.st_uid!=os.getuid() or s.st_nlink!=1 or s.st_mode&0o022 or not 0<=s.st_size<=limit:
        raise Held("regular file not safe")

def ident(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def directory_id(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_uid)

@contextmanager
def directory(p):
    p=Path(p)
    # Caller supplies a canonical trusted root; nested paths use fd-relative
    # O_NOFOLLOW checks. Do not follow a symlink anywhere into a seal tree.
    if p.resolve(strict=True)!=p.absolute():
        raise Held("noncanonical directory")
    fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        s=os.fstat(fd);owner_dir(s)
        if directory_id(p.lstat())!=directory_id(s):raise Held("directory replaced")
        yield fd
        z=p.lstat()
        if directory_id(z)!=directory_id(s):raise Held("directory replaced")
    finally:os.close(fd)

def read_at(fd,name,limit):
    before=os.stat(name,dir_fd=fd,follow_symlinks=False);owner_regular(before,limit)
    f=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=fd)
    try:
        s=os.fstat(f);owner_regular(s,limit)
        if ident(before)!=ident(s):raise Held("file replaced")
        with os.fdopen(os.dup(f),"rb") as stream: raw=stream.read(limit+1)
        if len(raw)!=s.st_size or ident(os.fstat(f))!=ident(s) or ident(os.stat(name,dir_fd=fd,follow_symlinks=False))!=ident(s):
            raise Held("file changed")
        return raw,stat.S_IMODE(s.st_mode),s
    finally:os.close(f)

def unique_pairs(items):
    d={}
    for k,v in items:
        if k in d:raise Held("duplicate json key")
        d[k]=v
    return d

def parse_manifest(raw):
    try:m=json.loads(raw,object_pairs_hook=unique_pairs,parse_constant=lambda _:(_ for _ in ()).throw(Held("nonfinite")))
    except (ValueError,TypeError,UnicodeError,RecursionError) as e:raise Held("manifest invalid") from e
    if not isinstance(m,dict) or set(m)!={"version","creado","files"} or not isinstance(m["version"],str) or not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+",m["version"]) or not isinstance(m["creado"],str) or len(m["creado"])>80:
        raise Held("manifest fields")
    files=m["files"]
    if not isinstance(files,dict) or not 1<=len(files)<=MAX_ENTRIES:raise Held("manifest bound")
    for n,h in files.items():
        if not safe_relative(n) or Path(n).suffix.lower() not in TYPES or n=="manifest.json" or not isinstance(h,str) or not DIGEST.fullmatch(h):
            raise Held("manifest name/type")
    return m

def entry(raw,mode):
    return {"size":len(raw),"sha256":sha(raw),"mode":mode}

def tree_snapshot(p,*,wanted=None,want_version=None,read_bytes=False,expected_hashes=None):
    """Complete recursive seal, exact manifest bytes and tree modes, bounded.
    Unknown/special/excluded types cannot be silently ignored. Local bytes never
    leave the caller; receipt contains only paths, modes, sizes and digests.
    """
    p=Path(p);dirs={};files={};contents={};total=0
    with directory(p) as fd:
        root_before=os.fstat(fd);rootmode=stat.S_IMODE(root_before.st_mode)
        raw,mode,_=read_at(fd,"manifest.json",MAX_MANIFEST)
        m=parse_manifest(raw);contents["manifest.json"]=raw;files["manifest.json"]=entry(raw,mode)
        if want_version is not None and m["version"]!=want_version:raise Held("seal version")
        # A managed map is independent of the local manifest. Reject a
        # changed or foreign name/digest before opening any member.
        if expected_hashes is not None and m["files"]!=bounded_map(expected_hashes):
            raise Held("seal map differs from authenticated source")
        if wanted is not None:
            # Authenticated expected receipt before reading any listed member.
            # An opaque new file must not be opened merely because a changed
            # local manifest lists its hash.
            trusted={n:x["sha256"] for n,x in wanted["files"].items() if n!="manifest.json"}
            if m["files"]!=trusted or files["manifest.json"]!=wanted["files"]["manifest.json"] or m["version"]!=wanted["version"] or rootmode!=wanted["root_mode"]:
                raise Held("seal receipt differs")

        expected_dirs={n.rsplit("/",1)[0] for n in m["files"] if "/" in n}
        expected_dirs|={q for n in tuple(expected_dirs) for q in ("/".join(n.split("/")[:i]) for i in range(1,len(n.split("/"))))}
        if len(expected_dirs)>MAX_ENTRIES:raise Held("directory bound")
        def walk(h,prefix=""):
            nonlocal total
            names=os.listdir(h)
            if len(names)>MAX_ENTRIES+1 or len(names)!=len(set(names)):raise Held("tree bound")
            for n in sorted(names):
                rel=prefix+n
                if rel=="manifest.json":continue
                if not safe_relative(rel):raise Held("tree path")
                s=os.stat(n,dir_fd=h,follow_symlinks=False)
                if stat.S_ISDIR(s.st_mode):
                    if rel not in expected_dirs:raise Held("extra directory")
                    owner_dir(s);child=os.open(n,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=h)
                    try:
                        z=os.fstat(child)
                        if ident(z)!=ident(s):raise Held("directory replaced")
                        dirs[rel]=stat.S_IMODE(z.st_mode);walk(child,rel+"/")
                        if ident(os.fstat(child))!=ident(z) or ident(os.stat(n,dir_fd=h,follow_symlinks=False))!=ident(z):
                            raise Held("directory changed")
                    finally:os.close(child)
                else:
                    if rel not in m["files"]:raise Held("extra file")
                    b,mode,_=read_at(h,n,MAX_FILE)
                    total+=len(b)
                    if total>MAX_TREE or sha(b)!=m["files"][rel]:raise Held("seal digest or bound")
                    files[rel]=entry(b,mode)
                    if read_bytes:contents[rel]=b
        walk(fd)
        if set(files)!=(set(m["files"])|{"manifest.json"}) or set(dirs)!=expected_dirs:
            raise Held("incomplete seal")
        raw2,mode2,_=read_at(fd,"manifest.json",MAX_MANIFEST)
        if raw2!=raw or mode2!=mode or ident(os.fstat(fd))!=ident(root_before):raise Held("manifest or root changed")
    result={"version":m["version"],"root_mode":rootmode,"dirs":dirs,"files":files}
    if wanted is not None and result!=wanted:raise Held("seal receipt differs")
    return (result,contents) if read_bytes else result

def optional_tree(p,*,version=None):
    if not os.path.lexists(p):return None
    return tree_snapshot(p,want_version=version)

def same_tree(p,receipt):
    if receipt is None:
        if os.path.lexists(p):raise Held("unexpected seal")
    else:tree_snapshot(p,wanted=receipt)

def top_snapshot(root,*,allowed=None):
    """Exact raw top maps, plus file modes. Hidden names are not implicitly
    accepted; this prototype does not audit non-code data or runtime imports."""
    out={};total=0
    with directory(root) as fd:
        names=os.listdir(fd)
        if len(names)>2048:raise Held("root bound")
        if allowed is not None and {n for n in names if n.endswith((".py",".sh"))}-set(allowed):
            raise Held("unknown executable")
        for n in sorted(names):
            if not n.endswith((".py",".sh")):continue
            if not TOP.fullmatch(n):raise Held("unexpected executable name")
            raw,mode,_=read_at(fd,n,MAX_FILE)
            total+=len(raw);out[n]=entry(raw,mode)
            if total>MAX_TREE or len(out)>MAX_ENTRIES:raise Held("top bound")
        if allowed is not None and {n for n in os.listdir(fd) if n.endswith((".py",".sh"))}!=set(out):raise Held("code names changed")
    return out

def top_hashes(root,*,allowed=None):return {n:x["sha256"] for n,x in top_snapshot(root,allowed=allowed).items()}

def check_policy(managed_old,managed_new,preserved_top):
    old=bounded_map(managed_old);new=bounded_map(managed_new)
    extra=bounded_map(preserved_top) if preserved_top else {}
    if not set(old)<=set(new) or set(extra)&(set(old)|set(new)):
        raise Held("collision or removal in managed map")
    shadow=set(sys.stdlib_module_names)|{"sitecustomize","usercustomize","conftest"}
    if any(n.endswith(".py") and Path(n).stem in shadow for n in set(new)|set(extra)):
        raise Held("import shadow")
    for n in ("luna_actualizador_motor.py","luna_canal_entrega.py"):
        if n in old and new[n]!=old[n]:raise Held("protected source")
    return old,new,extra

@contextmanager
def fixture_locks(root):
    """Standalone harness only; never nest with original motor flock."""
    fds=[]
    with directory(root) as fd:
        try:
            for n in LOCKS:
                f=os.open(n,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=fd)
                fds.append((n,f));s=os.fstat(f);owner_regular(s,128)
                if s.st_size>128 or ident(os.stat(n,dir_fd=fd,follow_symlinks=False))!=ident(s):
                    raise Held("lock changed")
                try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
                except BlockingIOError as exc:raise Held("lock busy") from exc
            token={"root":Path(root).resolve(),"fd":fd,"locks":fds,"active":True}
            yield token
        finally:
            if "token" in locals():token["active"]=False
            for _,f in reversed(fds):os.close(f)

def require_locks(root,token):
    if token.get("active") is not True or token["root"]!=Path(root).resolve():raise Held("lock token")
    st=os.fstat(token["fd"])
    if (st.st_dev,st.st_ino)!=(Path(root).stat().st_dev,Path(root).stat().st_ino):raise Held("locked root changed")
    if tuple(n for n,_ in token["locks"])!=LOCKS:raise Held("missing lock")
    for n,f in token["locks"]:
        if ident(os.fstat(f))!=ident(os.stat(n,dir_fd=token["fd"],follow_symlinks=False)):raise Held("lock replaced")

def capture(root,managed_old,managed_new,preserved_top,package_sha,token,*,expected_seals=None):
    require_locks(root,token)
    old,new,extra=check_policy(managed_old,managed_new,preserved_top)
    if not isinstance(package_sha,str) or not DIGEST.fullmatch(package_sha):raise Held("package pin")
    top=top_snapshot(root,allowed=set(old)|set(extra))
    if {n:x["sha256"] for n,x in top.items()}!={**old,**extra}:raise Held("actual old top differs or new collision")
    if expected_seals is None:
        seals={n:optional_tree(Path(root)/n,version="8.0.43" if n==SEALS[0] else None) for n in SEALS}
    else:
        if type(expected_seals) is not dict or set(expected_seals)!=set(SEALS):raise Held("expected seals")
        for n in SEALS:same_tree(Path(root)/n,expected_seals[n])
        seals=expected_seals
    if seals[SEALS[0]] is None:raise Held("active legacy seal absent")
    active=seals[SEALS[0]]["files"]
    # Every old top code member included in verified original legacy seal.
    # This gate deliberately does not accept a partial/inconsistent seal.
    for n,x in top.items():
        if n not in active or active[n]["sha256"]!=x["sha256"]:raise Held("legacy seal/live top mismatch")
    require_locks(root,token)
    return {"schema":1,"package":package_sha,"managed_old":old,"managed_new":new,"preserved_top":extra,
            "old_top":top,"old_seals":seals}

def json_bytes(value):
    return json.dumps(value,ensure_ascii=True,sort_keys=True,separators=(",",":")).encode("ascii")

def write_private_new(fd,n,raw,mode=0o600):
    f=os.open(n,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600,dir_fd=fd)
    with os.fdopen(f,"wb") as stream:
        stream.write(raw);stream.flush();os.fchmod(stream.fileno(),mode);os.fsync(stream.fileno())
    os.fsync(fd)

def journal_write(root,receipt,token):
    require_locks(root,token)
    raw=json_bytes(receipt)
    if len(raw)>MAX_MANIFEST:raise Held("receipt bound")
    wire=json_bytes({"receipt":receipt,"sha256":sha(raw)})
    if len(wire)>MAX_MANIFEST:raise Held("receipt bound")
    write_private_new(token["fd"],JOURNAL,wire)
    return sha(raw)

def journal_read(root,expected_sha,package_sha,token):
    require_locks(root,token)
    raw,mode,_=read_at(token["fd"],JOURNAL,MAX_MANIFEST)
    if mode!=0o600:raise Held("journal mode")
    d=json.loads(raw,object_pairs_hook=unique_pairs)
    if not isinstance(d,dict) or set(d)!={"receipt","sha256"} or d["sha256"]!=expected_sha or sha(json_bytes(d["receipt"]))!=expected_sha or d["receipt"].get("package")!=package_sha or d["receipt"].get("schema")!=1:
        raise Held("journal identity")
    return d["receipt"]

def assert_old(root,receipt,token):
    require_locks(root,token)
    if top_snapshot(root,allowed=receipt["old_top"])!=receipt["old_top"]:raise Held("old top raw or mode differs")
    for n,r in receipt["old_seals"].items():same_tree(Path(root)/n,r)

def assert_stage(stage,receipt):
    """Verifies a curated managed-only test stage; no calls to owner code.
    A stage is not accepted solely because all expected names exist."""
    top=top_hashes(stage,allowed=receipt["managed_new"])
    if top!=receipt["managed_new"]:raise Held("stage map differs")
    with directory(stage) as fd:
        if set(os.listdir(fd))!=set(top):raise Held("nonmanaged stage content")

def verify_mixed_top(root,receipt):
    old=receipt["old_top"];new=receipt["managed_new"];extra=receipt["preserved_top"]
    got=top_snapshot(root,allowed=set(old)|set(new))
    if not set(old)<=set(got)<=set(old)|set(new):raise Held("outside mixed top")
    for n,x in got.items():
        if n in extra:
            if x!=old[n]:raise Held("preserved top changed")
        elif n in old:
            if x["sha256"] not in (old[n]["sha256"],new.get(n)) or x["mode"]!=old[n]["mode"]:
                raise Held("changed existing outside transaction")
        elif x["sha256"]!=new[n] or x["mode"]!=0o600:
            raise Held("new path outside transaction")
    return got

def expected_new_top(receipt):
    return {**receipt["managed_new"],**receipt["preserved_top"]}

def validate_new_seals(receipt,new_seals):
    if set(new_seals)!=set(SEALS):raise Held("new seal scope")
    active=new_seals[SEALS[0]]
    if active is None or active["version"]!="8.0.44" or active["dirs"] or set(active["files"])!=set(receipt["managed_new"])|{"manifest.json"}:
        raise Held("new managed seal structure")
    if any(active["files"][n]["sha256"]!=h for n,h in receipt["managed_new"].items()):
        raise Held("new managed seal pin")
    previous=new_seals[SEALS[1]]
    if previous is not None and previous not in receipt["old_seals"].values():
        raise Held("new previous seal not preserved legacy")

def verify_phase(root,receipt,new_seals,phase,token):
    require_locks(root,token)
    if phase=="old":assert_old(root,receipt,token)
    elif phase=="new":
        validate_new_seals(receipt,new_seals)
        got=verify_mixed_top(root,receipt)
        if {n:x["sha256"] for n,x in got.items()}!=expected_new_top(receipt):raise Held("new top differs")
        for n,r in new_seals.items():same_tree(Path(root)/n,r)
    else:raise Held("unknown phase")
    require_locks(root,token)
    return True

def move_noreplace(src_fd,src,dst_fd,dst):
    # Linux renameat2 with RENAME_NOREPLACE. Do not fall back to rename(),
    # which can replace an unexpected empty directory. Android ABI support
    # needs a native gate; unsupported libc/kernel is an explicit HELD.
    libc=ctypes.CDLL(None,use_errno=True)
    fn=getattr(libc,"renameat2",None)
    if fn is None:raise Held("atomic no-replace unavailable")
    fn.argtypes=(ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint)
    fn.restype=ctypes.c_int
    if fn(src_fd,os.fsencode(src),dst_fd,os.fsencode(dst),1)!=0:raise OSError(ctypes.get_errno(),"renameat2 no-replace")
    os.fsync(src_fd)
    if dst_fd!=src_fd:os.fsync(dst_fd)

def stage_tree(source,dest,receipt,checkpoint=lambda _:None,*,stage_parent=None):
    """Copy exact validated bounded tree, then one no-replace publication.
    Interrupted stage stays private, never cleans up unknown partial state."""
    source,dest=Path(source),Path(dest)
    stage_parent=Path(stage_parent) if stage_parent is not None else dest.parent
    got,contents=tree_snapshot(source,wanted=receipt,read_bytes=True)
    if os.path.lexists(dest):raise Held("destination exists")
    with directory(dest.parent) as parent,directory(stage_parent) as stagefd:
        stage=Path(tempfile.mkdtemp(prefix=".luna-stage-tree-",dir=stage_parent))
        with directory(stage) as fd:
            os.fchmod(fd,0o700);os.fsync(fd)
        checkpoint("stage_created")
        for n in sorted(got["dirs"],key=lambda x:(x.count("/"),x)):
            (stage/n).mkdir(mode=0o700)
        for n,x in got["files"].items():
            path=stage/n
            with directory(path.parent) as fd:write_private_new(fd,path.name,contents[n],x["mode"])
        for n,mode in sorted(got["dirs"].items(),key=lambda x:(-x[0].count("/"),x[0])):
            with directory(stage/n) as fd:os.fchmod(fd,mode);os.fsync(fd)
        with directory(stage) as fd:os.fchmod(fd,got["root_mode"]);os.fsync(fd)
        tree_snapshot(stage,wanted=receipt);tree_snapshot(source,wanted=receipt)
        checkpoint("stage_verified")
        tree_snapshot(stage,wanted=receipt);tree_snapshot(source,wanted=receipt)
        if os.path.lexists(dest):raise Held("destination appeared")
        move_noreplace(stagefd,stage.name,parent,dest.name)
        checkpoint("tree_published")
    same_tree(dest,receipt)

def verify_backup(backup,receipt):
    """The harness backup contains all raw old top code including preserved
    extras, plus complete old active/previous seals. No private live state."""
    if stat.S_IMODE(Path(backup).lstat().st_mode)!=0o700:raise Held("backup not private")
    if top_snapshot(backup,allowed=receipt["old_top"])!=receipt["old_top"]:raise Held("backup top mismatch")
    for n,r in receipt["old_seals"].items():same_tree(Path(backup)/n,r)

def check_mixed_seals(root,old,new):
    if set(old)!=set(SEALS) or set(new)!=set(SEALS):raise Held("seal receipt scope")
    for n in SEALS:
        p=Path(root)/n
        got=optional_tree(p)
        if got is not None and got!=old[n] and got!=new[n]:
            raise Held("seal changed outside transaction")

def restore_seals(root,backup,receipt,new_seals,failed,token,checkpoint=lambda _:None):
    """For immediate exception or restart, check all mixed state BEFORE
    restoring either active/previous tree. Move only verified new receipt to
    private attempt directory. Per-directory atomic publication, no claim of
    atomicity across both trees; service remains held until exact old phase."""
    require_locks(root,token)
    if journal_read(root,sha(json_bytes(receipt)),receipt["package"],token)!=receipt:raise Held("receipt mismatch")
    verify_mixed_top(root,receipt);verify_backup(backup,receipt)
    validate_new_seals(receipt,new_seals)
    old=receipt["old_seals"];check_mixed_seals(root,old,new_seals)
    root,backup,failed=Path(root),Path(backup),Path(failed)
    if failed.resolve(strict=True).parent!=backup.resolve(strict=True) or stat.S_IMODE(failed.lstat().st_mode)!=0o700:raise Held("attempt location or mode")
    with directory(root) as rootfd,directory(failed) as failfd:
        for n in SEALS:
            require_locks(root,token);check_mixed_seals(root,old,new_seals)
            current=optional_tree(root/n)
            if current==old[n]:continue
            if current is not None:
                if current!=new_seals[n]:raise Held("not verified candidate seal")
                move_noreplace(rootfd,n,failfd,n)
                checkpoint("candidate_preserved:"+n)
            if old[n] is not None:stage_tree(backup/n,root/n,old[n],checkpoint,stage_parent=failed)
            same_tree(root/n,old[n])
    for n,r in old.items():same_tree(root/n,r)
    require_locks(root,token)

def verify_then_release(root,receipt,new_seals,phase,token,release):
    """Mock/caller-owned service release only after exact full phase."""
    if journal_read(root,sha(json_bytes(receipt)),receipt["package"],token)!=receipt:raise Held("receipt mismatch")
    if verify_phase(root,receipt,new_seals,phase,token) is not True:raise Held("phase")
    return release()
