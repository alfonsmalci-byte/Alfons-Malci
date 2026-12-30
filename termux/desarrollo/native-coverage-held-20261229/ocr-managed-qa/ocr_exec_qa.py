"""QA only: isolated exec of the exact admitted Tesseract. No credentials in env."""
import ctypes as c,errno,os,resource,sys,stat,hashlib
from pathlib import Path
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):raise SystemExit(90)
if len(sys.argv)!=5:raise SystemExit(91)
# The parent validates the actual executable and data path before this child.
binary,binary_sha,data,mode=map(str,sys.argv[1:]);p=Path(binary);d=Path(data)
if p.resolve(strict=True)!=p or d.resolve(strict=True)!=d or not p.is_file() or not d.is_dir():raise SystemExit(92)
fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK)
st=os.fstat(fd);h=hashlib.sha256();n=0
if not stat.S_ISREG(st.st_mode) or st.st_size<=0 or st.st_size>4*1024*1024 or st.st_mode&0o022:raise SystemExit(92)
while True:
 b=os.read(fd,262144)
 if not b:break
 n+=len(b);h.update(b)
 if n>4*1024*1024:raise SystemExit(92)
now=os.fstat(fd);visible=p.lstat()
ident=lambda x:(x.st_dev,x.st_ino,x.st_size,x.st_mode,x.st_mtime_ns,x.st_ctime_ns)
if n!=st.st_size or h.hexdigest()!=binary_sha or ident(st)!=ident(now) or ident(now)!=ident(visible):raise SystemExit(92)
args=[binary,'--list-langs','--tessdata-dir',data]
if mode!='list':
 try:lang,psm=mode.split(':')
 except ValueError:raise SystemExit(93)
 approved={'eng','spa','sqi','ita','ron','spa+sqi+ita+eng'}
 if lang not in approved or psm not in ('3','6','7','11'):raise SystemExit(93)
 args=[binary,'stdin','stdout','--tessdata-dir',data,'-l',lang,'--psm',psm]
# Safe environment is assembled by parent. Deny sockets and new processes,
# including common indirect mechanisms. No claim of filesystem sandboxing
# within Android app UID: the kernel/decoder isolation gate is separate.
allowed={'HOME','TMPDIR','LANG','LC_ALL','PATH','OMP_THREAD_LIMIT','OMP_NUM_THREADS','TESSDATA_PREFIX','LD_LIBRARY_PATH','PREFIX'}
if set(os.environ)-allowed or os.environ.get('TESSDATA_PREFIX')!=data or os.environ.get('OMP_THREAD_LIMIT')!='1' or os.environ.get('OMP_NUM_THREADS')!='1':raise SystemExit(94)
resource.setrlimit(resource.RLIMIT_CORE,(0,0)); resource.setrlimit(resource.RLIMIT_FSIZE,(0,0));resource.setrlimit(resource.RLIMIT_CPU,(3,4))
if hasattr(sys,'getandroidapilevel'):
 # Android 15 linker_cfi.cpp MapShadow reserves a sparse 64-bit shadow.
 # CFIShadow.h: (0xffffffffffff >> 17), rounded to page = 2 GiB.
 # A fresh exec can need that reservation even if the Python baseline did
 # not; allocate exactly one additional virtual shadow, NOT extra RAM.
 if sys.maxsize<=2**32 or os.uname().machine not in ('x86_64','aarch64','arm64'):raise SystemExit(100)
 lines=Path('/proc/self/status').read_text().splitlines()
 v=next(s.split()[1:] for s in lines if s.startswith('VmSize:'))
 if len(v)!=2 or v[1]!='kB' or int(v[0])<=0:raise SystemExit(100)
 vm=int(v[0])*1024;headroom=256*1024*1024;shadow=2*1024*1024*1024
 ceiling=vm+headroom+shadow
 # Bound writable data independently of sparse virtual reservations.
 resource.setrlimit(resource.RLIMIT_DATA,(headroom,headroom))
 resource.setrlimit(resource.RLIMIT_AS,(ceiling,ceiling))
 if resource.getrlimit(resource.RLIMIT_DATA)!=(headroom,headroom) or resource.getrlimit(resource.RLIMIT_AS)!=(ceiling,ceiling):raise SystemExit(100)
 os.write(2,f'LUNA_OCR_CFI_BUDGET_V1 {vm} {ceiling} {headroom}\n'.encode('ascii'))
else:
 ceiling=384*1024*1024;resource.setrlimit(resource.RLIMIT_AS,(ceiling,ceiling))
class F(c.Structure):_fields_=[('code',c.c_ushort),('jt',c.c_ubyte),('jf',c.c_ubyte),('k',c.c_uint32)]
class Prog(c.Structure):_fields_=[('len',c.c_ushort),('filter',c.POINTER(F))]
arch=os.uname().machine
# Linux syscall tables: x86-64 native and arm64 asm-generic. Reject x32 ABI.
if arch=='x86_64':
 audit=0xc000003e;blocked=(41,42,43,44,45,46,47,48,49,50,51,52,53,54,55,56,57,58,101,109,112,165,166,272,288,299,307,308,310,311,321,323,425,426,427,435,438)
elif arch in ('aarch64','arm64'):
 audit=0xc00000b7;blocked=(39,40,97,117,154,157,198,199,200,201,202,203,204,205,206,207,208,209,210,211,212,220,242,243,268,269,270,271,280,282,425,426,427,435,438)
else:raise SystemExit(95)
load=0x20;jeq=0x15;jge=0x35;ret=0x06;kill=0x80000000;deny=0x00050000|errno.EPERM;allow=0x7fff0000
f=[F(load,0,0,4),F(jeq,1,0,audit),F(ret,0,0,kill),F(load,0,0,0)]
if arch=='x86_64':f.extend((F(jge,0,1,0x40000000),F(ret,0,0,kill)))
for nr in blocked:f.extend((F(jeq,0,1,nr),F(ret,0,0,deny)))
f.append(F(ret,0,0,allow));arr=(F*len(f))(*f);prog=Prog(len(arr),arr);lib=c.CDLL(None,use_errno=True)
if lib.prctl(38,1,0,0,0)!=0 or lib.prctl(22,2,c.byref(prog),0,0)!=0:raise SystemExit(96)
# Prove kernel socket and fork restrictions in this very child, no external I/O.
lib.syscall.restype=c.c_long
s_nr=41 if arch=='x86_64' else 198;clone_nr=56 if arch=='x86_64' else 220
c.set_errno(0)
if lib.syscall(s_nr,2,1,0)!=-1 or c.get_errno()!=errno.EPERM:raise SystemExit(97)
# No live fork test: the installed filter explicitly denies clone/fork/vfork.
# Android Python does not expose/complete fexecve in this lab. The kernel's
# self fd path resolves the already-open checked inode, not the mutable name.
# CLOEXEC closes the descriptor only after the kernel has resolved/executed it.
procfd='/proc/self/fd/'+str(fd)
try:
 resolved=os.stat(procfd)
 if ident(resolved)!=ident(st):raise SystemExit(92)
 os.execve(procfd,args,dict(os.environ))
except OSError as exc:
 # Neutral exit categories; never retry the original pathname.
 raise SystemExit(99 if exc.errno in (errno.EACCES,errno.EPERM) else 98) from None
