"""Path authority for the eventual owner-local installer; no installation entrypoint.

Production scope remains HELD until source/signing and owner provenance pass.
No content from owner state, model, credentials or conversations is opened.
"""
from pathlib import Path
from dataclasses import dataclass
import os,stat,sys
class Held(ValueError):pass
def require(condition):
    if not condition:raise Held('ruta de ejecución no comprobada')
def stamp(st):
    return st.st_dev,st.st_ino,st.st_uid,st.st_gid,stat.S_IMODE(st.st_mode)
def _capture(home,prefix):
    """Anchor all lookups to opened directories; no private content access.

    This is metadata admission, not a sandbox against malicious same-UID code.
    The later installer must hold its actual transition gate throughout use.
    """
    from contextlib import ExitStack
    uid=os.getuid();flags=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC
    with ExitStack() as stack:
        observed=[]
        def at(parent,name,*,private=False,optional=False,android_parent=False):
            args={} if parent is None else {'dir_fd':parent}
            try:fd=os.open(name,flags,**args)
            except FileNotFoundError:
                if optional:return None
                raise
            stack.callback(os.close,fd)
            st=os.fstat(fd)
            actual=os.stat(name,follow_symlinks=False,**args)
            require(stat.S_ISDIR(st.st_mode) and stamp(st)==stamp(actual) and st.st_uid==uid)
            # Android ContextImpl creates the app's files directory 0771.
            # Only that exact platform-owned parent, with its own app UID/GID,
            # may be group-writable. Never relax HOME/PREFIX/root/private paths.
            normal=not st.st_mode&0o022
            platform_771=(android_parent and stat.S_IMODE(st.st_mode)==0o771 and
                          st.st_gid==uid==os.getgid()==os.getegid()==os.geteuid())
            require(normal or platform_771)
            if private:require(stat.S_IMODE(st.st_mode)==0o700)
            observed.append((fd,name,args,stamp(st)))
            return fd
        platform_base=(home==HOME and prefix==PREFIX and sys.platform=="android" and android_api()[1]==35)
        base=at(None,home.parent,android_parent=platform_base)
        h=at(base,home.name,private=True)
        p=at(base,prefix.name)
        r=at(h,'luna')
        config=at(h,'.config',optional=True)
        if config is not None:at(config,'luna',private=True,optional=True)
        for n in ('.luna-local','.luna-ingresos','.luna_fotos_privadas'):at(h,n,private=True,optional=True)
        for fd,name,args,ident in observed:
            require(stamp(os.fstat(fd))==ident==stamp(os.stat(name,follow_symlinks=False,**args)))
        return tuple(stamp(os.fstat(fd)) for fd in (base,h,p,r))
HOME=Path('/data/data/com.termux/files/home')
PREFIX=Path('/data/data/com.termux/files/usr')
@dataclass(frozen=True)
class Layout:
    home:Path
    prefix:Path
    root:Path
    identities:tuple
    def check(self):
        require((os.environ.get('HOME'),os.environ.get('PREFIX'))==(str(self.home),str(self.prefix)))
        require(Path.home()==self.home and self.root==self.home/'luna')
        require(self.identities==_capture(self.home,self.prefix))
        return True
def _inspect(home,prefix):
    home,prefix=Path(home),Path(prefix)
    require(home.is_absolute() and prefix.is_absolute() and home.parent==prefix.parent and home.name=='home' and prefix.name=='usr')
    require(home.parent.resolve(strict=True)==prefix.parent.resolve(strict=True))
    root=home/'luna'
    result=Layout(home,prefix,root,_capture(home,prefix))
    require(result.check())
    return result
def android_api():
    # CPython getandroidapilevel() is the build minimum, not the running OS.
    # Bionic public android_get_device_api_level returns actual SDK_INT.
    require(sys.platform=='android' and hasattr(sys,'getandroidapilevel'))
    build=sys.getandroidapilevel()
    try:
        import ctypes
        fn=ctypes.CDLL(None).android_get_device_api_level
        fn.argtypes=[];fn.restype=ctypes.c_int
        runtime=fn()
    except (AttributeError,ImportError,OSError) as exc:raise Held('API Android no comprobada') from exc
    require(type(build) is int and type(runtime) is int and 0<build<=runtime)
    return build,runtime

def inspect_production():
    # Physical Android 15/64-bit Termux only, never host lookalikes.
    require(android_api()[1]==35 and os.getuid()>=10000)
    require(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and sys.version_info[:2]==(3,14))
    exe=Path(sys.executable).resolve(strict=True)
    require(exe.parent==PREFIX.resolve(strict=True)/'bin' and os.path.samefile(exe,'/proc/self/exe'))
    fd=os.open(exe,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        st=os.fstat(fd);raw=os.read(fd,64)
        require(stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid() and not st.st_mode&0o022 and len(raw)==64 and raw[:7]==b'\x7fELF\x02\x01\x01' and int.from_bytes(raw[18:20],'little')==183)
        require(stamp(st)==stamp(exe.lstat()) and os.sysconf('SC_PAGE_SIZE')==4096)
    finally:os.close(fd)
    return _inspect(HOME,PREFIX)
