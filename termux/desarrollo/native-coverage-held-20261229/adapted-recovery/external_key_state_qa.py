"""Authenticated bounded copy of the two known private state files.
QA only: no production service discovery, keys, or recovery in place.
"""
import os,stat,json,hmac,hashlib,fcntl
from pathlib import Path
from contextlib import contextmanager
import adaptive_lifecycle_seal_qa as g
NAMES=('cuenta.json','estado_keys.json')
LIMIT=65536
class Held(RuntimeError):pass
def canon(v):return g.json_bytes(v)
def digest(b):return hashlib.sha256(b).hexdigest()
def identity(st):return (st.st_dev,st.st_ino,st.st_mode,st.st_uid)
@contextmanager
def known_directory(home):
    home=Path(home)
    if not home.name.startswith('luna-key-home-') or home.resolve(strict=True)!=home.absolute():raise Held('fixture home')
    flags=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC
    fds=[]
    try:
        fd=os.open(home,flags);fds.append(fd);g.owner_dir(os.fstat(fd))
        for name in ('.config','luna'):
            try:n=os.open(name,flags,dir_fd=fd)
            except FileNotFoundError:
                # Authentic absence at this exact parent, not an unsafe alias.
                expected=tuple(identity(os.fstat(x)) for x in fds)
                yield None, expected
                if identity(os.stat(home,follow_symlinks=False))!=expected[0]:raise Held('home replaced')
                if len(fds)==2 and identity(os.stat('.config',dir_fd=fds[0],follow_symlinks=False))!=expected[1]:raise Held('config replaced')
                try:os.stat(name,dir_fd=fd,follow_symlinks=False)
                except FileNotFoundError:pass
                else:raise Held('absent directory appeared')
                return
            fds.append(n);g.owner_dir(os.fstat(n));fd=n
        def validate():
            for a,b,name in ((None,fds[0],home),(fds[0],fds[1],'.config'),(fds[1],fds[2],'luna')):
                if identity(os.stat(name,dir_fd=a,follow_symlinks=False))!=identity(os.fstat(b)):raise Held('directory replaced')
        validate()
        # Exclude cooperating new readers/writers; historical closure is a
        # separate predicate and must already be established.
        try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError as e:raise Held('private directory busy') from e
        validate();yield fd,tuple(identity(os.fstat(x)) for x in fds);validate()
    finally:
        for fd in reversed(fds):os.close(fd)
def snapshot(home,closed):
    assert closed() is True
    data={};entries={}
    with known_directory(home) as (fd,dirs):
        for name in NAMES:
            if fd is None:entries[name]=None;continue
            try:before=os.stat(name,dir_fd=fd,follow_symlinks=False)
            except FileNotFoundError:entries[name]=None;continue
            if stat.S_IMODE(before.st_mode)!=0o600:raise Held('private mode')
            b,mode,_=g.read_at(fd,name,LIMIT)
            if mode!=0o600:raise Held('private mode')
            data[name]=b;entries[name]=g.entry(b,mode)
        assert closed() is True
        if fd is not None:
            for name in NAMES:
                if entries[name] is None:
                    try:os.stat(name,dir_fd=fd,follow_symlinks=False)
                    except FileNotFoundError:pass
                    else:raise Held('absent file appeared')
                else:
                    b,mode,_=g.read_at(fd,name,LIMIT)
                    if g.entry(b,mode)!=entries[name]:raise Held('private file changed')
    assert closed() is True
    return {'dirs':[list(x) for x in dirs],'entries':entries},data
def backup(home,target,closed,key,adaptation_pin,role_pin):
    if not g.DIGEST.fullmatch(adaptation_pin) or not g.DIGEST.fullmatch(role_pin):raise Held('pins')
    receipt,data=snapshot(home,closed)
    raw=canon({'schema':1,'adaptation':adaptation_pin,'role':role_pin,'state':receipt})
    tag=hmac.digest(key,raw,'sha256')
    with g.directory(target) as fd:
        if os.listdir(fd):raise Held('backup not empty')
        for name,b in data.items():g.write_private_new(fd,name,b,0o600)
        g.write_private_new(fd,'manifest.json',raw,0o600)
    if snapshot(home,closed)!=(receipt,data):raise Held('source changed')
    return raw,tag,data
def verified_copy(backup_dir,raw,tag,key,adaptation_pin,role_pin):
    # Independent authenticated exact manifest before reading any state member.
    with g.directory(backup_dir) as fd:
        manifest,mode,_=g.read_at(fd,'manifest.json',8192)
        if mode!=0o600 or not hmac.compare_digest(hmac.digest(key,manifest,'sha256'),tag) or manifest!=raw:raise Held('manifest authentication')
        doc=json.loads(manifest,object_pairs_hook=g.unique_pairs)
        if set(doc)!={'schema','adaptation','role','state'} or doc['schema']!=1 or doc['adaptation']!=adaptation_pin or doc['role']!=role_pin:raise Held('manifest scope')
        if set(doc['state'])!={'dirs','entries'}:raise Held('state schema')
        entries=doc['state']['entries']
        if set(entries)!=set(NAMES):raise Held('unknown private name')
        known={n for n in NAMES if entries[n] is not None}
        # Only known exact members. Additional content never read.
        if set(os.listdir(fd))!=known|{'manifest.json'}:raise Held('unexpected backup member')
        data={}
        for n in sorted(known):
            b,mode,_=g.read_at(fd,n,LIMIT)
            if mode!=0o600 or g.entry(b,mode)!=entries[n]:raise Held('backup bytes')
            data[n]=b
    return data
def restore(backup_dir,target,raw,tag,key,adaptation_pin,role_pin):
    data=verified_copy(backup_dir,raw,tag,key,adaptation_pin,role_pin)
    with g.directory(target) as fd:
        if os.listdir(fd):raise Held('restore target not empty')
        for n,b in data.items():g.write_private_new(fd,n,b,0o600)
    return data
