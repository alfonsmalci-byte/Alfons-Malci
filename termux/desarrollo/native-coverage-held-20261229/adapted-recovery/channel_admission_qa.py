"""Private host QA, only a one-cycle synthetic observer, not a runit service.
An independently verified owner-controlled launcher supplies the lock inode
and the already authenticated transaction policy pin. No production entry.
"""
import os,sys,stat,fcntl,runpy
from pathlib import Path

class AdmissionHeld(RuntimeError): pass
def identity(st):return st.st_dev,st.st_ino
def main():
    if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
        raise AdmissionHeld("runtime flags")
    if len(sys.argv)!=7:raise AdmissionHeld("arguments")
    lock,dev,ino,root,pin,mode=sys.argv[1:]
    lock=Path(lock);root=Path(root)
    if root!=Path.home() or not root.name.startswith("luna-old-normal-home.") or root.resolve(strict=True)!=root:
        raise AdmissionHeld("fixture only")
    if lock.parent.resolve(strict=True)!=lock.parent or not lock.parent.name.startswith("luna-admission-qa."):
        raise AdmissionHeld("private fixture directory")
    s=lock.parent.stat()
    if s.st_uid!=os.getuid() or stat.S_IMODE(s.st_mode)!=0o700:raise AdmissionHeld("directory")
    def verify(fd):
        a=os.fstat(fd);b=lock.lstat()
        if not (identity(a)==identity(b)==(int(dev),int(ino)) and stat.S_ISREG(a.st_mode) and a.st_uid==os.getuid() and a.st_nlink==1 and stat.S_IMODE(a.st_mode)==0o600):
            raise AdmissionHeld("lock identity")
    fd=os.open(lock,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK)
    try:
        verify(fd)
        try:fcntl.flock(fd,fcntl.LOCK_SH|fcntl.LOCK_NB)
        except BlockingIOError:raise AdmissionHeld("exclusive closure")
        verify(fd)
        if os.pread(fd,7,0)!=b"OPEN\n":raise AdmissionHeld("admission not open")
        if mode not in ("active","resume"):raise AdmissionHeld("mode")
        mark=root/".luna_synthetic_fixture_ONLY"
        if mark.read_bytes()!=b"LUNA_ADAPTIVE_QA_SYNTHETIC_20261228\n":raise AdmissionHeld("fixture marker")
        # No product import before admission. This worker independently pins
        # managed map, active/previous seals and pending journals.
        print("ADMISSION_SHARED_LEASE_ACQUIRED",flush=True)
        worker=Path(__file__).with_name("channel_worker.py")
        sys.argv=[str(worker),mode,"8.0.44",pin]
        runpy.run_path(str(worker),run_name="__main__")
        verify(fd)
        if os.pread(fd,7,0)!=b"OPEN\n":raise AdmissionHeld("admission mutated")
        print("ADMISSION_OBSERVER_RETURNED_UNDER_SHARED_LEASE",flush=True)
    finally:os.close(fd)
if __name__=="__main__":
    try:main()
    except (AdmissionHeld,OSError,ValueError) as exc:
        print("ADMISSION_HELD",type(exc).__name__,flush=True);sys.exit(2)
