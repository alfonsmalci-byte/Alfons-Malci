"""HELD QA only: acquire and sample the three known cooperative flock fences.
Never pass any lock FD to a worker; no process creation, callbacks, switch,
release authorization or installer in this module. Retention sampling cannot
prove continuity if an untrusted process ever inherited a descriptor. An
unavailable /proc receipt is HELD, notably on unverified Android.
"""
import os,stat,fcntl
from pathlib import Path
from contextlib import contextmanager
class Held(RuntimeError):pass
NAMES=('.luna_canal.lock','.luna_automejora.lock','.luna_telegram.lock')
def inode(st):return st.st_dev,st.st_ino
def private_dir(st):return stat.S_ISDIR(st.st_mode) and st.st_uid==os.getuid() and not st.st_mode&0o022
def private_file(st):return stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid() and st.st_nlink==1 and not st.st_mode&0o022 and st.st_size<=128

def flock_receipt(fd,st,pid):
    if os.getpid()!=pid or not fcntl.fcntl(fd,fcntl.F_GETFD)&fcntl.FD_CLOEXEC:return False
    try:
        with open(f'/proc/self/fdinfo/{fd}','rb') as stream: raw=stream.read(8193)
        if len(raw)>8192:return False
        matches=0
        for line in raw.decode('ascii').splitlines():
            w=line.split()
            if len(w)!=9 or w[0]!='lock:' or not w[1].endswith(':') or w[2:5]!=['FLOCK','ADVISORY','WRITE'] or w[5]!=str(pid) or w[7:]!=['0','EOF']:continue
            ma,mi,ino=w[6].split(':')
            if (int(ma,16),int(mi,16),int(ino))==(os.major(st.st_dev),os.minor(st.st_dev),st.st_ino):matches+=1
        return matches==1
    except (OSError,ValueError,UnicodeError):return False

@contextmanager
def triple_fence(root,expected_dir,expected):
    if set(expected)!=set(NAMES) or len(set(expected.values()))!=len(NAMES):raise Held('exact distinct lock inode map required')
    expected=dict(expected);root=Path(root);pid=os.getpid()
    if not root.is_absolute() or root.resolve(strict=True)!=root:raise Held('exact root required')
    d=os.open(root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
    fds={};locked=set();poisoned=False
    def verify(n,f):
        ds=os.fstat(d); pds=root.lstat()
        if os.getpid()!=pid or not private_dir(ds) or not private_dir(pds) or inode(ds)!=expected_dir or inode(pds)!=expected_dir:raise Held('directory/owner changed')
        fs=os.fstat(f);pfs=os.stat(n,dir_fd=d,follow_symlinks=False)
        if not private_file(fs) or not private_file(pfs) or inode(fs)!=expected[n] or inode(pfs)!=expected[n]:raise Held('lock inode changed')
        return fs
    def validate(*,all_required=True):
        nonlocal poisoned
        if poisoned:raise Held('retention receipt stale; no reacquisition')
        try:
            if all_required and set(fds)!=set(NAMES):raise Held('incomplete lock set')
            for n,f in fds.items():
                fs=verify(n,f)
                if n not in locked or not flock_receipt(f,fs,pid):raise Held('exclusive flock retention unverified')
        except (OSError,ValueError,TypeError,Held) as exc:
            poisoned=True;raise Held('retention lost or unverifiable') from exc
    try:
        for n in NAMES:
            f=os.open(n,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC,dir_fd=d)
            fds[n]=f;verify(n,f)
            try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError as exc:raise Held('cooperating lock busy') from exc
            locked.add(n);validate(all_required=False)
        validate()
        yield validate
        validate()
    finally:
        for f in reversed(tuple(fds.values())):os.close(f)
        os.close(d)
