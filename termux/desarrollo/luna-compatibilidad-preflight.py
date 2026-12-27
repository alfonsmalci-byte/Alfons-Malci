"""Read-only local compatibility check for Luna's existing .43 installation.
No network, no package install, no code/data changes, no raw paths or secrets printed.
"""
import os,sys,stat,hashlib,json,fcntl,shutil,subprocess,re
from pathlib import Path
EXPECTED='81cbfa9eec073cac1e77ce515b116974d760ade234bea1b3e735ef491c570614'
PREFIX=Path('/data/data/com.termux/files/usr')
HOME=PREFIX.parent/'home'
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def read(p,limit):
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as f:
        a=os.fstat(f.fileno())
        if not (stat.S_ISREG(a.st_mode) and a.st_uid==os.getuid() and a.st_nlink==1 and not a.st_mode&0o022 and 0<=a.st_size<=limit):raise ValueError('archivo no comprobable')
        raw=f.read(limit+1);b=os.fstat(f.fileno())
        if len(raw)!=a.st_size or (a.st_dev,a.st_ino,a.st_size,a.st_mtime_ns,a.st_ctime_ns)!=(b.st_dev,b.st_ino,b.st_size,b.st_mtime_ns,b.st_ctime_ns):raise ValueError('archivo cambió')
        return raw
def own_dir(d):
    s=d.lstat()
    if not stat.S_ISDIR(s.st_mode) or s.st_uid!=os.getuid() or s.st_mode&0o022:raise ValueError('directorio no comprobable')
def code(d):
    own_dir(d);files=[p for p in d.iterdir() if not p.name.startswith('.') and p.suffix in ('.py','.sh')]
    if len(files)>500:raise ValueError('demasiados archivos')
    total=0;out={}
    for p in files:
        raw=read(p,2097152);total+=len(raw)
        if total>32*1024*1024:raise ValueError('código fuera del límite')
        out[p.name]=hashlib.sha256(raw).hexdigest()
    return out
def base_and_copy(root,expected=EXPECTED):
    try:
        own_dir(root);lock=root/'.luna_canal.lock';fd=os.open(lock,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
        try:
            s=os.fstat(fd)
            if not (stat.S_ISREG(s.st_mode) and s.st_uid==os.getuid() and s.st_nlink==1 and not s.st_mode&0o022):raise ValueError('bloqueo no comprobable')
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            t=lock.lstat()
            if (t.st_dev,t.st_ino)!=(s.st_dev,s.st_ino):raise ValueError('bloqueo cambió')
            a=code(root);base=len(a)==112 and digest(a)==expected
            seal=root/'.luna_last_good';b=code(seal);m=json.loads(read(seal/'manifest.json',262144))
            good=base and m.get('version')=='8.0.43' and m.get('files')==b==a and set(os.listdir(seal))==set(b)|{'manifest.json'}
            current=lock.lstat()
            if (current.st_dev,current.st_ino)!=(s.st_dev,s.st_ino):raise ValueError('bloqueo cambió')
            return ('COINCIDE' if base else 'NO_COINCIDE','COINCIDE' if good else 'NO_COINCIDE')
        finally:os.close(fd)
    except (OSError,ValueError,TypeError,AttributeError):return ('NO_COMPROBADA','NO_COMPROBADA')
def executable(prefix,name):
    try:
        p=(prefix/'bin'/name).resolve(strict=True);s=p.stat()
        if p.parent!=prefix/'bin' or not stat.S_ISREG(s.st_mode) or s.st_uid!=os.getuid() or s.st_mode&0o022 or not s.st_mode&stat.S_IXUSR:return None
        return p
    except OSError:return None
def ocr_runtime(prefix):
    p=executable(prefix,'tesseract')
    if p is None:return 'NO_DISPONIBLE'
    try:
        q=subprocess.run([str(p),'--version'],env={'PATH':str(prefix/'bin'),'HOME':str(prefix.parent/'home'),'PREFIX':str(prefix),'LANG':'C'},capture_output=True,text=True,timeout=5)
        first=q.stdout.splitlines()[0] if q.stdout.splitlines() else ''
        m=re.fullmatch(r'tesseract ([0-9]+\.[0-9]+\.[0-9]+)(?:[^\r\n]{0,80})?',first)
        if q.returncode or not m:return 'NO_COMPROBADO'
        return m.group(1)
    except (OSError,ValueError,subprocess.TimeoutExpired):return 'NO_COMPROBADO'
def main():
    if not sys.flags.isolated or not sys.dont_write_bytecode or not hasattr(os,'getuid') or os.getuid()<10000 or os.environ.get('HOME')!=str(HOME) or os.environ.get('PREFIX')!=str(PREFIX):
        print('TERMUX=NO_COMPROBADO');return 2
    try:home,prefix=HOME.resolve(strict=True),PREFIX.resolve(strict=True)
    except OSError:print('TERMUX=NO_COMPROBADO');return 2
    try:api=subprocess.run(['/system/bin/getprop','ro.build.version.sdk'],capture_output=True,text=True,timeout=5).stdout.strip()
    except (OSError,subprocess.TimeoutExpired):api='NO_COMPROBADA'
    if not re.fullmatch(r'[0-9]{2}',api):api='NO_COMPROBADA'
    abi=os.uname().machine
    if abi not in ('aarch64','armv7l','x86_64','i686'):abi='OTRA'
    page=os.sysconf('SC_PAGE_SIZE');page=str(page) if page in (4096,16384,65536) else 'OTRA'
    print('ABI='+abi,'ANDROID_API='+api,'PAGINA='+page,'PYTHON='+'.'.join(map(str,sys.version_info[:3])))
    print('TESSERACT='+ocr_runtime(prefix),'AGE='+('DISPONIBLE' if executable(prefix,'age') else 'NO_DISPONIBLE'),'RUNIT='+('DISPONIBLE' if all(executable(prefix,n) for n in ('sv','runsv')) else 'NO_DISPONIBLE'))
    try:space='OK' if shutil.disk_usage(home).free>=300*1024*1024 else 'INSUFICIENTE'
    except OSError:space='NO_COMPROBADO'
    base,copy=base_and_copy(home/'luna');print('BASE='+base,'COPIA='+copy,'ESPACIO='+space);return 0
if __name__=='__main__':raise SystemExit(main())
